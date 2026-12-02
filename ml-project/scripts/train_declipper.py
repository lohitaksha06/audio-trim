#!/usr/bin/env python3
"""Small U-Net declipper, trained on CPU.

Takes clean speech, hard-clips it at a random threshold, and learns a magnitude
mask that restores the peaks. The mask range is 0-2 (it has to BOOST clipped
peaks, so it cannot be a plain 0-1 sigmoid).

    python scripts/train_declipper.py --limit 5000 --epochs 16
    python scripts/train_declipper.py --resume

CPU only, ~0.2M parameters.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

sys.path.insert(0, str(Path(__file__).resolve().parent))
from preprocess import SR, find_audio, fit_length, load_audio, resample_to_16k, speaker_of
from train_denoiser import UNet, stft, istft, si_sdr, conv_block  # noqa: F401 (reuse)

torch.set_num_threads(4)

# Stay out of the user's way: run at BELOW_NORMAL priority on Windows.
if os.name == "nt":
    try:
        import ctypes

        ctypes.windll.kernel32.SetPriorityClass(
            ctypes.windll.kernel32.GetCurrentProcess(), 0x00004000
        )
    except Exception:
        pass

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "outputs"
MODEL_DIR = OUT / "models"
METRICS_DIR = OUT / "metrics"

SECONDS = 1.0
N_SAMPLES = int(SECONDS * SR)
VAL_SPEAKERS = 4


class DeclipNet(UNet):
    """Same U-Net, but the mask can exceed 1 so it can restore clipped peaks."""

    def forward(self, x):
        base = super().forward(x)          # sigmoid output in 0..1
        return base * 2.0                  # 0..2


class DeclipData:
    def __init__(self, clean_files, seed=0):
        self.clean = clean_files
        self.rng = np.random.default_rng(seed)
        self._cache = {}

    def _read(self, path):
        key = str(path)
        if key in self._cache:
            return self._cache[key]
        x, sr = load_audio(path)
        x = resample_to_16k(x, sr)
        if len(self._cache) > 2000:
            self._cache.clear()
        self._cache[key] = x
        return x

    def pair(self, clean_path):
        clean = self._read(clean_path)
        clean = fit_length(clean, N_SAMPLES, self.rng)
        peak = max(1e-6, float(np.max(np.abs(clean))))
        clean = clean / peak                      # normalise to +/-1
        threshold = float(self.rng.uniform(0.2, 0.9))   # clip at 20-90% of peak
        clipped = np.clip(clean, -threshold, threshold)
        return clean.astype(np.float32), clipped.astype(np.float32)


def batch_from(data: DeclipData, paths):
    cleans, clippeds = [], []
    for p in paths:
        c, x = data.pair(p)
        cleans.append(c)
        clippeds.append(x)
    return torch.from_numpy(np.stack(cleans)), torch.from_numpy(np.stack(clippeds))


def make_fixed_set(data, paths, n=120):
    return [(torch.from_numpy(c), torch.from_numpy(x)) for c, x in (data.pair(p) for p in paths[:n])]


@torch.no_grad()
def evaluate(model, fixed_pairs):
    model.eval()
    gains = []
    for i in range(0, len(fixed_pairs), 16):
        chunk = fixed_pairs[i:i + 16]
        c = torch.stack([p[0] for p in chunk])
        x = torch.stack([p[1] for p in chunk])
        X = stft(x)
        mask = model(X.abs().unsqueeze(1))
        est = istft(mask.squeeze(1) * X.abs() * torch.exp(1j * torch.angle(X)))
        gains.append(si_sdr(c, est) - si_sdr(c, x))
    model.train()
    return float(np.mean(gains)) if gains else 0.0


def main(argv=None):
    p = argparse.ArgumentParser(description="Train the U-Net declipper (CPU).")
    p.add_argument("--clean-dir", type=Path, default=DATA / "voicebank" / "clean_trainset_28spk_wav")
    p.add_argument("--epochs", type=int, default=16)
    p.add_argument("--batch", type=int, default=16)
    p.add_argument("--lr", type=float, default=2e-4)
    p.add_argument("--limit", type=int, default=None)
    p.add_argument("--resume", action="store_true")
    p.add_argument("--seed", type=int, default=0)
    args = p.parse_args(argv)

    clean_files = find_audio(args.clean_dir)
    if not clean_files:
        print("no clean audio", file=sys.stderr)
        return 2

    speakers = sorted({speaker_of(f) for f in clean_files})
    rng = random.Random(args.seed)
    val_speakers = set(rng.sample(speakers, min(VAL_SPEAKERS, len(speakers) - 1)))
    train_files = [f for f in clean_files if speaker_of(f) not in val_speakers]
    val_files = [f for f in clean_files if speaker_of(f) in val_speakers]
    if args.limit:
        train_files = train_files[:args.limit]
    print(f"train {len(train_files)}  val {len(val_files)}  held-out {sorted(val_speakers)}")

    train_data = DeclipData(train_files, seed=args.seed)
    val_set = make_fixed_set(DeclipData(val_files, seed=args.seed + 1), val_files)

    model = DeclipNet()
    n_params = sum(q.numel() for q in model.parameters())
    print(f"parameters {n_params:,}")
    opt = torch.optim.Adam(model.parameters(), lr=args.lr)

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    ckpt = MODEL_DIR / "declipper.pt"
    METRICS_DIR.mkdir(parents=True, exist_ok=True)

    start_epoch, history, best = 0, [], -1e9
    if args.resume and ckpt.exists():
        state = torch.load(ckpt, map_location="cpu")
        model.load_state_dict(state["model"])
        opt.load_state_dict(state["opt"])
        start_epoch = state["epoch"]
        history = state.get("history", [])
        best = state.get("val_si_sdr_gain", -1e9)
        print(f"resumed epoch {start_epoch}")

    t0 = time.perf_counter()
    for epoch in range(start_epoch, args.epochs):
        random.Random(epoch).shuffle(train_files)
        total, seen = 0.0, 0
        te = time.perf_counter()
        for i in range(0, len(train_files), args.batch):
            c, x = batch_from(train_data, train_files[i:i + args.batch])
            Xc, Xx = stft(c), stft(x)
            mask = model(Xx.abs().unsqueeze(1))
            est_mag = mask.squeeze(1) * Xx.abs()
            loss = F.l1_loss(est_mag, Xc.abs())
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            total += loss.item() * len(c)
            seen += len(c)
        train_loss = total / max(1, seen)
        dt = time.perf_counter() - te
        val_gain = evaluate(model, val_set)
        history.append({"epoch": epoch + 1, "train_loss": round(train_loss, 5), "val_si_sdr_gain": round(val_gain, 3), "seconds": round(dt, 1)})
        print(f"epoch {epoch+1:2d}/{args.epochs}  loss {train_loss:.4f}  val SI-SDR gain {val_gain:+.2f} dB  {dt:.1f}s")
        if val_gain > best:
            best = val_gain
            torch.save({"model": model.state_dict(), "opt": opt.state_dict(),
                        "epoch": epoch + 1, "history": history,
                        "n_params": n_params, "val_si_sdr_gain": val_gain}, ckpt)
            print(f"  saved best (+{best:.2f} dB)")
        (METRICS_DIR / "declipper_history.json").write_text(json.dumps(history, indent=2) + "\n", encoding="utf-8")

    print(f"\nbest val SI-SDR gain {best:+.2f} dB\nsaved {ckpt}\ntotal {(time.perf_counter()-t0)/60:.1f} min")
    return 0


if __name__ == "__main__":
    sys.exit(main())
