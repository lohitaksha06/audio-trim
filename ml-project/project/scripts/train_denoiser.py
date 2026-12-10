#!/usr/bin/env python3
"""Small U-Net denoiser, trained on CPU in ~1 hour.

Loads clean speech + DEMAND noise, mixes on the fly at a random SNR, and learns
a magnitude mask. Speaker-disjoint validation. Saves a checkpoint every epoch,
so a run can be stopped and resumed.

    python scripts/train_denoiser.py --epochs 20 --batch 16
    python scripts/train_denoiser.py --resume        # continue from the checkpoint

CPU only, 4 threads. ~0.4M parameters.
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
from preprocess import (  # noqa: E402
    SR,
    find_audio,
    fit_length,
    load_audio,
    mix_at_snr,
    resample_to_16k,
    speaker_of,
)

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

N_FFT = 512
HOP = 128
SECONDS = 1.0
N_SAMPLES = int(SECONDS * SR)
VAL_SPEAKERS = 4


# ---------------------------------------------------------------------------
# STFT
# ---------------------------------------------------------------------------
WINDOW = torch.hann_window(N_FFT)


def stft(x):
    return torch.stft(x, N_FFT, HOP, N_FFT, WINDOW, return_complex=True)


def istft(X, length=N_SAMPLES):
    return torch.istft(X, N_FFT, HOP, N_FFT, WINDOW, length=length)


# ---------------------------------------------------------------------------
# Model: small U-Net mask predictor (~0.4M params)
# ---------------------------------------------------------------------------
def conv_block(cin, cout, k=3):
    return nn.Sequential(
        nn.Conv2d(cin, cout, k, padding=k // 2), nn.BatchNorm2d(cout), nn.LeakyReLU(0.2),
    )


class UNet(nn.Module):
    """Small time+frequency pooled U-Net mask predictor (~0.2M params).

    The first conv runs at full resolution with few channels; everything after
    pools (2,2) so the expensive layers work on ~64x31 instead of 257x188.
    """

    def __init__(self):
        super().__init__()
        self.e1 = conv_block(1, 16, 5)
        self.e2 = conv_block(16, 32)
        self.e3 = conv_block(32, 64)
        self.bott = conv_block(64, 64)
        self.d2 = conv_block(64 + 32, 32)
        self.d1 = conv_block(32 + 16, 16)
        self.out = nn.Conv2d(16, 1, 3, padding=1)

    def forward(self, x):  # (B,1,F,T)
        e1 = self.e1(x)
        e2 = self.e2(F.avg_pool2d(e1, (2, 2)))
        e3 = self.e3(F.avg_pool2d(e2, (2, 2)))
        b = self.bott(e3)
        d2 = self.d2(torch.cat([F.interpolate(b, size=e2.shape[-2:], mode="nearest"), e2], 1))
        d1 = self.d1(torch.cat([F.interpolate(d2, size=e1.shape[-2:], mode="nearest"), e1], 1))
        return torch.sigmoid(self.out(d1))


# ---------------------------------------------------------------------------
# Data: build (clean, noisy) pairs on the fly
# ---------------------------------------------------------------------------
class PairData:
    def __init__(self, clean_files, noise_files, seed=0):
        self.clean = clean_files
        self.noise = noise_files
        self.rng = np.random.default_rng(seed)
        self._cache = {}

    def _read_crop(self, path):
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
        clean = self._read_crop(clean_path)
        clean = fit_length(clean, N_SAMPLES, self.rng)
        noise_path = self.noise[int(self.rng.integers(len(self.noise)))]
        noise = self._read_crop(noise_path)
        noise = fit_length(noise, N_SAMPLES, self.rng)
        snr = float(self.rng.uniform(0.0, 20.0))
        noisy = mix_at_snr(clean, noise, snr, self.rng)
        # Scale clean and noisy by the SAME factor so the mask target stays
        # consistent (scaling them separately would distort clean/noisy ratio).
        peak = max(1e-6, float(np.max(np.abs(noisy))))
        scale = 1.0 / peak if peak > 1.0 else 1.0
        return (clean * scale).astype(np.float32), (noisy * scale).astype(np.float32)


def batch_from(data: PairData, paths):
    cleans, noisies = [], []
    for p in paths:
        c, n = data.pair(p)
        cleans.append(c)
        noisies.append(n)
    return torch.from_numpy(np.stack(cleans)), torch.from_numpy(np.stack(noisies))


# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------
def si_sdr(ref, est):
    ref, est = ref.detach(), est.detach()
    alpha = (ref * est).sum(dim=1, keepdim=True) / (ref * ref).sum(dim=1, keepdim=True).clamp(1e-8)
    proj = alpha * ref
    err = est - proj
    return float((10 * torch.log10((proj * proj).sum(dim=1) / (err * err).sum(dim=1).clamp(1e-8))).mean())


def make_fixed_set(data: PairData, paths, n=120):
    """Pre-generate a fixed set of (clean, noisy) pairs so validation is stable."""
    pairs = []
    for p in paths[:n]:
        c, x = data.pair(p)
        pairs.append((torch.from_numpy(c), torch.from_numpy(x)))
    return pairs


@torch.no_grad()
def evaluate(model, fixed_pairs):
    model.eval()
    gains = []
    for i in range(0, len(fixed_pairs), 16):
        chunk = fixed_pairs[i:i + 16]
        c = torch.stack([p[0] for p in chunk])
        n = torch.stack([p[1] for p in chunk])
        X = stft(n)
        mask = model(X.abs().unsqueeze(1))
        est_mag = mask.squeeze(1) * X.abs()
        est = istft(est_mag * torch.exp(1j * torch.angle(X)))
        gains.append(si_sdr(c, est) - si_sdr(c, n))
    model.train()
    return float(np.mean(gains)) if gains else 0.0


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main(argv=None):
    p = argparse.ArgumentParser(description="Train the U-Net denoiser (CPU).")
    p.add_argument("--clean-dir", type=Path, default=DATA / "voicebank" / "clean_trainset_28spk_wav")
    p.add_argument("--noise-dir", type=Path, default=DATA / "demand")
    p.add_argument("--epochs", type=int, default=20)
    p.add_argument("--batch", type=int, default=16)
    p.add_argument("--lr", type=float, default=3e-4)
    p.add_argument("--limit", type=int, default=None, help="cap number of clean files")
    p.add_argument("--val-speakers", type=int, default=VAL_SPEAKERS)
    p.add_argument("--resume", action="store_true")
    p.add_argument("--seed", type=int, default=0)
    args = p.parse_args(argv)

    clean_files = find_audio(args.clean_dir)
    noise_files = find_audio(args.noise_dir)
    if not clean_files or not noise_files:
        print(f"missing data: clean={len(clean_files)} noise={len(noise_files)}", file=sys.stderr)
        return 2

    speakers = sorted({speaker_of(f) for f in clean_files})
    rng = random.Random(args.seed)
    val_speakers = set(rng.sample(speakers, min(args.val_speakers, len(speakers) - 1)))
    train_files = [f for f in clean_files if speaker_of(f) not in val_speakers]
    val_files = [f for f in clean_files if speaker_of(f) in val_speakers]
    if args.limit:
        train_files = train_files[:args.limit]
    print(f"clean {len(clean_files)}  noise {len(noise_files)}")
    print(f"train {len(train_files)}  val {len(val_files)}  held-out speakers {sorted(val_speakers)}")

    train_data = PairData(train_files, noise_files, seed=args.seed)
    val_data = PairData(val_files, noise_files, seed=args.seed + 1)
    val_set = make_fixed_set(val_data, val_files, n=120)

    model = UNet()
    n_params = sum(q.numel() for q in model.parameters())
    print(f"parameters {n_params:,}")
    opt = torch.optim.Adam(model.parameters(), lr=args.lr)

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    ckpt = MODEL_DIR / "denoiser.pt"
    start_epoch = 0
    history = []
    if args.resume and ckpt.exists():
        state = torch.load(ckpt, map_location="cpu")
        model.load_state_dict(state["model"])
        opt.load_state_dict(state["opt"])
        start_epoch = state["epoch"]
        history = state.get("history", [])
        best = state.get("val_si_sdr_gain", -1e9)
        print(f"resumed from epoch {start_epoch} (best +{best:.2f} dB)")

    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    best = -1e9
    for epoch in range(start_epoch, args.epochs):
        random.Random(epoch).shuffle(train_files)
        total, seen = 0.0, 0
        te = time.perf_counter()
        for i in range(0, len(train_files), args.batch):
            c, n = batch_from(train_data, train_files[i:i + args.batch])
            Xn = stft(n)
            Xc = stft(c)
            mask = model(Xn.abs().unsqueeze(1))
            est_mag = mask.squeeze(1) * Xn.abs()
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
            torch.save({
                "model": model.state_dict(), "opt": opt.state_dict(),
                "epoch": epoch + 1, "history": history,
                "n_params": n_params, "val_si_sdr_gain": val_gain,
            }, ckpt)
            print(f"  saved best (+{best:.2f} dB)")
        (METRICS_DIR / "denoiser_history.json").write_text(json.dumps(history, indent=2) + "\n", encoding="utf-8")

    print(f"\nbest val SI-SDR gain {best:+.2f} dB")
    print(f"saved {ckpt}")
    print(f"total wall {(time.perf_counter()-t0)/60:.1f} min")
    return 0


if __name__ == "__main__":
    sys.exit(main())
