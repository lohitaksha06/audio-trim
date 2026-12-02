#!/usr/bin/env python3
"""Router: a decision tree over the diagnoser's outputs -> repair chain.

The diagnoser predicts (SNR, clipped %). The router maps those two numbers to
one of four pipelines, using ORACLE labels: for each clip we actually apply each
pipeline, measure SI-SDR, and keep the best. A shallow decision tree is fit on
the diagnoser's predictions so the rule is readable and honest.

    python scripts/train_router.py --clips 400

CPU, runs in a few minutes.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

sys.path.insert(0, str(Path(__file__).resolve().parent))
from preprocess import SR, find_audio, fit_length, load_audio, mix_at_snr, resample_to_16k, speaker_of
from train_denoiser import UNet, stft, istft, si_sdr
from train_declipper import DeclipNet
from train_diagnoser import Diagnoser, log_mel_batch

torch.set_num_threads(4)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
MODEL_DIR = ROOT / "outputs" / "models"
OUT = ROOT / "outputs"

SECONDS = 1.0
N_SAMPLES = int(SECONDS * SR)
PIPELINES = ["none", "denoise", "declip", "both"]


def denoise(x, denoiser):
    X = stft(x)
    mask = denoiser(X.abs().unsqueeze(1))
    return istft(mask.squeeze(1) * X.abs() * torch.exp(1j * torch.angle(X)))


def declip(x, declipper):
    X = stft(x)
    mask = declipper(X.abs().unsqueeze(1))
    return istft(mask.squeeze(1) * X.abs() * torch.exp(1j * torch.angle(X)))


def apply_pipeline(name, x, denoiser, declipper):
    """x is (1, N). Returns (1, N)."""
    if name == "none":
        return x
    if name == "denoise":
        return denoise(x, denoiser)
    if name == "declip":
        return declip(x, declipper)
    if name == "both":  # declip then denoise
        return denoise(declip(x, declipper), denoiser)
    raise ValueError(name)


def degrade(clean, noise, rng, snr):
    """Return (degraded, clean) with BOTH noise and clipping applied."""
    n = mix_at_snr(clean, noise, snr, rng)
    peak = max(1e-6, float(np.max(np.abs(n))))
    scale = 1.0 / peak if peak > 1.0 else 1.0
    n = n * scale
    c = clean * scale
    clip_thr = float(np.max(np.abs(n))) * rng.uniform(0.3, 0.95)
    degraded = np.clip(n, -clip_thr, clip_thr)
    return degraded.astype(np.float32), c.astype(np.float32)


def main(argv=None):
    p = argparse.ArgumentParser(description="Train the decision-tree router.")
    p.add_argument("--clean-dir", type=Path, default=DATA / "voicebank" / "clean_trainset_28spk_wav")
    p.add_argument("--noise-dir", type=Path, default=DATA / "demand")
    p.add_argument("--clips", type=int, default=400)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--max-depth", type=int, default=3)
    args = p.parse_args(argv)

    for name in ["diagnoser.pt", "denoiser.pt", "declipper.pt"]:
        if not (MODEL_DIR / name).exists():
            print(f"missing {MODEL_DIR / name} — train it first", file=sys.stderr)
            return 2

    diagnoser = Diagnoser()
    diagnoser.load_state_dict(torch.load(MODEL_DIR / "diagnoser.pt", map_location="cpu"))
    diagnoser.eval()

    denoiser = UNet()
    denoiser.load_state_dict(torch.load(MODEL_DIR / "denoiser.pt", map_location="cpu")["model"])
    denoiser.eval()

    declipper = DeclipNet()
    declipper.load_state_dict(torch.load(MODEL_DIR / "declipper.pt", map_location="cpu")["model"])
    declipper.eval()

    clean_files = find_audio(args.clean_dir)
    noise_files = find_audio(args.noise_dir)
    if not clean_files or not noise_files:
        print("missing data", file=sys.stderr)
        return 2

    rng = np.random.default_rng(args.seed)
    import random
    rr = random.Random(args.seed)
    files = list(clean_files)
    rr.shuffle(files)
    files = files[:args.clips]

    rows, labels, oracle_gain = [], [], []
    with torch.no_grad():
        for path in files:
            clean, sr = load_audio(path)
            clean = resample_to_16k(clean, sr)
            clean = fit_length(clean, N_SAMPLES, rng)
            noise_path = noise_files[int(rng.integers(len(noise_files)))]
            noise, nsr = load_audio(noise_path)
            noise = resample_to_16k(noise, nsr)
            noise = fit_length(noise, N_SAMPLES, rng)
            snr = float(rng.uniform(0.0, 20.0))
            degraded, clean_t = degrade(clean, noise, rng, snr)
            d = torch.from_numpy(degraded).unsqueeze(0)
            c = torch.from_numpy(clean_t).unsqueeze(0)

            # diagnoser prediction on the degraded clip
            feats = log_mel_batch(degraded[None, :])
            pred_snr, pred_clip = diagnoser(feats)
            pred_snr = float(pred_snr.item())
            pred_clip = float(pred_clip.item())

            best_name, best_gain = None, -1e9
            for pl in PIPELINES:
                out = apply_pipeline(pl, d, denoiser, declipper)
                gain = si_sdr(c, out) - si_sdr(c, d)
                if gain > best_gain:
                    best_gain, best_name = gain, pl
            rows.append([pred_snr, pred_clip])
            labels.append(best_name)
            oracle_gain.append(best_gain)

    from sklearn.tree import DecisionTreeClassifier, export_text

    X = np.asarray(rows, dtype=np.float32)
    y = np.asarray(labels)
    # speaker-disjoint-ish: hold out 20% by index (clips are already shuffled)
    n = len(y)
    n_val = max(1, n // 5)
    tree = DecisionTreeClassifier(max_depth=args.max_depth, class_weight="balanced", random_state=args.seed)
    tree.fit(X[:-n_val], y[:-n_val])
    pred = tree.predict(X[-n_val:])
    agree = float(np.mean(pred == y[-n_val:]))

    print(f"clips {n}  pipelines {PIPELINES}")
    print(f"oracle mean gain {float(np.mean(oracle_gain)):+.2f} dB")
    print("\nlearned tree:")
    print(export_text(tree, feature_names=["pred_snr_db", "pred_clip_frac"]))
    print(f"held-out agreement with oracle: {agree:.2%}")

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "router_tree.txt").write_text(export_text(tree, feature_names=["pred_snr_db", "pred_clip_frac"]), encoding="utf-8")
    import json as _json
    (_json and (OUT / "router_metrics.json").write_text(_json.dumps({
        "clips": n, "pipelines": PIPELINES, "max_depth": args.max_depth,
        "oracle_mean_gain_db": round(float(np.mean(oracle_gain)), 3),
        "heldout_agreement": round(agree, 4),
        "class_counts": {k: int((y == k).sum()) for k in PIPELINES},
    }, indent=2) + "\n", encoding="utf-8"))
    print(f"\nsaved {OUT / 'router_tree.txt'} and router_metrics.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
