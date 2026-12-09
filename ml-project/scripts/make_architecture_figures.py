#!/usr/bin/env python3
"""Draw the two architecture diagrams used in the simplified report/deck.

Outputs:
  outputs/figures/fig_project_flow.png    -- all four models, training + inference
  outputs/figures/fig_diagnoser_flow.png  -- the diagnoser in six plain steps

Only matplotlib is needed.  Run:
    python scripts/make_architecture_figures.py
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "outputs" / "figures"
FIG.mkdir(parents=True, exist_ok=True)

NAVY = "#1F3B5C"
BLUE = "#2F6DB3"
LBLUE = "#DCE8F7"
ORANGE = "#E07B39"
GREEN = "#3F9B63"
LGREEN = "#DDEEDF"
GREY = "#6B7480"
LGREY = "#ECEFF3"
RED = "#C0392B"
WHITE = "#FFFFFF"
DARK = "#22262C"

plt.rcParams.update({"font.family": "DejaVu Sans"})


def box(ax, x, y, w, h, text, fc, tc=WHITE, fs=11, bold=True, ec="none"):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.015,rounding_size=0.10",
        linewidth=1.2 if ec != "none" else 0,
        edgecolor=ec, facecolor=fc, zorder=3,
    )
    ax.add_patch(patch)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, color=tc, fontweight="bold" if bold else "normal",
            linespacing=1.3, zorder=4)


def arrow(ax, x1, y1, x2, y2, color=GREY, lw=2.0):
    ax.add_patch(FancyArrowPatch(
        (x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=16,
        linewidth=lw, color=color, shrinkA=1, shrinkB=1, zorder=2,
    ))


def label(ax, x, y, text, fs=10, color=GREY, bold=False, ha="center"):
    ax.text(x, y, text, ha=ha, va="center", fontsize=fs, color=color,
            fontweight="bold" if bold else "normal", zorder=5)


# ---------------------------------------------------------------------------
def project_flow():
    fig, ax = plt.subplots(figsize=(14.5, 8.6))
    ax.set_xlim(0, 14.5)
    ax.set_ylim(0, 8.6)
    ax.axis("off")

    # lanes
    ax.add_patch(Rectangle((0.15, 6.05), 14.2, 1.95, facecolor="#F6F8FC",
                           edgecolor="#D7DEEA", linewidth=1.0, zorder=0))
    ax.add_patch(Rectangle((0.15, 0.55), 14.2, 5.05, facecolor="#FBFCFE",
                           edgecolor="#D7DEEA", linewidth=1.0, zorder=0))
    label(ax, 0.35, 7.78, "TRAINING  (done once, offline)", fs=12, color=NAVY,
          bold=True, ha="left")
    label(ax, 0.35, 5.32, "USING IT  (the demo)", fs=12, color=NAVY,
          bold=True, ha="left")

    # ---- training lane --------------------------------------------------
    box(ax, 0.45, 6.28, 2.35, 1.05,
        "Real speech\n+ real noise", BLUE, fs=10.5)
    box(ax, 3.20, 6.28, 2.55, 1.05,
        "Apply damage:\nnoise + clipping", BLUE, fs=10.5)
    box(ax, 6.15, 6.28, 2.55, 1.05,
        "Known answers:\nSNR + clipped %", GREEN, fs=10.5)
    box(ax, 9.10, 6.28, 2.45, 1.05,
        "Train the\nmodels", NAVY, fs=10.5)
    arrow(ax, 2.80, 6.80, 3.20, 6.80)
    arrow(ax, 5.75, 6.80, 6.15, 6.80)
    arrow(ax, 8.70, 6.80, 9.10, 6.80)
    label(ax, 12.05, 6.80,
          "labels are exact because\nwe create the damage", fs=9.5,
          color=GREY, ha="left")

    # ---- inference lane: preprocessing ---------------------------------
    box(ax, 0.45, 3.95, 1.85, 0.95, "Your\nrecording", BLUE, fs=10.5)
    box(ax, 2.62, 3.95, 1.35, 0.95, "16 kHz\nmono", LBLUE, tc=NAVY, fs=10)
    box(ax, 4.30, 3.95, 2.05, 0.95, "Spectrogram\n64 mel bands", LBLUE,
        tc=NAVY, fs=10)
    arrow(ax, 2.30, 4.42, 2.62, 4.42)
    arrow(ax, 3.97, 4.42, 4.30, 4.42)

    # ---- diagnoser ------------------------------------------------------
    box(ax, 6.75, 3.72, 2.45, 1.40,
        "1. DIAGNOSER\nsmall CNN\n155k parameters", BLUE, fs=11)
    arrow(ax, 6.35, 4.42, 6.75, 4.42)
    label(ax, 7.97, 3.38, "measures the damage", fs=9.5, color=BLUE, bold=True)

    # ---- outputs --------------------------------------------------------
    box(ax, 9.65, 4.38, 1.55, 0.55, "SNR (dB)", LBLUE, tc=NAVY, fs=10.5)
    box(ax, 9.65, 3.62, 1.55, 0.55, "clipped %", LBLUE, tc=NAVY, fs=10.5)
    arrow(ax, 9.20, 4.70, 9.65, 4.65)
    arrow(ax, 9.20, 4.18, 9.65, 3.90)

    # ---- router ---------------------------------------------------------
    box(ax, 9.62, 2.28, 1.70, 0.95,
        "2. ROUTER\ndecision tree", ORANGE, fs=10.5)
    arrow(ax, 10.42, 3.62, 10.42, 3.23)
    label(ax, 10.60, 3.43, "chooses a repair", fs=9, color=ORANGE,
          bold=True, ha="left")

    # ---- repair models --------------------------------------------------
    box(ax, 6.30, 0.95, 2.15, 0.95,
        "3. DENOISER\nU-Net", GREEN, fs=10.5)
    box(ax, 9.05, 0.95, 2.15, 0.95,
        "4. DECLIPPER\n(tried, failed)", RED, fs=10)
    arrow(ax, 9.85, 2.28, 7.60, 1.90)
    arrow(ax, 10.15, 2.28, 9.95, 1.90)
    label(ax, 8.35, 2.15, "picks one / both / none", fs=9, color=GREY)

    # ---- output ---------------------------------------------------------
    box(ax, 11.65, 1.15, 2.45, 0.95,
        "Clean / repaired\nrecording", NAVY, fs=11)
    arrow(ax, 8.45, 1.42, 11.65, 1.42)
    arrow(ax, 11.20, 1.42, 11.65, 1.62)

    # legend
    label(ax, 0.45, 0.30,
          "Blue = diagnoser    Orange = router    Green = denoiser    "
          "Red = declipper (negative result)", fs=9, color=GREY, ha="left")

    fig.tight_layout()
    fig.savefig(FIG / "fig_project_flow.png", dpi=190, bbox_inches="tight",
                facecolor="white")
    plt.close(fig)
    print("wrote", FIG / "fig_project_flow.png")


# ---------------------------------------------------------------------------
def diagnoser_flow():
    fig, ax = plt.subplots(figsize=(14.5, 4.4))
    ax.set_xlim(0, 14.5)
    ax.set_ylim(0, 4.4)
    ax.axis("off")

    steps = [
        ("Recording\n16 kHz", BLUE, "sound"),
        ("Spectrogram\n64 x time", BLUE, "a picture of sound"),
        ("3 conv blocks\n16 / 32 / 64", BLUE, "find patterns"),
        ("128-number\nsummary", GREEN, "a fingerprint"),
        ("Two heads\nSNR + clip %", ORANGE, "two questions"),
    ]
    x = 0.35
    w, h, y = 2.35, 1.15, 1.95
    for text, col, sub in steps:
        box(ax, x, y, w, h, text, col, fs=10.5)
        label(ax, x + w / 2, y - 0.28, sub, fs=9, color=GREY)
        if x < 10.5:
            arrow(ax, x + w, y + h / 2, x + w + 0.32, y + h / 2)
        x += w + 0.32

    # final output split
    box(ax, 12.60, 2.65, 1.55, 0.55, "SNR (dB)", LBLUE, tc=NAVY, fs=10)
    box(ax, 12.60, 1.85, 1.55, 0.55, "clipped %", LBLUE, tc=NAVY, fs=10)
    arrow(ax, 12.30, 2.52, 12.60, 2.88)
    arrow(ax, 12.30, 2.50, 12.60, 2.15)
    label(ax, 13.37, 1.35, "answers", fs=9, color=GREY)

    label(ax, 7.25, 0.55,
          "Same network reads the whole clip and answers two questions at once.",
          fs=11, color=NAVY, bold=True)

    fig.tight_layout()
    fig.savefig(FIG / "fig_diagnoser_flow.png", dpi=190, bbox_inches="tight",
                facecolor="white")
    plt.close(fig)
    print("wrote", FIG / "fig_diagnoser_flow.png")


if __name__ == "__main__":
    project_flow()
    diagnoser_flow()
