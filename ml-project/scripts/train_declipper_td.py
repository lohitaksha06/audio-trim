#!/usr/bin/env python3
"""Time-domain declipper (1D Wave-U-Net), trained on CPU.

The magnitude-mask declipper failed because clipping distorts PHASE, which a
magnitude mask cannot recover. This model works directly on the waveform, so it
can reconstruct the flattened peaks including their phase. It predicts a
residual added to the clipped input.

    python scripts/train_declipper_td.py --limit 5000 --epochs 12

CPU only, ~0.16M parameters.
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

torch.set_num_threads(4)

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

SECONDS = 0.5
N_SAMPLES = int(SECONDS * SR)
VAL_SPEAKERS = 4


def conv(cin, cout, k=11):
    return nn.Sequential(nn.Conv1d(cin, cout, k, padding=k // 2), nn.BatchNorm1d(cout), nn.LeakyReLU(0.2))


class WaveUNet(nn.Module):
    """Predicts a residual; final output is clipped_input + residual."""

    def __init__(self):
        super().__init__()
        self.e1 = conv(1, 16)
        self.e2 = conv(16, 32)
        self.e3 = conv(32, 64)
        self.bott = conv(64, 128)
        self.d3 = conv(128 + 64, 64)
        self.d2 = conv(64 + 32, 32)
        self.d1 = conv(32 + 16, 16)
        self.out = nn.Conv1d(16, 1, 1)
        # Start as the identity (out = clipped input), then learn corrections.
        nn.init.zeros_(self.out.weight)
        nn.init.zeros_(self.out.bias)

    def forward(self, x):  # (B,1,N)
        e1 = self.e1(x)
        e2 = self.e2(F.avg_pool1d(e1, 2))
        e3 = self.e3(F.avg_pool1d(e2, 2))
        b = self.bott(F.avg_pool1d(e3, 2))
        d3 = self.d3(torch.cat([F.interpolate(b, size=e3.shape[-1]), e3], 1))
        d2 = self.d2(torch.cat([F.interpolate(d3, size=e2.shape[-1]), e2], 1))
        d1 = self.d1(torch.cat([F.interpolate(d2, size=e1.shape[-1]), e1], 1))
        return x + self.out(d1)  # residual on the clipped input


class TDData:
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
        clean = clean / peak
        thr = float(self.rng.uniform(0.5, 0.95))
        clipped = np.clip(clean, -thr, thr)
        return clean.astype(np.float32), clipped.astype(np.float32)


def batch_from(data, paths):
    cs, xs = [], []
    for p in paths:
        c, x = data.pair(p)
        cs.append(c)
        xs.append(x)
    return (torch.from_numpy(np.stack(cs)).unsqueeze(1),
            torch.from_numpy(np.stack(xs)).unsqueeze(1))


def make_fixed(data, paths, n=120):
    pairs = []
    for p in paths[:n]:
        c, x = data.pair(p)
        pairs.append((torch.from_numpy(c), torch.from_numpy(x)))
    return pairs


def si_sdr(ref, est):
    ref, est = ref.detach(), est.detach()
    alpha = (ref * est).sum(dim=1, keepdim=True) / (ref * ref).sum(dim=1, keepdim=True).clamp(1e-8)
    proj = alpha * ref
    err = est - proj
    return float((10 * torch.log10((proj * proj).sum(dim=1) / (err * err).sum(dim=1).clamp(1e-8))).mean())


def sisdr_loss(ref, est):
    """Differentiable negative SI-SDR (no detach), for direct optimisation."""
    alpha = (ref * est).sum(dim=1, keepdim=True) / (ref * ref).sum(dim=1, keepdim=True).clamp(1e-8)
    proj = alpha * ref
    err = est - proj
    ratio = (proj * proj).sum(dim=1) / (err * err).sum(dim=1).clamp(1e-8)
    return -(10 * torch.log10(ratio.clamp(1e-10))).mean() / 20.0


_LOSS_WIN = torch.hann_window(512)


def spectral_loss(ref, est):
    """Log-magnitude STFT loss — targets the harmonics clipping creates."""
    R = torch.stft(ref, 512, 128, 512, _LOSS_WIN, return_complex=True).abs().clamp(1e-6)
    E = torch.stft(est, 512, 128, 512, _LOSS_WIN, return_complex=True).abs().clamp(1e-6)
    return F.l1_loss(torch.log(E), torch.log(R))


@torch.no_grad()
def evaluate(model, fixed):
    model.eval()
    gains = []
    for i in range(0, len(fixed), 16):
        chunk = fixed[i:i + 16]
        c = torch.stack([p[0] for p in chunk]).unsqueeze(1)
        x = torch.stack([p[1] for p in chunk]).unsqueeze(1)
        out = model(x)
        gains.append(si_sdr(c.squeeze(1), out.squeeze(1)) - si_sdr(c.squeeze(1), x.squeeze(1)))
    model.train()
    return float(np.mean(gains)) if gains else 0.0


def main(argv=None):
    p = argparse.ArgumentParser(description="Train a time-domain declipper (CPU).")
    p.add_argument("--clean-dir", type=Path, default=DATA / "voicebank" / "clean_trainset_28spk_wav")
    p.add_argument("--epochs", type=int, default=12)
    p.add_argument("--batch", type=int, default=16)
    p.add_argument("--lr", type=float, default=2e-4)
    p.add_argument("--limit", type=int, default=None)
    p.add_argument("--resume", action="store_true")
    p.add_argument("--seed", type=int, default=0)
    args = p.parse_args(argv)

    files = find_audio(args.clean_dir)
    if not files:
        print("no clean audio", file=sys.stderr)
        return 2

    speakers = sorted({speaker_of(f) for f in files})
    rng = random.Random(args.seed)
    val_spk = set(rng.sample(speakers, min(VAL_SPEAKERS, len(speakers) - 1)))
    train_files = [f for f in files if speaker_of(f) not in val_spk]
    val_files = [f for f in files if speaker_of(f) in val_spk]
    if args.limit:
        train_files = train_files[:args.limit]
    print(f"train {len(train_files)}  val {len(val_files)}  held-out {sorted(val_spk)}")

    train_data = TDData(train_files, seed=args.seed)
    val_set = make_fixed(TDData(val_files, seed=args.seed + 1), val_files)

    model = WaveUNet()
    n_params = sum(q.numel() for q in model.parameters())
    print(f"parameters {n_params:,}")
    opt = torch.optim.Adam(model.parameters(), lr=args.lr)

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    ckpt = MODEL_DIR / "declipper_td.pt"

    start_epoch, history, best = 0, [], -1e9
    if args.resume and ckpt.exists():
        st = torch.load(ckpt, map_location="cpu")
        model.load_state_dict(st["model"])
        opt.load_state_dict(st["opt"])
        start_epoch = st["epoch"]
        history = st.get("history", [])
        best = st.get("val_si_sdr_gain", -1e9)
        print(f"resumed epoch {start_epoch} (best +{best:.2f})")

    t0 = time.perf_counter()
    for epoch in range(start_epoch, args.epochs):
        random.Random(epoch).shuffle(train_files)
        total, seen = 0.0, 0
        te = time.perf_counter()
        for i in range(0, len(train_files), args.batch):
            c, x = batch_from(train_data, train_files[i:i + args.batch])
            out = model(x)
            loss = F.l1_loss(out, c) + 0.5 * sisdr_loss(c.squeeze(1), out.squeeze(1))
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
        print(f"epoch {epoch+1:2d}/{args.epochs}  loss {train_loss:.5f}  val SI-SDR gain {val_gain:+.2f} dB  {dt:.1f}s")
        if val_gain > best:
            best = val_gain
            torch.save({"model": model.state_dict(), "opt": opt.state_dict(),
                        "epoch": epoch + 1, "history": history,
                        "n_params": n_params, "val_si_sdr_gain": val_gain}, ckpt)
            print(f"  saved best (+{best:.2f} dB)")
        (METRICS_DIR / "declipper_td_history.json").write_text(json.dumps(history, indent=2) + "\n", encoding="utf-8")

    print(f"\nbest val SI-SDR gain {best:+.2f} dB\nsaved {ckpt}\ntotal {(time.perf_counter()-t0)/60:.1f} min")
    return 0


if __name__ == "__main__":
    sys.exit(main())
