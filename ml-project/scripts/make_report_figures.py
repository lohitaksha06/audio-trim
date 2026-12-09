#!/usr/bin/env python3
"""Regenerate report-quality figures from the saved result JSONs.

Needs only numpy + matplotlib (no torch, no dataset).  Every number here comes
from the artefacts already in ``outputs/``; nothing is invented.  Run:

    python scripts/make_report_figures.py

Figures are written to ``outputs/figures/fig_*.png``.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
FIG = OUT / "figures"
FIG.mkdir(parents=True, exist_ok=True)

# ---- palette / style -------------------------------------------------------
BLUE = "#2f6db3"
ORANGE = "#e07b39"
GREEN = "#3f9b63"
RED = "#c0392b"
GREY = "#7f8c8d"
plt.rcParams.update({
    "figure.dpi": 120,
    "savefig.dpi": 160,
    "font.size": 10,
    "axes.titlesize": 11,
    "axes.titleweight": "bold",
    "axes.grid": True,
    "grid.alpha": 0.28,
    "axes.spines.top": False,
    "axes.spines.right": False,
})


def load(path: Path, default=None):
    path = Path(path)
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return default


def save(fig, name: str) -> None:
    fig.tight_layout()
    dest = FIG / name
    fig.savefig(dest, bbox_inches="tight")
    plt.close(fig)
    print(f"  wrote {dest.relative_to(ROOT)}")


def annotate_bars(ax, bars, fmt="{:.0f}", dy=0.0):
    for b in bars:
        h = b.get_height()
        ax.annotate(fmt.format(h), (b.get_x() + b.get_width() / 2, h),
                    ha="center", va="bottom", fontsize=8, xytext=(0, 2 + dy),
                    textcoords="offset points")


# ===========================================================================
# 1. Learning curve
# ===========================================================================
def fig_learning_curve():
    tv = load(OUT / "metrics/train_val.json")
    if not tv:
        return
    ep = np.asarray(tv["epoch"])
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].plot(ep, tv["train_loss"], "-o", ms=3, color=BLUE, label="train loss")
    axes[0].plot(ep, tv["val_loss"], "-s", ms=3, color=ORANGE, label="val loss")
    best = int(np.argmin(tv["val_loss"]))
    axes[0].scatter([ep[best]], [tv["val_loss"][best]], s=90, facecolors="none",
                    edgecolors=GREEN, linewidths=2, zorder=5,
                    label=f"best val (epoch {ep[best]})")
    axes[0].set_xlabel("epoch")
    axes[0].set_ylabel("loss (L1, normalised)")
    axes[0].set_title("(a) Training and validation loss")
    axes[0].legend(frameon=False, fontsize=8)

    axes[1].plot(ep, tv["val_mae_snr"], "-o", ms=3, color=GREEN,
                 label="val SNR MAE (dB)")
    axes[1].axhline(tv["baseline_mae_snr"], ls="--", color=RED,
                    label=f"mean-predictor baseline ({tv['baseline_mae_snr']:.2f} dB)")
    axes[1].set_xlabel("epoch")
    axes[1].set_ylabel("MAE (dB)")
    axes[1].set_title("(b) Validation SNR error")
    axes[1].legend(frameon=False, fontsize=8)
    save(fig, "fig_learning_curve.png")


# ===========================================================================
# 2. PCA scree
# ===========================================================================
def fig_pca_scree():
    an = load(OUT / "analysis_summary.json")
    if not an:
        return
    ratio = np.asarray(an["pca"]["explained_variance_ratio"]) * 100
    x = np.arange(1, len(ratio) + 1)
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    bars = ax.bar(x, ratio, color=BLUE, alpha=0.85, label="per component")
    annotate_bars(ax, bars, "{:.1f}", dy=-0.2)
    ax.set_xlabel("principal component")
    ax.set_ylabel("explained variance (%)")
    ax.set_xticks(x)

    cum = an["pca"]["cumulative"]
    xs = sorted(int(k) for k in cum)
    ys = [cum[str(k)] * 100 for k in xs]
    ax2 = ax.twinx()
    ax2.plot(xs, ys, "-o", color=ORANGE, label="cumulative")
    for xi, yi in zip(xs, ys):
        ax2.annotate(f"{yi:.1f}%", (xi, yi), fontsize=8, color=ORANGE,
                     xytext=(4, 4), textcoords="offset points")
    ax2.set_ylabel("cumulative variance (%)")
    ax2.set_ylim(0, 100)
    ax2.grid(False)
    ax.set_title("PCA on the raw log-mel features (800 clips, 8,768 dims)")
    lines = [bars, ax2.lines[0]]
    ax.legend(lines, ["per component", "cumulative"], frameon=False, fontsize=8,
              loc="upper right")
    save(fig, "fig_pca_scree.png")


# ===========================================================================
# 3. Correlation heat-map
# ===========================================================================
def fig_correlation():
    an = load(OUT / "analysis_summary.json")
    if not an:
        return
    corr = an["correlation"]
    names = corr["names"]
    m = np.asarray(corr["matrix"])
    fig, ax = plt.subplots(figsize=(7.6, 6.6))
    im = ax.imshow(m, cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_xticks(range(len(names)))
    ax.set_yticks(range(len(names)))
    ax.set_xticklabels(names, rotation=45, ha="right")
    ax.set_yticklabels(names)
    for i in range(len(names)):
        for j in range(len(names)):
            ax.text(j, i, f"{m[i, j]:.2f}", ha="center", va="center",
                    fontsize=7.5, color="white" if abs(m[i, j]) > 0.55 else "black")
    ax.set_title("Pearson correlation (features + targets)")
    ax.grid(False)
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04, label="r")
    save(fig, "fig_correlation_heatmap.png")


# ===========================================================================
# 4. EDA histograms (parsed from the ASCII report -- real data)
# ===========================================================================
_BIN_RE = re.compile(r"^\s*\[\s*(-?[\d.]+),\s*(-?[\d.]+)\)\s+(\d+)")


def parse_histograms(md_path: Path) -> dict:
    text = md_path.read_text(encoding="utf-8") if md_path.is_file() else ""
    sections: dict[str, list] = {}
    cur = None
    for line in text.splitlines():
        if "SNR (dB)" in line and "n=" in line:
            cur = "snr"
            sections[cur] = []
        elif "clipped fraction" in line and "n=" in line:
            cur = "clip"
            sections[cur] = []
        elif "duration (s)" in line and "n=" in line:
            cur = "duration"
            sections[cur] = []
        else:
            m = _BIN_RE.match(line)
            if m and cur:
                sections[cur].append((float(m.group(1)), float(m.group(2)),
                                      int(m.group(3))))
            elif cur and line.strip() and not line.strip().startswith("["):
                cur = None
    return sections


def fig_eda_histograms():
    hist = parse_histograms(OUT / "eda_report.md")
    if not hist:
        return
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4))
    specs = [
        ("snr", "(a) SNR of the mixtures", "SNR (dB)", BLUE),
        ("clip", "(b) Clipped fraction", "fraction of samples clipped", ORANGE),
        ("duration", "(c) Clip duration", "seconds", GREEN),
    ]
    for ax, (key, title, xlabel, color) in zip(axes, specs):
        bins = hist.get(key, [])
        if not bins:
            ax.set_visible(False)
            continue
        lo = np.array([b[0] for b in bins])
        hi = np.array([b[1] for b in bins])
        counts = np.array([b[2] for b in bins])
        centres = (lo + hi) / 2
        widths = hi - lo
        bars = ax.bar(centres, counts, width=widths * 0.92, color=color, alpha=0.9,
                      edgecolor="white", linewidth=0.6)
        ax.set_title(title)
        ax.set_xlabel(xlabel)
        ax.set_ylabel("clips")
        ax.bar_label(bars, fmt="%d", fontsize=6.5, padding=1)
        ax.margins(y=0.12)
    fig.suptitle(f"EDA distributions (n = {sum(b[2] for b in hist.get('snr', [])):,} clips)",
                 fontsize=12, fontweight="bold")
    save(fig, "fig_eda_histograms.png")


# ===========================================================================
# 5. EDA speakers / splits / noise
# ===========================================================================
def fig_eda_structure():
    eda = load(OUT / "eda_summary.json")
    if not eda:
        return
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.4))
    sp = eda["speaker_counts"]
    axes[0].bar(range(len(sp)), list(sp.values()), color=BLUE, alpha=0.9)
    axes[0].set_xticks(range(len(sp)))
    axes[0].set_xticklabels(list(sp.keys()), rotation=90, fontsize=6.5)
    axes[0].set_title("(a) Clips per speaker")
    axes[0].set_ylabel("clips")

    sc = eda["split_counts"]
    bars = axes[1].bar(["train", "val"], [sc["train"], sc["val"]],
                       color=[BLUE, ORANGE], alpha=0.9)
    annotate_bars(axes[1], bars, "{:,}")
    axes[1].set_title("(b) Speaker-disjoint split")
    axes[1].set_ylabel("clips")
    axes[1].margins(y=0.15)

    nf = eda["noise_files"]
    axes[2].bar(range(len(nf)), list(nf.values()), color=GREEN, alpha=0.9)
    axes[2].set_xticks(range(len(nf)))
    axes[2].set_xticklabels([k.replace(".wav", "") for k in nf.keys()],
                            rotation=90, fontsize=6.5)
    axes[2].set_title("(c) Clips per DEMAND noise file")
    axes[2].set_ylabel("clips")
    fig.suptitle(f"{eda['num_tracks']:,} clips, {eda['n_speakers']} speakers, "
                 f"{eda['n_noise_files']} noise files",
                 fontsize=12, fontweight="bold")
    save(fig, "fig_eda_structure.png")


# ===========================================================================
# 6. Model vs baselines
# ===========================================================================
def fig_model_comparison():
    tv = load(OUT / "metrics/train_val.json")
    te = load(OUT / "metrics/test_eval_manifest.test.json")
    if not tv:
        return
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.2))

    # (a) val: mean predictor vs model
    vals = [tv["baseline_mae_snr"], tv["unseen_mae_snr"]]
    bars = axes[0].bar(["mean\npredictor", "diagnoser"], vals,
                       color=[GREY, BLUE], alpha=0.9)
    annotate_bars(axes[0], bars, "{:.2f} dB")
    axes[0].set_ylabel("SNR MAE (dB)")
    axes[0].set_title("(a) Validation: vs mean predictor")
    axes[0].margins(y=0.15)

    # (b) test: DSP vs model
    if te:
        vals = [te["mae_snr_dsp_db"], te["mae_snr_model_db"]]
        bars = axes[1].bar(["DSP\nbaseline", "diagnoser"], vals,
                           color=[ORANGE, BLUE], alpha=0.9)
        annotate_bars(axes[1], bars, "{:.2f} dB")
        axes[1].set_ylabel("SNR MAE (dB)")
        axes[1].set_title("(b) Held-out test: vs shipped DSP")
        axes[1].margins(y=0.15)

    # (c) clipped-fraction MAE
    vals = [tv["baseline_mae_clip"], tv["unseen_mae_clip"]]
    bars = axes[2].bar(["mean\npredictor", "diagnoser"], vals,
                       color=[GREY, GREEN], alpha=0.9)
    annotate_bars(axes[2], bars, "{:.4f}")
    axes[2].set_ylabel("clipped-fraction MAE")
    axes[2].set_title("(c) Validation: clipped fraction")
    axes[2].margins(y=0.15)
    save(fig, "fig_model_comparison.png")


# ===========================================================================
# 7. Seen vs unseen
# ===========================================================================
def fig_seen_unseen():
    tv = load(OUT / "metrics/train_val.json")
    if not tv:
        return
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    labels = ["seen speakers", "unseen speakers"]
    for ax, seen, unseen, unit, title, fmt in [
        (axes[0], tv["seen_mae_snr"], tv["unseen_mae_snr"], "dB",
         "(a) SNR MAE", "{:.3f} dB"),
        (axes[1], tv["seen_mae_clip"], tv["unseen_mae_clip"], "",
         "(b) Clipped-fraction MAE", "{:.5f}"),
    ]:
        bars = ax.bar(labels, [seen, unseen], color=[BLUE, ORANGE], alpha=0.9)
        annotate_bars(ax, bars, fmt)
        ax.set_ylabel(f"MAE {unit}".strip())
        ax.set_title(title)
        gap = unseen - seen
        ax.annotate(f"gap = {gap:+.4f}", xy=(0.5, 0.92), xycoords="axes fraction",
                    ha="center", fontsize=9, color=RED)
        ax.margins(y=0.22)
    fig.suptitle("Seen-vs-unseen gap: a small gap means the model learned the damage, not the voice",
                 fontsize=11, fontweight="bold")
    save(fig, "fig_seen_unseen.png")


# ===========================================================================
# 8. Clip-classification view
# ===========================================================================
def fig_clip_classification():
    tv = load(OUT / "metrics/train_val.json")
    if not tv or "clip_cls" not in tv:
        return
    c = tv["clip_cls"]
    fig, ax = plt.subplots(figsize=(7, 4.2))
    names = ["precision", "recall", "F1", "accuracy"]
    vals = [c["precision"], c["recall"], c["f1"], c["accuracy"]]
    colors = [BLUE, GREEN, ORANGE, GREY]
    bars = ax.bar(names, vals, color=colors, alpha=0.9)
    annotate_bars(ax, bars, "{:.3f}")
    ax.axhline(c["positive_rate"], ls="--", color=RED,
               label=f"majority class rate = {c['positive_rate']:.1%}")
    ax.axhline(0.906, ls=":", color=RED, alpha=0.7,
               label="trivial 'always clipped' F1 ≈ 0.906")
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("score")
    ax.set_title("Clipped-vs-not classification view of the regression head")
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    save(fig, "fig_clip_classification.png")


# ===========================================================================
# 9. Router
# ===========================================================================
def fig_router():
    r = load(OUT / "router_metrics.json")
    if not r:
        return
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    cc = r["class_counts"]
    bars = axes[0].bar(list(cc.keys()), list(cc.values()),
                       color=[GREY, BLUE, ORANGE, GREEN], alpha=0.9)
    annotate_bars(axes[0], bars, "{:d}")
    axes[0].set_title("(a) Oracle pipeline labels")
    axes[0].set_ylabel("clips")
    axes[0].margins(y=0.15)

    val = r["heldout_agreement"]
    bars = axes[1].bar(["router", "perfect"], [val, 1.0],
                       color=[RED, GREY], alpha=0.9)
    annotate_bars(axes[1], bars, "{:.1%}")
    axes[1].set_ylim(0, 1.1)
    axes[1].set_ylabel("agreement with oracle")
    axes[1].set_title("(b) Router agreement (weak)")
    save(fig, "fig_router.png")


# ===========================================================================
# 10. Denoiser / declipper training
# ===========================================================================
def fig_training_histories():
    fig, ax = plt.subplots(figsize=(8, 4.4))
    specs = [
        ("denoiser_history.json", "denoiser (conv-GRU/U-Net mask)", GREEN),
        ("declipper_history.json", "declipper (magnitude mask)", ORANGE),
        ("declipper_td_history.json", "declipper (time-domain)", BLUE),
    ]
    plotted = False
    for fname, label, colour in specs:
        h = load(OUT / "metrics" / fname)
        if not h:
            continue
        ep = [row["epoch"] for row in h]
        gain = [row["val_si_sdr_gain"] for row in h]
        ax.plot(ep, gain, "-o", ms=3, color=colour, label=label)
        plotted = True
    if not plotted:
        return
    ax.axhline(0.0, ls="--", color=GREY, label="no gain over input")
    ax.set_xlabel("epoch")
    ax.set_ylabel("validation SI-SDR gain (dB)")
    ax.set_title("Repair models: validation gain over the unprocessed input")
    ax.legend(frameon=False, fontsize=8)
    save(fig, "fig_training_histories.png")


# ===========================================================================
# 11. Explainability (top bands + band groups)
# ===========================================================================
def fig_explainability():
    ex = load(OUT / "explainability_summary.json")
    if not ex:
        return
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
    bands = ex["top_bands"]
    labels = [b["label"].strip() for b in bands]
    shares = [b["share"] * 100 for b in bands]
    order = np.argsort(shares)
    bars = axes[0].barh([labels[i] for i in order], [shares[i] for i in order],
                        color=BLUE, alpha=0.9)
    axes[0].bar_label(bars, fmt="%.1f%%", fontsize=7, padding=2)
    axes[0].set_xlabel("share of saliency (%)")
    axes[0].set_title("(a) Most influential mel bands (gradient saliency)")

    g = ex["band_groups"]
    vals = [g["low_lt500"], g["mid_500_2000"], g["high_ge2000"]]
    axes[1].pie(vals, labels=["low\n<500 Hz", "mid\n500-2000 Hz", "high\n>=2000 Hz"],
                colors=[BLUE, GREEN, ORANGE], autopct="%1.1f%%",
                startangle=90, wedgeprops={"edgecolor": "white"})
    axes[1].set_title("(b) Saliency by frequency band")
    fig.suptitle("Explainability of the diagnoser (4 held-out clips)",
                 fontsize=12, fontweight="bold")
    save(fig, "fig_explainability.png")


# ===========================================================================
# 12. Separability (current 2D-PCA view) -- motivates the embedding analysis
# ===========================================================================
def fig_separability():
    an = load(OUT / "analysis_summary.json")
    if not an:
        return
    sep = an["separability"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    bars = axes[0].bar(["clip (2D PCA)", "SNR bins (2D PCA)"],
                       [sep["fisher_clip"], sep["fisher_snr_bins"]],
                       color=[RED, GREEN], alpha=0.9)
    annotate_bars(axes[0], bars, "{:.4f}")
    axes[0].set_ylabel("Fisher ratio")
    axes[0].set_title("(a) Class separability in 2D PCA")
    axes[0].margins(y=0.2)

    c = sep["clip"]
    bars = axes[1].bar(["probe accuracy", "majority rate"],
                       [c["accuracy"], c["positive_rate"]],
                       color=[BLUE, GREY], alpha=0.9)
    annotate_bars(axes[1], bars, "{:.3f}")
    axes[1].set_ylim(0, 1.0)
    axes[1].set_title("(b) Nearest-centroid clip probe (in-sample)")
    axes[1].margins(y=0.15)
    fig.suptitle("Raw log-mel in 2D is not enough: analyse the learned embedding",
                 fontsize=11, fontweight="bold")
    save(fig, "fig_separability_2dpca.png")


def main() -> int:
    print("Regenerating report figures from saved results...")
    fig_learning_curve()
    fig_pca_scree()
    fig_correlation()
    fig_eda_histograms()
    fig_eda_structure()
    fig_model_comparison()
    fig_seen_unseen()
    fig_clip_classification()
    fig_router()
    fig_training_histories()
    fig_explainability()
    fig_separability()
    print("Done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
