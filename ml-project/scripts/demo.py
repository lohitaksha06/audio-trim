#!/usr/bin/env python3
"""Single-file demo: diagnose (and optionally denoise) any recording.

Loads the saved checkpoints and prints, for one audio file:

    predicted SNR (dB) and clipped fraction   <- the diagnoser
    the shipped DSP estimate (SNR, clipping)  <- the baseline it beats

and, with ``--denoise``, writes a denoised WAV next to the input.

    python scripts/demo.py --audio path/to/recording.wav
    python scripts/demo.py --audio recording.wav --denoise
    python scripts/demo.py --smoke          # no data needed, proves the path

The diagnoser is a regressor, so no ground-truth labels are required to run it
on a new recording -- that is what makes it demo-able live.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))

from preprocess import (  # noqa: E402
    SR,
    hard_clip,
    load_audio,
    mix_at_snr,
    normalise_peak,
    resample_to_16k,
    synth_noise,
    synth_speech,
    write_wav,
)
from train_diagnoser import Diagnoser, log_mel_batch, predict  # noqa: E402
from evaluate import dsp_clip_present, dsp_snr  # noqa: E402
from train_denoiser import UNet, istft, stft  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
DEMO_DIR = OUT / "demo"
MODEL = OUT / "models" / "diagnoser.pt"
DENOISER = OUT / "models" / "denoiser.pt"


# ---------------------------------------------------------------------------
# Loading / inference
# ---------------------------------------------------------------------------
def load_diagnoser(path: Path) -> Diagnoser:
    state = torch.load(path, map_location="cpu")
    if isinstance(state, dict) and "model" in state and "state_dict" not in state:
        state = state["model"]
    model = Diagnoser()
    model.load_state_dict(state)
    model.eval()
    return model


def load_denoiser(path: Path) -> UNet:
    state = torch.load(path, map_location="cpu")
    sd = state.get("model", state) if isinstance(state, dict) else state
    model = UNet()
    model.load_state_dict(sd)
    model.eval()
    return model


@torch.no_grad()
def diagnose(model: Diagnoser, wav: np.ndarray) -> tuple[float, float]:
    feats = log_mel_batch(wav[None, :].astype(np.float32))
    snr, clip = predict(model, feats)
    return float(snr[0]), float(clip[0])


@torch.no_grad()
def denoise(model: UNet, wav: np.ndarray) -> np.ndarray:
    x = torch.from_numpy(np.ascontiguousarray(wav, dtype=np.float32))
    spec = stft(x)
    mask = model(spec.abs().unsqueeze(0).unsqueeze(0)).squeeze(0).squeeze(0)
    est = mask * spec.abs() * torch.exp(1j * torch.angle(spec))
    return istft(est, length=x.shape[0]).numpy().astype(np.float32)


def rms_db(x: np.ndarray) -> float:
    r = float(np.sqrt(np.mean(np.square(x, dtype=np.float64)) + 1e-12))
    return 20.0 * np.log10(r + 1e-12)


# ---------------------------------------------------------------------------
# Optional waveform figure
# ---------------------------------------------------------------------------
def save_waveform_figure(wav, denoised, path: Path) -> str | None:
    try:
        import matplotlib  # noqa: PLC0415
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt  # noqa: PLC0415
    except Exception as exc:  # noqa: BLE001
        return f"matplotlib unavailable ({type(exc).__name__})"
    t = np.arange(wav.size) / SR
    n = 2 if denoised is not None else 1
    fig, axes = plt.subplots(n, 1, figsize=(10, 2.6 * n), sharex=True)
    axes = np.atleast_1d(axes)
    axes[0].plot(t, wav, color="#c0392b", linewidth=0.5)
    axes[0].set_title("input")
    axes[0].set_ylabel("amplitude")
    if denoised is not None:
        axes[1].plot(t[:denoised.size], denoised, color="#2f6db3", linewidth=0.5)
        axes[1].set_title("denoised")
        axes[1].set_ylabel("amplitude")
    axes[-1].set_xlabel("seconds")
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return None


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Diagnose (and optionally denoise) audio.")
    p.add_argument("--audio", type=Path, default=None, help="WAV/FLAC/OGG to analyse")
    p.add_argument("--model", type=Path, default=MODEL)
    p.add_argument("--denoiser", type=Path, default=DENOISER)
    p.add_argument("--denoise", action="store_true", help="also write a denoised WAV")
    p.add_argument("--smoke", action="store_true",
                   help="synthesise a damaged clip in memory (no file needed)")
    p.add_argument("--seconds", type=float, default=2.0, help="smoke clip length")
    p.add_argument("--seed", type=int, default=3)
    p.add_argument("--out-dir", type=Path, default=DEMO_DIR)
    args = p.parse_args(argv)

    torch.set_num_threads(4)
    args.out_dir.mkdir(parents=True, exist_ok=True)

    if args.smoke:
        rng = np.random.default_rng(args.seed)
        n = int(args.seconds * SR)
        speech = synth_speech(n, rng)
        noise = synth_noise(n, rng)
        true_snr = float(rng.uniform(0.0, 30.0))
        mixed = normalise_peak(mix_at_snr(speech, noise, true_snr, rng), 0.9)
        threshold = float(np.max(np.abs(mixed)) * rng.uniform(0.15, 0.9))
        wav, true_clip = hard_clip(mixed, threshold)
        stem = "smoke"
        truth = (true_snr, true_clip)
        print(f"[smoke] synthetic damaged clip: true SNR {true_snr:.2f} dB, "
              f"true clipped fraction {true_clip:.4f}")
    elif args.audio:
        if not args.audio.is_file():
            print(f"audio not found: {args.audio}", file=sys.stderr)
            return 2
        x, sr = load_audio(args.audio)
        wav = resample_to_16k(x, sr)
        stem = args.audio.stem
        truth = None
        print(f"[file] {args.audio}  ({wav.size / SR:.2f}s @ {SR} Hz)")
    else:
        print("pass --audio <file> or --smoke", file=sys.stderr)
        return 2

    if wav.size < SR // 4:
        print(f"clip too short ({wav.size / SR:.2f}s); need at least 0.25s",
              file=sys.stderr)
        return 2

    if not args.model.is_file():
        print(f"diagnoser not found: {args.model}", file=sys.stderr)
        return 2
    model = load_diagnoser(args.model)

    snr_pred, clip_pred = diagnose(model, wav)
    dsp_snr_db, dsp_reliable = dsp_snr(wav)
    dsp_clipped = dsp_clip_present(wav)

    denoised = None
    if args.denoise:
        if not args.denoiser.is_file():
            print(f"denoiser not found: {args.denoiser}", file=sys.stderr)
        else:
            print("denoising ...")
            denoised = denoise(load_denoiser(args.denoiser), wav)

    # ---- report -----------------------------------------------------------
    print("\n" + "=" * 62)
    print("  AUDIO DIAGNOSIS")
    print("=" * 62)
    print(f"  {'':22s}{'model':>14s}{'DSP baseline':>16s}")
    print(f"  {'SNR (dB)':22s}{snr_pred:>14.2f}{dsp_snr_db:>16.2f}")
    print(f"  {'clipped fraction':22s}{clip_pred:>14.4f}"
          f"{('yes' if dsp_clipped else 'no'):>16s}")
    if truth is not None:
        print(f"  {'(synthetic truth)':22s}{truth[0]:>14.2f}{truth[1]:>16.4f}")
    print(f"  {'DSP estimate reliable':22s}{'-':>14s}"
          f"{('yes' if dsp_reliable else 'no'):>16s}")
    print("=" * 62)

    if denoised is not None:
        in_path = args.out_dir / f"{stem}_input.wav"
        out_path = args.out_dir / f"{stem}_denoised.wav"
        write_wav(in_path, wav)
        write_wav(out_path, denoised)
        print(f"  input RMS    {rms_db(wav):7.2f} dBFS   -> {in_path}")
        print(f"  denoised RMS {rms_db(denoised):7.2f} dBFS   -> {out_path}")
        print("  (SI-SDR needs a clean reference, so it is not reported here.)")
        fig_note = save_waveform_figure(wav, denoised,
                                        args.out_dir / f"{stem}_waveforms.png")
        if fig_note:
            print(f"  figure not saved: {fig_note}")
        else:
            print(f"  figure        {args.out_dir / f'{stem}_waveforms.png'}")

    result = {
        "source": "smoke" if args.smoke else str(args.audio),
        "seconds": round(float(wav.size / SR), 3),
        "model": {"snr_db": round(snr_pred, 3),
                  "clipped_fraction": round(clip_pred, 5)},
        "dsp": {"snr_db": round(dsp_snr_db, 3),
                "clipped": bool(dsp_clipped),
                "reliable": bool(dsp_reliable)},
        "denoised": denoised is not None,
    }
    if truth is not None:
        result["truth"] = {"snr_db": round(truth[0], 3),
                           "clipped_fraction": round(truth[1], 5)}
    out_json = args.out_dir / f"{stem}_result.json"
    out_json.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"\n  result -> {out_json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
