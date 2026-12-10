#!/usr/bin/env python3
"""Draw the two architecture diagrams used in the simplified report/deck.

Outputs:
  outputs/figures/fig_project_flow.png    -- all four models, training + inference
  outputs/figures/fig_diagnoser_flow.png  -- the diagnoser in five plain steps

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
ORANGE = "#D9762F"
GREEN = "#3F9B63"
GREY = "#6B7480"
LGREY = "#ECEFF3"
RED = "#B84A3C"
WHITE = "#FFFFFF"

plt.rcParams.update({"font.family": "DejaVu Sans"})


def box(ax, x, y, w, h, text, fc, tc=WHITE, fs=11, bold=True, ec="none"):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.012,rounding_size=0.09",
        linewidth=0 if ec == "none" else 1.0,
        edgecolor=ec, facecolor=fc, zorder=3,
    ))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, color=tc, fontweight="bold" if bold else "normal",
            linespacing=1.35, zorder=4)


def arrow(ax, x1, y1, x2, y2, color=GREY, lw=1.9):
    ax.add_patch(FancyArrowPatch(
        (x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=15,
        linewidth=lw, color=color, shrinkA=0, shrinkB=0, zorder=2,
    ))


def label(ax, x, y, text, fs=9.5, color=GREY, bold=False, ha="center"):
    ax.text(x, y, text, ha=ha, va="center", fontsize=fs, color=color,
            fontweight="bold" if bold else "normal", zorder=6)


# ---------------------------------------------------------------------------
def project_flow():
    fig, ax = plt.subplots(figsize=(14.5, 9.4))
    ax.set_xlim(0, 14.5)
    ax.set_ylim(0, 9.4)
    ax.axis("off")

    # ---- lanes ----------------------------------------------------------
    ax.add_patch(Rectangle((0.2, 7.55), 14.1, 1.65, facecolor="#F6F8FC",
                           edgecolor="#D7DEEA", linewidth=1.0, zorder=0))
    ax.add_patch(Rectangle((0.2, 0.35), 14.1, 6.95, facecolor="#FCFDFE",
                           edgecolor="#D7DEEA", linewidth=1.0, zorder=0))
    label(ax, 0.45, 8.90, "TRAINING  (done once, offline)", fs=12,
          color=NAVY, bold=True, ha="left")
    label(ax, 0.45, 6.95, "USING IT  (the demo)", fs=12,
          color=NAVY, bold=True, ha="left")

    # ---- training lane --------------------------------------------------
    ty, th = 7.72, 1.02
    box(ax, 0.45, ty, 2.35, th, "Real speech\n+ real noise", BLUE, fs=10.5)
    box(ax, 3.15, ty, 2.60, th, "Apply damage:\nnoise + clipping", BLUE, fs=10.5)
    box(ax, 6.10, ty, 2.55, th, "Known answers:\nSNR + clipped %", GREEN, fs=10.5)
    box(ax, 9.00, ty, 2.30, th, "Train the\nfour models", NAVY, fs=10.5)
    for x1, x2 in ((2.80, 3.15), (5.75, 6.10), (8.65, 9.00)):
        arrow(ax, x1, ty + th / 2, x2, ty + th / 2)
    label(ax, 11.55, ty + th / 2,
          "we create the damage,\nso the answers are exact",
          fs=9.5, ha="left")

    # ---- row 1: recording -> picture ------------------------------------
    r1, h1 = 5.45, 0.95
    box(ax, 0.45, r1, 1.85, h1, "Your\nrecording", BLUE, fs=10.5)
    box(ax, 2.60, r1, 1.30, h1, "16 kHz\nmono", LBLUE, tc=NAVY, fs=9.5)
    box(ax, 4.20, r1, 2.05, h1, "Spectrogram\n64 mel bands", LBLUE, tc=NAVY, fs=9.5)
    arrow(ax, 2.30, r1 + h1 / 2, 2.60, r1 + h1 / 2)
    arrow(ax, 3.90, r1 + h1 / 2, 4.20, r1 + h1 / 2)

    # ---- diagnoser ------------------------------------------------------
    dh = 1.30
    box(ax, 6.65, r1 - 0.18, 2.35, dh, "1  DIAGNOSER\nsmall CNN\n155k weights", BLUE, fs=10.5)
    arrow(ax, 6.25, r1 + h1 / 2, 6.65, r1 + h1 / 2)
    label(ax, 7.82, r1 - 0.45, "measures the damage", fs=9.5, color=BLUE, bold=True)

    # ---- two outputs ----------------------------------------------------
    box(ax, 9.40, r1 + 0.30, 1.55, 0.50, "SNR (dB)", LBLUE, tc=NAVY, fs=10)
    box(ax, 9.40, r1 - 0.30, 1.55, 0.50, "clipped %", LBLUE, tc=NAVY, fs=10)
    arrow(ax, 9.00, r1 + 0.42, 9.40, r1 + 0.55)
    arrow(ax, 9.00, r1 + 0.10, 9.40, r1 - 0.05)

    # ---- router ---------------------------------------------------------
    box(ax, 11.55, r1 - 0.05, 1.95, 1.00, "2  ROUTER\ndecision tree", ORANGE, fs=10)
    arrow(ax, 10.95, r1 + 0.55, 11.55, r1 + 0.55)
    arrow(ax, 10.95, r1 - 0.05, 11.55, r1 + 0.05)
    label(ax, 12.52, r1 + 1.18, "chooses the repair", fs=9.5, color=ORANGE, bold=True)

    # ---- repair row -----------------------------------------------------
    r2, h2 = 2.95, 1.00
    box(ax, 8.70, r2, 2.20, h2, "3  DENOISER\nU-Net  (works)", GREEN, fs=10)
    box(ax, 11.60, r2, 2.20, h2, "4  DECLIPPER\ntried, did not work", RED, fs=10)
    arrow(ax, 12.20, r1 - 0.05, 9.90, r2 + h2)
    arrow(ax, 12.85, r1 - 0.05, 12.70, r2 + h2)
    label(ax, 9.05, 4.62, "if too noisy", fs=9.5, color=GREEN, bold=True)
    label(ax, 13.55, 4.62, "if too clipped", fs=9.5, color=RED, bold=True)

    # ---- final output ---------------------------------------------------
    r3, h3 = 1.05, 0.95
    box(ax, 8.70, r3, 5.10, h3, "Clean / repaired recording", NAVY, fs=11.5)
    arrow(ax, 9.80, r2, 10.10, r3 + h3)
    arrow(ax, 12.70, r2, 12.40, r3 + h3)

    # ---- legend ---------------------------------------------------------
    label(ax, 0.45, 0.62,
          "Blue = diagnoser      Orange = router      Green = denoiser      "
          "Red = declipper", fs=9.5, ha="left")
    label(ax, 0.45, 4.62,
          "Only the diagnoser is\nstudied in depth here.", fs=9.5,
          color=GREY, ha="left")

    fig.tight_layout()
    fig.savefig(FIG / "fig_project_flow.png", dpi=190, bbox_inches="tight",
                facecolor="white")
    plt.close(fig)
    print("wrote", FIG / "fig_project_flow.png")


# ---------------------------------------------------------------------------
def diagnoser_flow():
    fig, ax = plt.subplots(figsize=(14.5, 3.6))
    ax.set_xlim(0, 14.5)
    ax.set_ylim(0, 3.6)
    ax.axis("off")

    steps = [
        ("Recording\n16 kHz", "the sound", BLUE),
        ("Spectrogram\n64 x time", "a picture of sound", BLUE),
        ("3 conv blocks\n16 / 32 / 64", "find patterns", BLUE),
        ("128-number\nsummary", "a fingerprint", GREEN),
        ("Two answers\nSNR + clip %", "one network", ORANGE),
    ]
    w, h, y, gap = 2.45, 1.15, 1.55, 0.42
    x = 0.30
    for i, (text, sub, col) in enumerate(steps):
        box(ax, x, y, w, h, text, col, fs=10.5)
        label(ax, x + w / 2, y - 0.32, sub, fs=9.5)
        if i < len(steps) - 1:
            arrow(ax, x + w, y + h / 2, x + w + gap, y + h / 2)
        x += w + gap

    label(ax, 7.25, 0.62,
          "One small network reads the whole clip and answers both questions at once.",
          fs=11, color=NAVY, bold=True)

    fig.tight_layout()
    fig.savefig(FIG / "fig_diagnoser_flow.png", dpi=190, bbox_inches="tight",
                facecolor="white")
    plt.close(fig)
    print("wrote", FIG / "fig_diagnoser_flow.png")


if __name__ == "__main__":
    project_flow()
    diagnoser_flow()
