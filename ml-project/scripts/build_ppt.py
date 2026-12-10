#!/usr/bin/env python3
"""Build the final presentation deck.

Style follows the department's final-presentation template:
warm off-white page, maroon (#8C1D40) titles, a "Component N" pill in the
top-right corner, a footer with course code and page number, dense tables and
plain-English callouts.

    python scripts/build_ppt.py
    python scripts/build_ppt.py --out docs/ML_Term_Presentation.pptx

Every number comes from outputs/RESULTS.md or outputs/metrics/; nothing is
invented here.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "outputs" / "figures"
META = ROOT / "docs" / "report_meta.json"

# ---------------------------------------------------------------- palette
BG = RGBColor(0xFD, 0xFC, 0xFA)
MAROON = RGBColor(0x8C, 0x1D, 0x40)
MAROON_L = RGBColor(0xFB, 0xE9, 0xEE)
CREAM = RGBColor(0xFF, 0xF4, 0xD6)
GREEN = RGBColor(0x2E, 0x7D, 0x5B)
GREEN_L = RGBColor(0xE7, 0xF2, 0xEC)
BLUE = RGBColor(0x2F, 0x5D, 0x8C)
BLUE_L = RGBColor(0xE8, 0xEE, 0xF6)
GREY = RGBColor(0x5B, 0x62, 0x70)
DARK = RGBColor(0x2B, 0x2F, 0x36)
LINE = RGBColor(0xE6, 0xE5, 0xE3)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

FONT = "Segoe UI"          # installed on Windows; closest common match to Inter
SLIDE_W, SLIDE_H = 13.333, 7.5
X0, X1 = 0.89, 12.44       # content left edge / right edge


# ---------------------------------------------------------------- helpers
def rich(text: str) -> list[tuple[str, bool]]:
    """Split '**bold** normal' into (text, bold) runs."""
    out, bold = [], False
    for part in text.split("**"):
        if part:
            out.append((part, bold))
        bold = not bold
    return out or [(text, False)]


def textbox(slide, x, y, w, h, *, anchor=MSO_ANCHOR.TOP, wrap=True):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = wrap
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = 0
    tf.margin_top = tf.margin_bottom = 0
    return tf


def para(tf, text, *, size=12, color=DARK, bold=False, first=False,
         space_before=0, space_after=4, align=PP_ALIGN.LEFT, line=1.15,
         italic=False):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.alignment = align
    p.space_before = Pt(space_before)
    p.space_after = Pt(space_after)
    p.line_spacing = line
    for chunk, is_bold in rich(text):
        r = p.add_run()
        r.text = chunk
        r.font.size = Pt(size)
        r.font.name = FONT
        r.font.bold = bold or is_bold
        r.font.italic = italic
        r.font.color.rgb = color
    return p


def bullets(slide, items, *, x=X0, y=1.35, w=5.7, h=5.2, size=12,
            gap=5, color=DARK, bullet="•"):
    tf = textbox(slide, x, y, w, h)
    first = True
    for item in items:
        level, text = item if isinstance(item, tuple) else (0, item)
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.space_before = Pt(0)
        p.space_after = Pt(gap if level == 0 else max(1, gap - 3))
        p.line_spacing = 1.12
        if level == 0:
            p.level = 0
            mark = bullet + "   "
        else:
            mark = "–   "
        r = p.add_run()
        r.text = mark
        r.font.size = Pt(size if level == 0 else size - 2)
        r.font.name = FONT
        r.font.color.rgb = MAROON if level == 0 else GREY
        for chunk, is_bold in rich(text):
            rr = p.add_run()
            rr.text = chunk
            rr.font.size = Pt(size if level == 0 else size - 2)
            rr.font.name = FONT
            rr.font.bold = is_bold
            rr.font.color.rgb = color if level == 0 else GREY
    return tf


def fill_shape(shape, color):
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    shape.shadow.inherit = False


def panel(slide, x, y, w, h, fill=MAROON_L, accent=None, radius=0.04):
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x),
                                 Inches(y), Inches(w), Inches(h))
    box.adjustments[0] = radius
    fill_shape(box, fill)
    if accent:
        bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x),
                                     Inches(y), Inches(0.055), Inches(h))
        fill_shape(bar, accent)
    return box


def card(slide, x, y, w, h, title, lines, *, fill=MAROON_L, accent=MAROON,
         size=11, title_size=12.5):
    panel(slide, x, y, w, h, fill=fill, accent=accent)
    tf = textbox(slide, x + 0.22, y + 0.16, w - 0.42, h - 0.28)
    para(tf, title, size=title_size, color=accent, bold=True, first=True,
         space_after=5)
    for ln in lines:
        para(tf, ln, size=size, color=DARK, space_after=3, line=1.1)


def table(slide, rows, *, x=X0, y=1.35, w=11.5, col_w=None, size=11,
          header=True, row_h=0.32, head_h=0.36):
    n_rows, n_cols = len(rows), len(rows[0])
    height = head_h + row_h * (n_rows - 1)
    frame = slide.shapes.add_table(n_rows, n_cols, Inches(x), Inches(y),
                                   Inches(w), Inches(height))
    tbl = frame.table
    tbl.first_row = False
    tbl.horz_banding = False
    tbl.vert_banding = False

    if col_w:
        total = sum(col_w)
        for i, cw in enumerate(col_w):
            tbl.columns[i].width = Inches(w * cw / total)
    tbl.rows[0].height = Inches(head_h)
    for r in range(1, n_rows):
        tbl.rows[r].height = Inches(row_h)

    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            cell = tbl.cell(r, c)
            cell.margin_left = Inches(0.08)
            cell.margin_right = Inches(0.06)
            cell.margin_top = Inches(0.03)
            cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            if r == 0 and header:
                cell.fill.fore_color.rgb = MAROON
            else:
                cell.fill.fore_color.rgb = WHITE if r % 2 else RGBColor(0xF7, 0xF5, 0xF2)
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.line_spacing = 1.0
            p.space_before = Pt(0)
            p.space_after = Pt(0)
            col = WHITE if (r == 0 and header) else DARK
            for chunk, is_bold in rich(str(val)):
                run = p.add_run()
                run.text = chunk
                run.font.size = Pt(size)
                run.font.name = FONT
                run.font.bold = is_bold or (r == 0 and header)
                run.font.color.rgb = col
    return tbl


def picture(slide, name, x, y, w, h):
    path = FIG / name
    if not path.is_file():
        tf = textbox(slide, x, y, w, 0.5)
        para(tf, f"[missing figure: {name}]", size=10, color=MAROON, first=True)
        return None
    pic = slide.shapes.add_picture(str(path), Inches(x), Inches(y))
    scale = min(Inches(w) / pic.width, Inches(h) / pic.height)
    pic.width = int(pic.width * scale)
    pic.height = int(pic.height * scale)
    pic.left = Inches(x) + int((Inches(w) - pic.width) / 2)
    pic.top = Inches(y) + int((Inches(h) - pic.height) / 2)
    return pic


def caption(slide, text, *, x=X0, y=6.62, w=11.5, size=9.5):
    tf = textbox(slide, x, y, w, 0.4)
    para(tf, text, size=size, color=GREY, italic=True, first=True,
         align=PP_ALIGN.CENTER)


def new_slide(prs, title, component=None, subtitle=None):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = BG

    if component:
        pill_w = 1.30 if len(component) <= 12 else 2.10
        pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,
                                      Inches(X1 - pill_w), Inches(0.34),
                                      Inches(pill_w), Inches(0.30))
        pill.adjustments[0] = 0.25
        fill_shape(pill, MAROON_L)
        tf = pill.text_frame
        tf.word_wrap = False
        tf.margin_left = tf.margin_right = 0
        tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = component
        r.font.size = Pt(11)
        r.font.bold = True
        r.font.name = FONT
        r.font.color.rgb = MAROON

    tf = textbox(slide, X0, 0.68, 10.1, 0.62)
    para(tf, title, size=23, color=MAROON, bold=True, first=True, line=1.0)
    if subtitle:
        tf2 = textbox(slide, X0, 1.22, 11.4, 0.3)
        para(tf2, subtitle, size=11, color=GREY, first=True)

    add_footer(slide, len(prs.slides))
    return slide


def add_footer(slide, num):
    tf = textbox(slide, X0, 7.06, 6.0, 0.25)
    para(tf, "23CSE301 · Audelle", size=9, color=GREY, first=True)
    tf2 = textbox(slide, X1 - 0.9, 7.06, 0.9, 0.25)
    para(tf2, f"{num}", size=9, color=GREY, first=True, align=PP_ALIGN.RIGHT)


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


# ---------------------------------------------------------------- slides
def title_slide(prs, meta):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = BG

    rule = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(X0), Inches(0.55),
                                  Inches(1.6), Inches(0.055))
    fill_shape(rule, MAROON)

    tf = textbox(slide, X0, 1.05, 11.5, 1.9)
    para(tf, "Audelle — Fix my recording", size=34, color=MAROON, bold=True,
         first=True, line=1.0, space_after=6)
    para(tf, "Four small neural networks that measure how noisy and how "
             "clipped a speech recording is, then clean it", size=17,
         color=DARK, line=1.15)

    tf = textbox(slide, X0, 2.72, 8.0, 0.3)
    para(tf, "23CSE301 · Term project · Final presentation", size=12,
         color=GREY, first=True)

    members = meta.get("members", [])
    rows = [["Name", "Roll number", "Email"]]
    for m in members[:3]:
        rows.append([m.get("name", ""), m.get("roll", ""),
                     m.get("email", "") or "—"])
    table(slide, rows, x=X0, y=3.42, w=8.25, col_w=[2.45, 2.30, 3.50],
          size=9.5, row_h=0.30, head_h=0.32)

    info = [
        "Subject code: 23CSE301",
        "Team ID: ____",
        "Faculty: ____",
        "Dept. of CSE,",
        "Amrita School of Computing,",
        "Bengaluru",
    ]
    tf = textbox(slide, 9.55, 3.38, 3.0, 1.5)
    for i, line in enumerate(info):
        para(tf, line, size=10, color=DARK, first=(i == 0), space_after=2)

    stats = [
        ("11,572", "clips · 28 speakers"),
        ("154,978", "weights · 615 KB"),
        ("2.09 dB", "SNR error vs 4.91 (DSP)"),
    ]
    x = X0
    for big, small in stats:
        panel(slide, x, 5.10, 3.64, 0.92, fill=CREAM)
        tf = textbox(slide, x + 0.22, 5.20, 3.2, 0.75)
        para(tf, big, size=17, color=MAROON, bold=True, first=True,
             space_after=0, line=1.0)
        para(tf, small, size=10, color=GREY, space_after=0)
        x += 3.64 + 0.29

    panel(slide, X0, 6.28, 11.5, 0.62, fill=MAROON_L)
    tf = textbox(slide, X0 + 0.22, 6.38, 11.1, 0.44)
    para(tf, "Live demo: give the app a recording → read the two numbers → "
             "play the cleaned audio.", size=11.5, color=DARK, first=True,
         bold=True)

    notes(slide, "One sentence: we trained four small networks. One measures "
                 "the damage, one removes noise, one rebuilds clipped peaks, "
                 "one chooses the repair. The measuring model is the focus.")
    add_footer(slide, 1)
    return slide


def slide_problem(prs):
    s = new_slide(prs, "Problem, background and motivation", "Component 1")

    card(s, X0, 1.42, 5.55, 2.45, "What goes wrong with a phone recording", [
        "A recording is 16,000 numbers every second.",
        "**Noise** is unwanted sound added on top of the voice.",
        "**Clipping** is when the loud peaks are flattened, because the file "
        "ran out of room to store them.",
        "In our data 80% of clips are clipped, and the average SNR is 15 dB.",
    ])

    card(s, X0 + 5.95, 1.42, 5.55, 2.45, "What the product does today", [
        "The product's clean page repairs audio with fixed DSP — hand-written "
        "maths, no learning.",
        "DSP removes noise, but it **cannot say how much damage** is there.",
        "So it cannot choose the right repair, or warn you that a clip is "
        "beyond saving.",
    ], fill=BLUE_L, accent=BLUE)

    panel(s, X0, 4.05, 11.5, 1.20, fill=CREAM)
    tf = textbox(s, X0 + 0.24, 4.18, 11.0, 1.0)
    para(tf, "**Problem statement:** from one recording, say how noisy it is "
             "and how clipped it is, then produce a cleaned version — and show "
             "which model did what.", size=12.5, first=True, space_after=6)
    para(tf, "**Objectives:** (1) a small model that predicts both numbers · "
             "(2) a model that removes noise · (3) a model that repairs "
             "clipping · (4) a router that picks the repair · (5) an "
             "explanation of which parts of the sound drove the answer.",
         size=12, space_after=0)

    card(s, X0, 5.45, 11.5, 1.05, "Why a learned model instead of DSP", [
        "DSP applies the same rule to every file. A model can learn from "
        "11,572 examples what a noisy clip actually looks like, and it reports "
        "a **number**, not just a yes/no flag.",
    ], fill=GREEN_L, accent=GREEN)
    notes(s, "Start with the user: a student records a lecture on a phone. "
             "There is fan noise and the peaks are clipped. The product cleans "
             "it but never says how bad it was. That gap is the project.")
    return s


def slide_literature(prs):
    s = new_slide(prs, "Literature review and research gaps", "Component 2")
    rows = [
        ["Area", "What earlier work does", "What we borrow", "Where we differ"],
        ["Classical denoising\n(spectral subtraction, Wiener, MMSE)",
         "Estimate the noise from pauses, then subtract or weight it",
         "Our DSP baseline", "Hand-written; no calibrated number"],
        ["Learned denoising\n(U-Net masks)",
         "Predict a keep-mask for every time–frequency cell",
         "Our denoiser", "Trained from scratch, small, CPU"],
        ["VoiceBank-DEMAND\nbenchmark",
         "28 training speakers, 2 unseen test speakers, 4 noise levels",
         "Speaker-disjoint split", "Continuous 0–30 dB SNR, plus clipping"],
        ["Declipping\n(cubic spline, A-SPADE)",
         "Rebuild the flattened peaks from the samples around them",
         "Cubic-spline baseline", "We also try a time-domain U-Net"],
        ["Explainability\n(LIME, SHAP)",
         "Attribute one prediction to the inputs that caused it",
         "Saliency, LIME, SHAP", "Applied to a number, not a class"],
    ]
    table(s, rows, y=1.40, w=11.55, col_w=[2.5, 3.6, 2.3, 2.9], size=10,
          row_h=0.78, head_h=0.34)

    panel(s, X0, 6.05, 11.5, 0.62, fill=CREAM)
    tf = textbox(s, X0 + 0.24, 6.16, 11.0, 0.44)
    para(tf, "**Gap:** no published system turns a phone recording into a "
             "calibrated \"SNR + clipped %\" readout, and none uses that "
             "readout to choose the repair.", size=11.5, first=True)
    notes(s, "Six families of work. The gap is the readout: everyone repairs, "
             "nobody measures, so nobody can route.")
    return s


def slide_dataset(prs):
    s = new_slide(prs, "Dataset: real speech and real noise, damaged on purpose",
                  "Component 3")
    rows = [
        ["Item", "Value"],
        ["Clips", "11,572"],
        ["Speakers", "28"],
        ["Noise recordings", "16"],
        ["Train / validation", "9,988 / 1,584"],
        ["Test (unseen speakers)", "824  (p232, p257)"],
        ["Clipped clips", "80.2%"],
        ["SNR range (mean)", "0–30 dB (15.0)"],
        ["Duration", "1.1 – 15.1 s"],
    ]
    table(s, rows, x=X0, y=1.36, w=4.35, col_w=[2.3, 2.05], size=10,
          row_h=0.27, head_h=0.30)

    card(s, X0 + 4.75, 1.36, 6.75, 2.60, "How one clip is made (this is why "
         "the labels are exact)", [
        "1.  Take a clean VoiceBank sentence.",
        "2.  Add one DEMAND noise recording at a random SNR between 0 and 30 dB.",
        "3.  Normalise, then hard-clip at a random threshold.",
        "Because **we** apply the damage, we know the true SNR and the true "
        "clipped fraction to the last decimal — no hand labelling, no guesswork.",
        "Split by **speaker**, never by utterance: the two test speakers appear "
        "nowhere in training.",
    ])

    picture(s, "fig_eda_histograms.png", X0, 4.02, 11.5, 2.72)
    caption(s, "Fig. 1. Distributions of SNR, clipped fraction and duration — "
               "clipping is common and heavy-tailed; durations vary 14-fold.",
            y=6.78, size=9)
    notes(s, "Two points: labels are free because we create the damage, and the "
             "split is by speaker so we test generalisation, not memorisation.")
    return s


def slide_preprocessing(prs):
    s = new_slide(prs, "Preprocessing: turning sound into a picture",
                  "Component 3")
    steps = [
        ("1 · Load", "any WAV,\nFLAC or OGG"),
        ("2 · 16 kHz mono", "standard speech\nrate, one channel"),
        ("3 · Frame", "512 samples (32 ms)\nhop 160 (10 ms)"),
        ("4 · Mel filterbank", "64 bands, spaced\nlike human hearing"),
        ("5 · Log + scale", "compress the range,\nfix the loudness"),
    ]
    w, gap, y, h = 2.13, 0.13, 1.36, 1.18
    x = X0
    for i, (title, sub) in enumerate(steps):
        fill = MAROON_L if i % 2 == 0 else BLUE_L
        accent = MAROON if i % 2 == 0 else BLUE
        panel(s, x, y, w, h, fill=fill, accent=accent)
        tf = textbox(s, x + 0.15, y + 0.14, w - 0.26, h - 0.22)
        para(tf, title, size=10.5, color=accent, bold=True, first=True,
             space_after=3)
        para(tf, sub, size=9, color=DARK, line=1.05)
        if i < len(steps) - 1:
            ar = textbox(s, x + w - 0.04, y + 0.40, 0.22, 0.3)
            para(ar, "›", size=15, color=GREY, first=True, align=PP_ALIGN.CENTER)
        x += w + gap

    tf = textbox(s, X0, 2.70, 11.5, 0.3)
    para(tf, "The result is one 64 × time \"picture of sound\" per clip.",
         size=11, color=GREY, italic=True, first=True)

    card(s, X0, 3.12, 5.55, 2.55, "What the data showed (EDA)", [
        "**Any length must work:** 1.1 s to 15.1 s, so the network ends with a "
        "pool that always outputs the same size.",
        "**Clipping is heavy-tailed:** mean 3.1% of samples, worst clip 46.9%. "
        "That is why the loss is L1, not squared error.",
        "**No shortcuts:** DC offset is negligible (max 0.013) and no speaker "
        "appears in two splits — checked, not assumed.",
        "**One picture per clip:** the log-mel is cached, so an epoch reads "
        "numbers from memory instead of decoding audio.",
    ])
    card(s, X0 + 5.95, 3.12, 5.55, 2.55,
         "Three decisions that follow from the EDA", [
        "**Per-clip standardisation**, not a global mean: loudness is a nuisance "
        "variable, and a global mean would leak test statistics.",
        "**64 mel bands**, not 128: 128 doubles the parameters for almost no "
        "gain on 11.5k clips.",
        "**Hop 160 (10 ms)**: fine enough to see the 50 Hz pitch pulses of a "
        "low voice.",
        "**Same recipe at demo time:** upload or microphone audio goes through "
        "these five steps before the model sees it.",
    ], fill=GREEN_L, accent=GREEN)

    panel(s, X0, 5.86, 11.5, 0.55, fill=CREAM)
    tf = textbox(s, X0 + 0.22, 5.95, 11.1, 0.4)
    para(tf, "The model never sees the raw waveform — only this picture. That "
             "is what makes a small CNN enough.", size=11, first=True)
    notes(s, "The preprocessing is the standard spectrogram recipe, but every "
             "choice is justified by something we saw in the data.")
    return s


def slide_system(prs):
    s = new_slide(prs, "The whole system in one picture: four models, one flow",
                  "Component 4")
    picture(s, "fig_project_flow.png", X0, 1.26, 11.5, 5.00)
    panel(s, X0, 6.34, 11.5, 0.62, fill=CREAM)
    tf = textbox(s, X0 + 0.24, 6.44, 11.0, 0.44)
    para(tf, "Top: how the data is built and how the models are trained. "
             "Bottom: what happens when a user gives us a recording. "
             "One model measures, one decides, two repair.",
         size=11, first=True)
    notes(s, "This is the architecture slide. Top row is offline training, "
             "bottom row is the demo. The diagnoser is stage 1 because its two "
             "numbers are the router's inputs.")
    return s


def slide_diagnoser(prs):
    s = new_slide(prs, "Model 1 — the diagnoser, step by step", "Component 4")
    picture(s, "fig_diagnoser_flow.png", X0, 1.28, 11.5, 2.48)

    rows = [
        ["Step", "Plain-English job", "Detail"],
        ["Spectrogram", "a picture of the sound", "64 mel bands × T frames"],
        ["3 conv blocks", "slide a small magnifier, learn local patterns",
         "16 → 32 → 64 channels, 3×3, batch-norm + ReLU + max-pool"],
        ["Fixed-size pool", "accept any clip length", "adaptive average pool to 4×4"],
        ["128-number summary", "one fingerprint per clip", "fully connected layer"],
        ["Two heads", "answer two questions at once",
         "SNR: linear × 30 → 0–30 dB · clipped: sigmoid → 0–1"],
    ]
    table(s, rows, y=3.80, w=11.5, col_w=[2.3, 4.4, 4.8], size=9.5,
          row_h=0.33, head_h=0.30)

    panel(s, X0, 5.92, 11.5, 0.64, fill=GREEN_L, accent=GREEN)
    tf = textbox(s, X0 + 0.24, 6.02, 11.0, 0.48)
    para(tf, "**154,978 weights · 615 KB · trains on a CPU.** Two outputs share "
             "one trunk, so the same fingerprint serves both answers. Loss = "
             "L1(SNR) + L1(clipped fraction).", size=11, first=True)
    notes(s, "Walk left to right. The only unusual part is the two heads: one "
             "network, two numbers. That is multi-task learning, and it is why "
             "the model is small.")
    return s


def slide_other_models(prs):
    s = new_slide(prs, "Models 2–4: what each one does, in plain words",
                  "Component 4")
    rows = [
        ["Model", "Plain-English job", "How it works", "Result", "Verdict"],
        ["2 · Denoiser", "remove steady background noise",
         "U-Net predicts a keep-mask for every time–frequency cell",
         "**+7.7 dB** SI-SDR on unseen speakers", "works"],
        ["3a · Declipper (first try)", "rebuild the flattened peaks",
         "magnitude mask — but a mask cannot restore phase",
         "**−0.10 dB**", "failed"],
        ["3b · Declipper (retry)", "rebuild the flattened peaks",
         "1-D U-Net edits the waveform directly, trained with a direct SI-SDR loss",
         "**+1.83 dB**", "real gain"],
        ["4 · Router", "choose which repair to apply",
         "depth-3 decision tree on (SNR, clipped %)",
         "**38.8%** agreement with the perfect router", "weak"],
    ]
    table(s, rows, y=1.40, w=11.5, col_w=[2.2, 2.5, 3.9, 1.9, 1.0], size=9.5,
          row_h=0.84, head_h=0.34)

    card(s, X0, 5.42, 5.55, 1.18, "Why the first declipper failed", [
        "Clipping damages **phase** as well as loudness. A magnitude mask can "
        "only turn cells up or down, so it cannot put the timing back.",
    ], fill=MAROON_L)
    card(s, X0 + 5.95, 5.42, 5.55, 1.18, "Why the router is weak", [
        "On many clips the declipper adds little, so \"denoise\" and \"both\" give "
        "almost the same audio and the tree cannot tell them apart.",
    ], fill=BLUE_L, accent=BLUE)
    notes(s, "Report the failures honestly: the mask declipper failed, the "
             "waveform retry works once the loss is right, and the router is "
             "still weak for a reason we can name.")
    return s


def slide_training(prs):
    s = new_slide(prs, "How we trained it, without the maths", "Component 4")
    steps = [
        ("1", "Take a batch", "64 clips at a time"),
        ("2", "Guess", "the network outputs two numbers"),
        ("3", "Score the guess", "L1 loss: how far off, in plain size"),
        ("4", "Blame the weights", "backpropagation finds who caused the error"),
        ("5", "Nudge", "Adam moves 155k weights a little"),
    ]
    x, w, y, h = X0, 2.13, 1.42, 1.15
    for i, (num, head, sub) in enumerate(steps):
        panel(s, x, y, w, h, fill=MAROON_L, accent=MAROON)
        tf = textbox(s, x + 0.16, y + 0.12, w - 0.3, h - 0.2)
        para(tf, f"{num}  {head}", size=11, color=MAROON, bold=True, first=True,
             space_after=3)
        para(tf, sub, size=9.5, color=DARK, line=1.05)
        x += w + 0.13

    white = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(X0 - 0.10),
                               Inches(2.80), Inches(7.30), Inches(3.16))
    white.adjustments[0] = 0.02
    white.fill.solid()
    white.fill.fore_color.rgb = WHITE
    white.line.color.rgb = LINE
    white.line.width = Pt(0.75)
    white.shadow.inherit = False

    picture(s, "fig_learning_curve.png", X0, 2.85, 7.1, 3.1)

    card(s, X0 + 7.35, 2.85, 4.15, 3.10, "The run, in one box", [
        "25 epochs · batch 64 · Adam · learning rate 3×10⁻³ · CPU",
        "Best validation loss at **epoch 17** (0.0892).",
        "Finished at train 0.0923 / validation 0.0919 — a **0.0004 gap**.",
        "**No retraining needed:** the saved checkpoint and the metrics are "
        "the evidence.",
    ], fill=GREEN_L, accent=GREEN)
    caption(s, "Fig. 2. Training and validation loss. The curves follow each "
               "other; the dip at epoch 17 is the checkpoint we keep.", y=6.05)
    notes(s, "Five steps, no calculus. The important claim is the gap between "
             "train and validation: almost zero, so the model is not "
             "memorising.")
    return s


def slide_metrics(prs):
    s = new_slide(prs, "Measuring: the metrics in plain words", "Component 4")
    rows = [
        ["Metric", "The plain question it answers", "Our score", "Baseline"],
        ["SNR MAE (dB)", "on average, how many decibels are we off?",
         "**2.09 dB**", "4.91 dB (DSP)"],
        ["SNR correlation", "when the true SNR rises, does our guess rise too?",
         "**0.945**", "0.865 (DSP)"],
        ["Clipped-fraction MAE", "how far off is the percentage of clipped samples?",
         "**0.012**", "no estimate"],
        ["Clip F1", "for the yes/no question, are we catching it without false alarms?",
         "**0.896**", "0.000 (DSP)"],
        ["SI-SDR", "does the cleaned audio get closer to the clean original?",
         "**+7.7 dB**", "0 dB (no repair)"],
    ]
    table(s, rows, y=1.42, w=11.5, col_w=[2.5, 5.5, 1.8, 1.9], size=11,
          row_h=0.60, head_h=0.36)

    card(s, X0, 5.18, 5.55, 1.38, "Read them like this", [
        "**MAE** = average size of the mistake, ignoring sign. 2.09 dB means a "
        "guess of 10 dB is typically within about 2 dB.",
        "**Correlation** = do the two move together? 1.0 is perfect, 0 is none.",
    ])
    card(s, X0 + 5.95, 5.18, 5.55, 1.38, "One honest caveat", [
        "80% of clips are clipped, so \"always say clipped\" already scores "
        "F1 ≈ 0.91. We report F1 next to that baseline instead of hiding it.",
    ], fill=BLUE_L, accent=BLUE)
    notes(s, "Every number has a baseline next to it. A metric without its "
             "baseline is not a result.")
    return s


def slide_results(prs):
    s = new_slide(prs, "Main result: the model against the shipped DSP",
                  "Component 4")
    rows = [
        ["On 824 clips from 2 unseen speakers", "Our model", "Shipped DSP", "Better?"],
        ["SNR error (MAE, dB)", "**2.09**", "4.91", "2.3× lower"],
        ["SNR correlation", "**0.945**", "0.865", "yes"],
        ["Clipped-fraction error", "**0.0120**", "no estimate", "new capability"],
        ["Clip detection F1", "**0.896**", "0.000", "different definition"],
    ]
    table(s, rows, y=1.42, w=6.55, col_w=[3.1, 1.4, 1.25, 1.5], size=10.5,
          row_h=0.55, head_h=0.50)

    picture(s, "fig_deck_result.png", X0 + 6.75, 1.38, 4.75, 3.10)
    tf = textbox(s, X0 + 6.75, 4.52, 4.75, 0.3)
    para(tf, "Fig. 2. Test set: 824 clips from two unseen speakers.",
         size=9, color=GREY, italic=True, first=True, align=PP_ALIGN.CENTER)

    card(s, X0, 4.55, 6.55, 1.05, "What this table means", [
        "On speakers the model has never heard, its noise estimate is less than "
        "half as far off as the DSP's, and it agrees with the truth more closely.",
    ], fill=GREEN_L, accent=GREEN)
    card(s, X0, 5.72, 6.55, 1.05, "The F1 row is a definition, not a win", [
        "The shipped detector only looks for flat-tops at full scale. Our "
        "clipping happens at any threshold, so its score of 0 is not a fair "
        "comparison — we say so.",
    ])
    notes(s, "Lead with the 2.09 vs 4.91. Then explain the F1 caveat before "
             "anyone asks: it is a different definition of clipping.")
    return s


def slide_fit(prs):
    s = new_slide(prs, "Is the fit healthy? Under-fit, good fit, or over-fit",
                  "Component 4")
    rows = [
        ["Split", "Clips", "SNR error (dB)", "Clipped-fraction error"],
        ["Training (seen speakers)", "9,988", "1.95", "0.0128"],
        ["Validation (unseen speakers)", "1,584", "2.32", "0.0144"],
        ["Test (unseen speakers)", "824", "**2.09**", "**0.0120**"],
    ]
    table(s, rows, x=X0, y=1.42, w=6.1, col_w=[3.0, 1.0, 1.5, 1.7], size=10.5,
          row_h=0.42, head_h=0.52)

    picture(s, "fig_seen_unseen.png", X0 + 6.4, 1.42, 5.1, 2.35)

    card(s, X0, 3.45, 6.1, 2.05, "The three checks", [
        "**Not under-fit:** a model that always guessed the average would be "
        "**7.56 dB** off. We are 2.32 dB — 69% better.",
        "**Not over-fit:** seen speakers 1.95 dB, unseen 2.32 dB. The gap is "
        "only **+0.38 dB**, so it learned the damage, not the voice.",
        "**Stable on test:** 2.09 dB on speakers never used anywhere — slightly "
        "better than validation, which is normal sampling noise.",
    ], fill=GREEN_L, accent=GREEN)

    panel(s, X0, 5.66, 6.1, 0.55, fill=BLUE_L, accent=BLUE)
    tf = textbox(s, X0 + 0.22, 5.74, 5.7, 0.4)
    para(tf, "One run is one data point — seed variance is future work.",
         size=10.5, first=True)

    panel(s, X0 + 6.4, 3.95, 5.1, 2.30, fill=CREAM)
    tf = textbox(s, X0 + 6.62, 4.08, 4.7, 2.05)
    para(tf, "How to read a learning curve", size=12, color=MAROON, bold=True,
         first=True, space_after=6)
    para(tf, "**Under-fit:** both errors stay high — the model is too simple.",
         size=10.5, space_after=4)
    para(tf, "**Over-fit:** training error falls but unseen error climbs — it "
             "memorised.", size=10.5, space_after=4)
    para(tf, "**Good fit:** both fall together and stay close. That is our "
             "case.", size=10.5, space_after=4)
    para(tf, "**Why it matters:** a model that memorised speakers would look "
             "good here and fail on test. Ours does not.", size=10.5,
         space_after=0)
    caption(s, "Fig. 3. Error on speakers the model saw versus speakers it did "
               "not. A small gap is the sign of a healthy fit.", y=6.72)
    notes(s, "This is the 'is my training good' slide. Three checks: beats the "
             "mean baseline, small seen/unseen gap, stable on test.")
    return s


def slide_dimensionality(prs):
    s = new_slide(prs, "Dimensionality and correlation: what the features hide",
                  "Component 5")
    picture(s, "fig_pca_scree.png", X0, 1.36, 5.35, 2.75)
    picture(s, "fig_correlation_heatmap.png", X0 + 5.9, 1.36, 5.6, 2.75)

    card(s, X0, 4.25, 5.55, 2.10, "PCA: how many numbers do we really need?", [
        "One clip is **8,768 numbers** (64 bands × 137 frames).",
        "The first component explains only **9.5%**; two together 14.2%; you "
        "need **50** components for 67%.",
        "So the raw spectrum is genuinely high-dimensional — a 2-D picture "
        "cannot show it, which is why we let the network learn its own "
        "128-number summary.",
    ], fill=BLUE_L, accent=BLUE)

    card(s, X0 + 5.95, 4.25, 5.55, 2.10, "Correlation: which measurements "
         "duplicate each other", [
        "Peak amplitude and clipped fraction move **against** each other "
        "(r = −0.60): more clipping means the peaks are pinned.",
        "Peak and crest factor move together (r = +0.61) — partly the same "
        "information.",
        "SNR is **not** strongly tied to any loudness feature (|r| ≤ 0.33), so "
        "the model cannot take a loudness shortcut.",
    ])
    caption(s, "Fig. 4. Left: variance explained by each principal component. "
               "Right: correlation between the eight measurements and the two "
               "targets.", y=6.48)
    notes(s, "Two rubric items in one slide: dimensionality (PCA) and "
             "correlation. The interesting finding is the peak/clipping "
             "anti-correlation.")
    return s


def slide_explain(prs):
    s = new_slide(prs, "Explainability: which parts of the sound drive the answer",
                  "Component 6")
    picture(s, "fig_explainability.png", X0, 1.40, 6.1, 2.55)
    tf = textbox(s, X0, 3.98, 6.1, 0.3)
    para(tf, "Fig. 5. Saliency of the SNR output over the input picture, one "
             "test clip.", size=9, color=GREY, italic=True, first=True,
         align=PP_ALIGN.CENTER)

    card(s, X0 + 6.45, 1.40, 5.05, 2.56, "What the saliency map says", [
        "We take the slope of the SNR output with respect to every cell of the "
        "input picture: bright = that cell pushed the answer.",
        "Attention sits on **low-frequency speech energy** — mel bands 1, 4 and "
        "5 (about 28–218 Hz), the voice's fundamental.",
        "It is **spread out**: the top 10% of cells hold only 23.2% of the "
        "total. No single shortcut.",
        "Low / mid / high bands carry 29.7% / 32.1% / 38.3% — the model listens "
        "everywhere, not only to rumble.",
    ], fill=GREEN_L, accent=GREEN)

    card(s, X0, 4.40, 5.55, 1.55, "LIME: explain one clip at a time", [
        "Perturb the picture, watch the answer, fit a simple model nearby.",
        "In our runs it points at the same low-frequency cells as the saliency "
        "map — a useful cross-check, not a replacement.",
    ])
    card(s, X0 + 5.95, 4.40, 5.55, 1.55, "SHAP: share the credit fairly", [
        "Kernel SHAP on an 8×8 pooled grid estimates each cell's contribution "
        "to one prediction.",
        "The script is included; saliency and LIME already answer the "
        "requirement if SHAP is not run.",
    ], fill=BLUE_L, accent=BLUE)

    panel(s, X0, 6.12, 11.5, 0.55, fill=CREAM)
    tf = textbox(s, X0 + 0.22, 6.21, 11.1, 0.4)
    para(tf, "**Takeaway:** the model listens to low-frequency voice energy, "
             "spread over time — not one band, and not the file's loudness.",
         size=10.5, first=True)
    notes(s, "The honest summary: the model looks at low-frequency voice "
             "energy and spreads attention over time. That matches what a "
             "speech engineer would expect.")
    return s


def slide_demo(prs):
    s = new_slide(prs, "Live demo: upload or record, read, clean", "Demo")
    steps = [
        ("1", "Give a recording", "upload a WAV / MP3, or press record and "
         "speak with noise in the room"),
        ("2", "Press “Fix my recording”", "one forward pass: how noisy, how "
         "clipped"),
        ("3", "Play the result", "cleaned audio, plus before/after waveform "
         "and spectrogram"),
    ]
    y = 1.44
    for num, head, sub in steps:
        panel(s, X0, y, 6.3, 1.05, fill=MAROON_L, accent=MAROON)
        tf = textbox(s, X0 + 0.24, y + 0.12, 5.8, 0.86)
        para(tf, f"{num}  {head}", size=12.5, color=MAROON, bold=True,
             first=True, space_after=3)
        para(tf, sub, size=10.5, color=DARK)
        y += 1.16

    panel(s, X0, 4.92, 6.3, 1.52, fill=CREAM)
    tf = textbox(s, X0 + 0.24, 5.03, 5.85, 1.32)
    para(tf, "Run it in one line", size=11.5, color=MAROON, bold=True,
         first=True, space_after=4)
    para(tf, "python app.py", size=13, color=DARK, bold=True, space_after=2)
    para(tf, "on Colab:  python app.py --share", size=10.5, color=GREY,
         space_after=4)
    para(tf, "Loads outputs/models/*.pt — no training, no dataset, about 2 s "
             "per clip on a CPU.", size=10, color=DARK)

    picture(s, "fig_app_screenshot.png", 7.52, 1.44, 4.85, 3.95)
    tf = textbox(s, 7.52, 5.43, 4.85, 0.42)
    para(tf, "Fig. 6. The real page on a damaged example: −3.2 dB in, "
             "5.4 dB after cleaning; clipped 11.3% → 2.2%.",
         size=8.5, color=GREY, italic=True, first=True, align=PP_ALIGN.CENTER)

    panel(s, 7.52, 5.95, 4.85, 0.78, fill=BLUE_L, accent=BLUE)
    tf = textbox(s, 7.74, 6.04, 4.45, 0.62)
    para(tf, "**No labels needed:** the diagnoser is a regressor, so any new "
             "recording gets a number immediately.", size=9.5, first=True)

    notes(s, "Demo script: upload a noisy phone clip, point at the two numbers, "
             "play the cleaned version. If the live link fails, show this "
             "screenshot and the saved JSON.")
    return s


def slide_conclusion(prs):
    s = new_slide(prs, "Conclusion and future work", "Conclusion")
    cards = [
        ("1 · A measuring model", "2.09 dB SNR error against 4.91 dB for DSP; "
         "correlation 0.945. 155k weights, 615 KB, CPU."),
        ("2 · A repair that works", "The denoiser adds +7.7 dB SI-SDR on unseen "
         "speakers. This is what the demo plays."),
        ("3 · Learning from failure", "First declipper −0.10 dB; the same "
         "waveform model with the right loss gains +1.83 dB. Router still "
         "weak (39%)."),
        ("4 · A model you can read", "Saliency, LIME and SHAP point at "
         "low-frequency voice energy — no hidden shortcut."),
    ]
    x = X0
    for head, body in cards:
        panel(s, x, 1.40, 2.72, 1.55, fill=MAROON_L, accent=MAROON)
        tf = textbox(s, x + 0.18, 1.51, 2.4, 1.35)
        para(tf, head, size=11.5, color=MAROON, bold=True, first=True,
             space_after=4)
        para(tf, body, size=9.5, color=DARK, line=1.08)
        x += 2.72 + 0.19

    panel(s, X0, 3.10, 11.5, 0.52, fill=CREAM)
    tf = textbox(s, X0 + 0.22, 3.18, 11.1, 0.38)
    para(tf, "**In one sentence:** measure the damage first, then let the "
             "measurement choose the repair.", size=10.5, first=True)

    rows = [
        ["Next", "Why"],
        ["Phase-aware or complex-spectrum declipper",
         "+1.83 dB is real but still far from perfect; timing is the next step"],
        ["Router trained on the realised gain, not oracle labels",
         "Today it is fitted to a perfect answer it can never see"],
        ["Test on real phone recordings", "Our clipping is synthetic, at a random "
         "threshold"],
        ["Seed variance and a small hyper-parameter sweep",
         "One run is one data point"],
    ]
    table(s, rows, y=3.78, w=11.5, col_w=[5.3, 6.2], size=10, row_h=0.42,
          head_h=0.34)

    panel(s, X0, 6.05, 11.5, 0.58, fill=GREEN_L, accent=GREEN)
    tf = textbox(s, X0 + 0.24, 6.14, 11.0, 0.42)
    para(tf, "**Name the limits too:** one dataset, synthetic clipping, one "
             "training run, and no perceptual listening study.", size=11,
         first=True)
    notes(s, "Four findings and a short future-work table. Say the limits out "
             "loud; it is what separates a report from an advertisement.")
    return s


def slide_refs(prs):
    s = new_slide(prs, "References", "References")
    refs = [
        "S. F. Boll, “Suppression of acoustic noise in speech using spectral "
        "subtraction,” IEEE Trans. Acoust., Speech, Signal Process., vol. 27, "
        "no. 2, 1979.",
        "Y. Ephraim and D. Malah, “Speech enhancement using a minimum mean-square "
        "error short-time spectral amplitude estimator,” IEEE Trans. ASSP, "
        "vol. 32, no. 6, 1984.",
        "C. Valentini-Botinhao et al., “Noisy speech database for training "
        "speech enhancement algorithms,” VoiceBank-DEMAND, 2016.",
        "J. Thiemann, N. Ito, and E. Vincent, “The diverse environments "
        "multi-channel acoustic noise database (DEMAND),” 2013.",
        "O. Ronneberger, P. Fischer, and T. Brox, “U-Net: Convolutional networks "
        "for biomedical image segmentation,” MICCAI, 2015.",
        "S. R. Park and J. Lee, “A fully convolutional neural network for speech "
        "enhancement,” Interspeech, 2017.",
        "M. T. Ribeiro, S. Singh, and C. Guestrin, “Why should I trust you? "
        "Explaining the predictions of any classifier,” KDD, 2016.",
        "S. M. Lundberg and S.-I. Lee, “A unified approach to interpreting model "
        "predictions,” NeurIPS, 2017.",
        "D. P. Kingma and J. Ba, “Adam: A method for stochastic optimization,” "
        "ICLR, 2015.",
        "P. Zaviska et al., “A survey of audio declipping methods,” 2021.",
    ]
    tf = textbox(s, X0, 1.40, 5.55, 5.2)
    half = (len(refs) + 1) // 2
    for i, r in enumerate(refs[:half]):
        para(tf, f"[{i + 1}]  {r}", size=9.5, first=(i == 0), space_after=7,
             line=1.05)
    tf2 = textbox(s, X0 + 6.0, 1.40, 5.5, 5.2)
    for i, r in enumerate(refs[half:]):
        para(tf2, f"[{i + half + 1}]  {r}", size=9.5, first=(i == 0),
             space_after=7, line=1.05)

    panel(s, X0, 4.55, 11.5, 1.05, fill=CREAM)
    tf4 = textbox(s, X0 + 0.24, 4.66, 11.0, 0.85)
    para(tf4, "**Code and demo:**  github.com/lohitaksha06/audio-trim",
         size=12, first=True, space_after=4)
    para(tf4, "**Run it:**  python app.py      **Numbers:**  "
              "outputs/RESULTS.md      **Report:**  docs/ML_Term_Report_IEEE.pdf",
         size=10.5, color=GREY, space_after=0)

    tf3 = textbox(s, X0, 6.10, 11.5, 0.4)
    para(tf3, "Thank you — questions?", size=16, color=MAROON, bold=True,
         first=True, align=PP_ALIGN.CENTER)
    notes(s, "Ten references; the full list is in the report.")
    return s


def slide_deliverables(prs):
    s = new_slide(prs, "What we hand in: report, deck, code, demo",
                  "Deliverables")
    cards = [
        ("Report", ["IEEE two-column PDF, about 10 pages",
                    "Word cover-sheet version for submission",
                    "Same numbers as this deck"]),
        ("Deck", ["18 slides, one per rubric component",
                  "Speaker notes on every slide",
                  "Rebuilt by scripts/build_ppt.py"]),
        ("Code", ["Preprocessing + four training scripts",
                  "Evaluation and every figure",
                  "Seeds and commands in the README"]),
        ("Demo", ["app.py — upload or microphone",
                  "Two readings + cleaned audio",
                  "CPU only, about 2 s per clip"]),
    ]
    x = X0
    for head, lines in cards:
        panel(s, x, 1.42, 2.72, 1.55, fill=MAROON_L, accent=MAROON)
        tf = textbox(s, x + 0.18, 1.51, 2.4, 1.38)
        para(tf, head, size=12, color=MAROON, bold=True, first=True,
             space_after=5)
        for ln in lines:
            para(tf, "•  " + ln, size=9.2, color=DARK, space_after=3,
                 line=1.05)
        x += 2.72 + 0.19

    rows = [
        ["Where", "What is inside"],
        ["docs/", "Report (PDF + Word), this deck, viva Q&A, demo script"],
        ["scripts/", "Preprocess, train_diagnoser, train_denoiser, "
         "train_declipper_td, evaluate, figures, build_ppt"],
        ["outputs/", "models/*.pt · metrics/*.json · figures/*.png · "
         "RESULTS.md"],
        ["app.py", "The Gradio demo: upload or microphone → readings → "
         "cleaned audio"],
        ["data/", "Manifests and the build script; the 11,572-clip corpus is "
         "rebuilt, not shipped"],
    ]
    table(s, rows, y=3.24, w=11.5, col_w=[1.7, 9.8], size=9.5, row_h=0.32,
          head_h=0.28)

    panel(s, X0, 5.22, 11.5, 0.55, fill=CREAM)
    tf = textbox(s, X0 + 0.22, 5.30, 11.1, 0.4)
    para(tf, "**Reproduce:** python scripts/build_ppt.py and python app.py — "
             "both read the saved checkpoints, nothing is retrained.",
         size=10.5, first=True)
    panel(s, X0, 5.92, 11.5, 0.55, fill=BLUE_L, accent=BLUE)
    tf = textbox(s, X0 + 0.22, 6.00, 11.1, 0.4)
    para(tf, "**Submit:** hard copy of the report + TurnItIn PDF; code and the "
             "demo link are on the cover sheet.", size=10.5, first=True)
    notes(s, "Close on the package: the PDF report, the Word cover sheet, the "
             "deck, the code, and the working app. Everything regenerates from "
             "the saved results.")
    return s


# ---------------------------------------------------------------- main
def build(out: Path) -> Path:
    meta = {}
    if META.is_file():
        meta = json.loads(META.read_text(encoding="utf-8"))

    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W)
    prs.slide_height = Inches(SLIDE_H)

    title_slide(prs, meta)
    slide_problem(prs)
    slide_literature(prs)
    slide_dataset(prs)
    slide_preprocessing(prs)
    slide_system(prs)
    slide_diagnoser(prs)
    slide_other_models(prs)
    slide_training(prs)
    slide_metrics(prs)
    slide_results(prs)
    slide_fit(prs)
    slide_dimensionality(prs)
    slide_explain(prs)
    slide_demo(prs)
    slide_deliverables(prs)
    slide_conclusion(prs)
    slide_refs(prs)

    out.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out))
    print(f"wrote {out}  ({out.stat().st_size / 1024:.0f} KB, "
          f"{len(prs.slides)} slides)")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Build the presentation deck.")
    ap.add_argument("--out", type=Path,
                    default=ROOT / "docs" / "ML_Term_Presentation.pptx")
    args = ap.parse_args()
    build(args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
