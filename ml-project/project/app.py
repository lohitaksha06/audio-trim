#!/usr/bin/env python3
"""Fix my recording (ML term-project demo; Audelle is a separate product).

One page, three steps:

    1. give a recording  (upload a file, or record with the microphone)
    2. press "Fix my recording"
    3. read the two numbers, play the cleaned audio

Nothing is trained here; the page loads the saved checkpoints:

    outputs/models/diagnoser.pt      -> SNR (dB) and clipped fraction
    outputs/models/denoiser.pt       -> the cleaned audio
    outputs/models/declipper_td.pt   -> optional clipping repair

Run locally:

    python app.py                 # http://127.0.0.1:7860
    python app.py --share         # public link (needed on Colab)

Requires: torch, gradio, soundfile, numpy, matplotlib.
    pip install torch --index-url https://download.pytorch.org/whl/cpu
    pip install gradio soundfile
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scripts"))

from preprocess import (  # noqa: E402
    SR,
    load_audio,
    make_demo_clip,
    normalise_peak,
    resample_to_16k,
    write_wav,
)

OUT = ROOT / "outputs"
DEMO_DIR = OUT / "demo"
MODEL_DIR = OUT / "models"

MAX_SECONDS = 60.0          # keep the demo snappy
MIN_SECONDS = 0.30

_CACHE: dict[str, object] = {}


# ---------------------------------------------------------------------------
# Audio input
# ---------------------------------------------------------------------------
def read_any(path: str | Path) -> np.ndarray:
    """Read any common audio file and return 16 kHz mono float32."""
    path = Path(path)
    try:
        x, sr = load_audio(path)
    except Exception:  # noqa: BLE001 - mp3/m4a/webm need a decoder
        import librosa  # noqa: PLC0415

        x, sr = librosa.load(str(path), sr=None, mono=True)
    x = np.asarray(x, dtype=np.float32)
    if sr != SR:
        x = resample_to_16k(x, sr)
    if x.size > MAX_SECONDS * SR:
        x = x[: int(MAX_SECONDS * SR)]
    peak = float(np.max(np.abs(x)) + 1e-12)
    if peak < 0.05:          # very quiet file: bring it up for the plots
        x = x / peak * 0.95
    return x.astype(np.float32)


# ---------------------------------------------------------------------------
# Models (loaded once, lazily)
# ---------------------------------------------------------------------------
def models():
    if "all" not in _CACHE:
        from demo import load_denoiser, load_diagnoser  # noqa: PLC0415

        _CACHE["diagnoser"] = load_diagnoser(MODEL_DIR / "diagnoser.pt")
        den = MODEL_DIR / "denoiser.pt"
        _CACHE["denoiser"] = load_denoiser(den) if den.is_file() else None
        _CACHE["declipper"] = _load_declipper()
        _CACHE["all"] = True
    return _CACHE


def _load_declipper():
    path = MODEL_DIR / "declipper_td.pt"
    if not path.is_file():
        return None
    import torch  # noqa: PLC0415
    from train_declipper_td import WaveUNet  # noqa: PLC0415

    state = torch.load(path, map_location="cpu")
    net = WaveUNet()
    net.load_state_dict(state.get("model", state))
    net.eval()
    return net


# ---------------------------------------------------------------------------
# Cleaning
# ---------------------------------------------------------------------------
def denoise_clip(wav: np.ndarray) -> np.ndarray:
    from demo import denoise  # noqa: PLC0415

    den = models()["denoiser"]
    if den is None:
        return wav
    return denoise(den, wav)


def declip_td(wav: np.ndarray, block: int = 8000) -> np.ndarray:
    """Overlap-add the 0.5 s time-domain declipper over a longer clip."""
    import torch  # noqa: PLC0415

    net = models()["declipper"]
    if net is None:
        return wav

    hop = block // 2
    window = np.hanning(block).astype(np.float32)
    if wav.size < block:
        wav = np.pad(wav, (0, block - wav.size))
    total = wav.size
    acc = np.zeros(total + block, dtype=np.float64)
    wsum = np.zeros(total + block, dtype=np.float64)
    pad = np.pad(wav, (0, block))

    with torch.no_grad():
        for start in range(0, total, hop):
            seg = pad[start:start + block]
            peak = float(np.max(np.abs(seg)) + 1e-9)
            if peak < 1e-4:
                continue
            x = torch.from_numpy(seg / peak).view(1, 1, -1)
            y = net(x).view(-1).numpy() * peak
            acc[start:start + block] += y * window
            wsum[start:start + block] += window
    out = acc[:total] / np.maximum(wsum[:total], 1e-6)
    return out.astype(np.float32)


# ---------------------------------------------------------------------------
# Measurements
# ---------------------------------------------------------------------------
def diagnose_clip(wav: np.ndarray) -> tuple[float, float]:
    from demo import diagnose  # noqa: PLC0415

    return diagnose(models()["diagnoser"], wav)


def dsp_baseline(wav: np.ndarray) -> tuple[float, bool]:
    from evaluate import dsp_clip_present, dsp_snr  # noqa: PLC0415

    snr, _reliable = dsp_snr(wav)
    return float(snr), bool(dsp_clip_present(wav))


def rms_db(x: np.ndarray) -> float:
    r = float(np.sqrt(np.mean(np.square(x, dtype=np.float64)) + 1e-12))
    return 20.0 * np.log10(r + 1e-12)


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------
def _plt():
    import matplotlib  # noqa: PLC0415

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt  # noqa: PLC0415

    return plt


def waveform_figure(before: np.ndarray, after: np.ndarray):
    plt = _plt()
    t = np.arange(before.size) / SR
    fig, axes = plt.subplots(2, 1, figsize=(7.2, 3.4), sharex=True)
    axes[0].plot(t, before, color="#c0392b", linewidth=0.45)
    axes[0].set_title("before", loc="left", fontsize=10)
    axes[1].plot(np.arange(after.size) / SR, after, color="#2f6db3",
                 linewidth=0.45)
    axes[1].set_title("after", loc="left", fontsize=10)
    for ax in axes:
        ax.set_ylabel("amplitude", fontsize=8)
        ax.tick_params(labelsize=7)
        ax.grid(alpha=0.25, linewidth=0.5)
        ax.set_ylim(-1.02, 1.02)
    axes[-1].set_xlabel("seconds", fontsize=8)
    fig.tight_layout()
    return fig


def spectrogram_figure(before: np.ndarray, after: np.ndarray):
    plt = _plt()
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.5), sharey=True)
    for ax, sig, title in ((axes[0], before, "before"),
                           (axes[1], after, "after")):
        s = _spec_db(sig)
        ax.imshow(s, origin="lower", aspect="auto", cmap="magma",
                  vmin=s.max() - 70, vmax=s.max())
        ax.set_title(title, loc="left", fontsize=10)
        ax.set_xlabel("time", fontsize=8)
        ax.tick_params(labelsize=7)
    axes[0].set_ylabel("frequency", fontsize=8)
    fig.tight_layout()
    return fig


def _spec_db(x: np.ndarray, n_fft: int = 512, hop: int = 160) -> np.ndarray:
    if x.size < n_fft:
        x = np.pad(x, (0, n_fft - x.size))
    n_frames = 1 + (x.size - n_fft) // hop
    idx = np.arange(n_fft)[None, :] + hop * np.arange(n_frames)[:, None]
    frames = x[idx] * np.hanning(n_fft)[None, :]
    mag = np.abs(np.fft.rfft(frames, axis=1)).T
    return 20.0 * np.log10(mag + 1e-8)


# ---------------------------------------------------------------------------
# The button
# ---------------------------------------------------------------------------
def run(path: str | None, do_declip: bool):
    if not path:
        return ("**Add a recording first** — upload a file or press the record "
                "button.", None, None, None, {})

    try:
        x = read_any(path)
    except Exception as exc:  # noqa: BLE001
        return (f"**Could not read that file.** ({type(exc).__name__}: {exc})",
                None, None, None, {})

    if x.size < MIN_SECONDS * SR:
        return (f"**Too short.** Please give at least {MIN_SECONDS:.2f} s.",
                None, None, None, {})

    models()
    snr_in, clip_in = diagnose_clip(x)
    dsp_snr_db, dsp_clipped = dsp_baseline(x)

    y = denoise_clip(x)
    declipped = False
    if do_declip and models()["declipper"] is not None:
        y = declip_td(y)
        declipped = True

    # keep the cleaned clip at a sane level
    y = normalise_peak(y, min(0.95, max(0.2, float(np.max(np.abs(x)) + 1e-9))))

    snr_out, clip_out = diagnose_clip(y)

    DEMO_DIR.mkdir(parents=True, exist_ok=True)
    stem = "live"
    in_path = DEMO_DIR / f"{stem}_input.wav"
    out_path = DEMO_DIR / f"{stem}_clean.wav"
    write_wav(in_path, x)
    write_wav(out_path, y)

    verdict = _verdict(snr_in)
    md = (
        f"### {verdict}\n\n"
        "| | this recording | after cleaning |\n"
        "| --- | ---: | ---: |\n"
        f"| **SNR** (signal-to-noise, dB) | {snr_in:.1f} | {snr_out:.1f} |\n"
        f"| **clipped fraction** | {clip_in * 100:.2f}% | {clip_out * 100:.2f}% |\n"
        f"| loudness (RMS, dBFS) | {rms_db(x):.1f} | {rms_db(y):.1f} |\n\n"
        f"Old DSP estimate: **{dsp_snr_db:.1f} dB** "
        f"and clipping **{'yes' if dsp_clipped else 'no'}** "
        "(it cannot give a percentage).\n\n"
        f"Duration {x.size / SR:.2f} s. "
        f"{'Clipping repair was also applied.' if declipped else ''} "
        "The 'after' rows are the model's own estimate on the cleaned file."
    )

    detail = {
        "seconds": round(x.size / SR, 3),
        "model": {"snr_in": round(snr_in, 2), "clip_in": round(clip_in, 5),
                  "snr_out": round(snr_out, 2), "clip_out": round(clip_out, 5)},
        "dsp": {"snr": round(dsp_snr_db, 2), "clipped": dsp_clipped},
        "declipped": declipped,
    }
    return (md, str(out_path), waveform_figure(x, y),
            spectrogram_figure(x, y), detail)


def _verdict(snr_db: float) -> str:
    if snr_db < 5:
        return "Very noisy — the speech is almost buried."
    if snr_db < 12:
        return "Noisy — noticeable hiss or rumble behind the voice."
    if snr_db < 20:
        return "Mildly noisy — usable, but not clean."
    return "Already clean — little noise to remove."


def example_clip():
    rng = np.random.default_rng()
    clip = make_demo_clip(rng, seconds=3.0)
    DEMO_DIR.mkdir(parents=True, exist_ok=True)
    path = DEMO_DIR / "example_damaged.wav"
    write_wav(path, clip["audio"])
    return str(path)


def autodemo_run():
    """Open the page with a damaged example already processed.

    Used for screenshots and for a presenter who wants the demo to start
    loaded: ``python app.py --autodemo``.
    """
    path = example_clip()
    md, audio, wave, spec, detail = run(path, False)
    return path, md, audio, wave, spec, detail


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------
def build(autodemo: bool = False):
    import gradio as gr  # noqa: PLC0415

    with gr.Blocks(title="Fix my recording — ML demo") as page:
        gr.Markdown(
            "# Fix my recording — ML term-project demo\n"
            "Give a voice recording. The model says **how noisy** and **how "
            "clipped** it is, then writes a **cleaned** version you can play "
            "back.\n\n"
            "*Upload a file, or record straight from the microphone.*"
        )

        with gr.Row():
            with gr.Column(scale=1):
                audio_in = gr.Audio(
                    sources=["upload", "microphone"], type="filepath",
                    label="1 · Your recording", interactive=True,
                )
                with gr.Row():
                    go = gr.Button("Fix my recording", variant="primary",
                                   scale=2)
                    demo_btn = gr.Button("Try a damaged example", scale=1)
                with gr.Accordion("Advanced", open=False):
                    declip_cb = gr.Checkbox(
                        value=False,
                        label="Also try to repair clipping "
                              "(experimental, about +2 dB in testing)",
                    )
            with gr.Column(scale=1):
                summary = gr.Markdown(
                    "The readings and the cleaned audio appear here."
                )
                audio_out = gr.Audio(label="2 · Cleaned audio",
                                     type="filepath", interactive=False)

        with gr.Row():
            plot_wave = gr.Plot(label="Waveform: before vs after")
            plot_spec = gr.Plot(label="Spectrogram: before vs after")

        with gr.Accordion("Raw numbers (JSON)", open=False):
            details = gr.JSON(label=None)

        go.click(fn=run, inputs=[audio_in, declip_cb],
                 outputs=[summary, audio_out, plot_wave, plot_spec, details])
        demo_btn.click(fn=example_clip, inputs=None, outputs=audio_in)
        audio_in.change(fn=run, inputs=[audio_in, declip_cb],
                        outputs=[summary, audio_out, plot_wave, plot_spec,
                                 details])
        if autodemo:
            page.load(fn=autodemo_run, inputs=None,
                      outputs=[audio_in, summary, audio_out, plot_wave,
                               plot_spec, details])

        gr.Markdown(
            "---\n"
            "Standalone ML term-project demo. **Audelle is a separate product** "
            "(it runs its own DSP repair on its own site). On unseen speakers: SNR error **2.09 dB** "
            "(DSP **4.91 dB**), SNR correlation **0.945**."
        )
    return page


def main() -> int:
    p = argparse.ArgumentParser(description="ML term-project demo (Audelle is a separate product).")
    p.add_argument("--share", action="store_true", help="public gradio link")
    p.add_argument("--port", type=int, default=7860)
    p.add_argument("--autodemo", action="store_true",
                   help="open with a damaged example already processed")
    args = p.parse_args()

    for need, name in ((MODEL_DIR / "diagnoser.pt", "diagnoser"),
                       (MODEL_DIR / "denoiser.pt", "denoiser")):
        if not need.is_file():
            print(f"warning: {name} checkpoint missing at {need}")
    if not (MODEL_DIR / "declipper_td.pt").is_file():
        print("note: declipper_td.pt missing — the clipping option will be off")

    import gradio as gr  # noqa: PLC0415

    page = build(autodemo=args.autodemo)
    page.queue()
    page.launch(share=args.share, server_port=args.port,
                theme=gr.themes.Soft(),
                show_error=True, inbrowser=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
