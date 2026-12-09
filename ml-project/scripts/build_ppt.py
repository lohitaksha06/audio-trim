#!/usr/bin/env python3
"""Build the presentation deck from the report figures and saved results.

    python scripts/build_ppt.py
    python scripts/build_ppt.py --out docs/ML_Term_Presentation.pptx

Requires python-pptx.  Every number matches outputs/RESULTS.md; no number is
invented here.  Speaker notes are attached to each slide so the deck doubles as
the demo script.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "outputs" / "figures"

NAVY = RGBColor(0x1F, 0x3B, 0x5C)
BLUE = RGBColor(0x2F, 0x6D, 0xB3)
ORANGE = RGBColor(0xE0, 0x7B, 0x39)
GREEN = RGBColor(0x3F, 0x9B, 0x63)
GREY = RGBColor(0x5A, 0x62, 0x6B)
LIGHT = RGBColor(0xEE, 0xF2, 0xF7)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
DARK = RGBColor(0x21, 0x25, 0x2B)

FONT = "Calibri"
SLIDE_W, SLIDE_H = 13.333, 7.5


# ---------------------------------------------------------------------------
# Building blocks
# ---------------------------------------------------------------------------
def new_slide(prs: Presentation, title: str, kicker: str | None = None):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    band = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0,
                                  Inches(SLIDE_W), Inches(1.02))
    band.fill.solid()
    band.fill.fore_color.rgb = NAVY
    band.line.fill.background()
    band.shadow.inherit = False

    tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.16),
                                  Inches(11.4), Inches(0.72))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title
    r.font.size = Pt(26)
    r.font.bold = True
    r.font.name = FONT
    r.font.color.rgb = WHITE

    if kicker:
        kb = slide.shapes.add_textbox(Inches(11.0), Inches(0.28),
                                      Inches(2.0), Inches(0.45))
        kp = kb.text_frame.paragraphs[0]
        kp.alignment = PP_ALIGN.RIGHT
        kr = kp.add_run()
        kr.text = kicker
        kr.font.size = Pt(10)
        kr.font.bold = True
        kr.font.name = FONT
        kr.font.color.rgb = RGBColor(0xC9, 0xD6, 0xE8)

    add_footer(slide, len(prs.slides))
    return slide


def add_footer(slide, num: int) -> None:
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, Inches(7.28),
                                 Inches(SLIDE_W), Inches(0.22))
    bar.fill.solid()
    bar.fill.fore_color.rgb = LIGHT
    bar.line.fill.background()
    bar.shadow.inherit = False

    tf = slide.shapes.add_textbox(Inches(0.45), Inches(7.26),
                                  Inches(8.0), Inches(0.26)).text_frame
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = "Audelle — Fix my recording  ·  23CSE301 Machine Learning"
    r.font.size = Pt(9)
    r.font.name = FONT
    r.font.color.rgb = GREY

    tb = slide.shapes.add_textbox(Inches(12.3), Inches(7.26),
                                  Inches(0.8), Inches(0.26)).text_frame
    p = tb.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    r = p.add_run()
    r.text = str(num)
    r.font.size = Pt(9)
    r.font.name = FONT
    r.font.color.rgb = GREY


def add_bullets(slide, items, *, left=0.6, top=1.3, width=6.0, height=5.6,
                size=18, color=DARK, gap=8):
    tf = slide.shapes.add_textbox(Inches(left), Inches(top),
                                  Inches(width), Inches(height)).text_frame
    tf.word_wrap = True
    first = True
    for item in items:
        level = 0
        text = item
        if isinstance(item, tuple):
            level, text = item
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.level = level
        p.space_after = Pt(gap if level == 0 else max(2, gap - 3))
        p.line_spacing = 1.04
        marker = "•  " if level == 0 else "–  "
        r = p.add_run()
        r.text = marker + text
        r.font.size = Pt(size if level == 0 else size - 3)
        r.font.name = FONT
        r.font.color.rgb = color if level == 0 else GREY
    return tf


def add_picture_fit(slide, path: Path, left, top, box_w, box_h):
    if not path.is_file():
        tb = slide.shapes.add_textbox(Inches(left), Inches(top),
                                      Inches(box_w), Inches(0.6))
        r = tb.text_frame.paragraphs[0].add_run()
        r.text = f"[missing figure: {path.name}]"
        r.font.size = Pt(12)
        r.font.color.rgb = RGBColor(0xB0, 0x30, 0x30)
        return None
    pic = slide.shapes.add_picture(str(path), Inches(left), Inches(top))
    native_w, native_h = pic.width, pic.height
    scale = min(Inches(box_w) / native_w, Inches(box_h) / native_h)
    pic.width = int(native_w * scale)
    pic.height = int(native_h * scale)
    pic.left = Inches(left) + int((Inches(box_w) - pic.width) / 2)
    pic.top = Inches(top) + int((Inches(box_h) - pic.height) / 2)
    return pic


def add_caption(slide, text, *, top=6.95, left=0.5, width=12.3, size=10):
    tf = slide.shapes.add_textbox(Inches(left), Inches(top),
                                  Inches(width), Inches(0.3)).text_frame
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.italic = True
    r.font.name = FONT
    r.font.color.rgb = GREY


def stat_card(slide, left, top, value, label, color=BLUE, width=2.9,
              height=1.25):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left),
                                  Inches(top), Inches(width), Inches(height))
    card.fill.solid()
    card.fill.fore_color.rgb = LIGHT
    card.line.color.rgb = color
    card.line.width = Pt(1.25)
    card.shadow.inherit = False
    tf = card.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = value
    r.font.size = Pt(24)
    r.font.bold = True
    r.font.name = FONT
    r.font.color.rgb = color
    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    r2 = p2.add_run()
    r2.text = label
    r2.font.size = Pt(10.5)
    r2.font.name = FONT
    r2.font.color.rgb = DARK


def notes(slide, text: str) -> None:
    slide.notes_slide.notes_text_frame.text = text


def box(slide, left, top, w, h, text, fill=BLUE, size=12, text_color=WHITE):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left),
                                 Inches(top), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    shp.line.fill.background()
    shp.shadow.inherit = False
    tf = shp.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = True
    r.font.name = FONT
    r.font.color.rgb = text_color


def arrow(slide, left, top, w=0.35, h=0.28):
    shp = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(left),
                                 Inches(top), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = ORANGE
    shp.line.fill.background()
    shp.shadow.inherit = False


# ---------------------------------------------------------------------------
# Slides
# ---------------------------------------------------------------------------
def title_slide(prs, meta):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0,
                                Inches(SLIDE_W), Inches(SLIDE_H))
    bg.fill.solid()
    bg.fill.fore_color.rgb = NAVY
    bg.line.fill.background()

    accent = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, Inches(4.55),
                                    Inches(SLIDE_W), Inches(0.09))
    accent.fill.solid()
    accent.fill.fore_color.rgb = ORANGE
    accent.line.fill.background()

    tf = slide.shapes.add_textbox(Inches(0.8), Inches(1.15),
                                  Inches(11.7), Inches(3.1)).text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = "Audelle — Fix my recording"
    r.font.size = Pt(46)
    r.font.bold = True
    r.font.name = FONT
    r.font.color.rgb = WHITE

    p2 = tf.add_paragraph()
    r2 = p2.add_run()
    r2.text = ("A lightweight neural diagnoser for noise and clipping "
               "in speech recordings")
    r2.font.size = Pt(22)
    r2.font.name = FONT
    r2.font.color.rgb = RGBColor(0xC9, 0xD6, 0xE8)

    p3 = tf.add_paragraph()
    p3.space_before = Pt(12)
    r3 = p3.add_run()
    r3.text = "23CSE301 — Machine Learning  ·  End Semester Project"
    r3.font.size = Pt(14)
    r3.font.bold = True
    r3.font.name = FONT
    r3.font.color.rgb = ORANGE

    members = meta.get("members", [])
    lines = [f"{m.get('roll','')}   {m.get('name','')}" for m in members]
    mtf = slide.shapes.add_textbox(Inches(0.8), Inches(4.9),
                                   Inches(11.0), Inches(1.4)).text_frame
    mtf.word_wrap = True
    first = True
    for ln in lines:
        p = mtf.paragraphs[0] if first else mtf.add_paragraph()
        first = False
        r = p.add_run()
        r.text = ln
        r.font.size = Pt(14)
        r.font.name = FONT
        r.font.color.rgb = WHITE

    ftf = slide.shapes.add_textbox(Inches(0.8), Inches(6.55),
                                   Inches(11.7), Inches(0.5)).text_frame
    fr = ftf.paragraphs[0].add_run()
    fr.text = (meta.get("department", "Computer Science and Engineering")
               + "  ·  " + meta.get("institution", "Amrita").split("\n")[0])
    fr.font.size = Pt(11)
    fr.font.name = FONT
    fr.font.color.rgb = RGBColor(0xC9, 0xD6, 0xE8)
    notes(slide, "One-sentence story: a damaged recording has two kinds of damage; "
                 "our model predicts how much of each so the product can choose a repair.")


def problem_slide(prs):
    s = new_slide(prs, "The problem: two kinds of damage", "01 · Motivation")
    add_bullets(s, [
        "Phones and laptops produce recordings that arrive damaged:",
        (1, "steady background noise (fans, traffic, room hum)"),
        (1, "hard clipping when the signal exceeds the format's range"),
        "Noise is summarised by SNR = 10·log₁₀(P_speech / P_noise) in dB",
        "Clipping is summarised by the clipped fraction (share of pinned samples)",
        "The product can repair them, but it cannot say how much damage exists",
        "Without a measurement, it cannot choose a repair or warn the user",
    ], size=18)
    stat_card(s, 8.9, 1.6, "80.2%", "of our 11,572 clips\ncontain clipping", ORANGE)
    stat_card(s, 8.9, 3.05, "0–30 dB", "continuous SNR range\n(deliberately uniform)", BLUE)
    stat_card(s, 8.9, 4.5, "2 targets", "SNR + clipped fraction\nfrom one clip", GREEN)
    notes(s, "Name both damage types early. SNR and clipped fraction are the two labels.")


def product_slide(prs):
    s = new_slide(prs, "Why the product needs a measurement stage", "01 · Motivation")
    add_bullets(s, [
        "Audelle's /features/clean page repairs with fixed DSP",
        "It estimates damage internally, but returns no calibrated number",
        "It cannot route: a noisy file needs denoising, a clipped file needs declipping",
        "It cannot flag a hopeless recording before spending compute",
        "Our contribution: measure first — predict SNR and clipped fraction",
        "Then the product can report a quality readout and pick a repair chain",
    ], left=0.6, width=7.0, size=18)
    box(s, 8.0, 1.75, 4.6, 1.0, "record → measure → decide → repair", NAVY, 15)
    box(s, 8.0, 3.15, 4.6, 1.25,
        "Diagnoser\n154,978 parameters · 615 KB · CPU", BLUE, 14)
    box(s, 8.0, 4.75, 4.6, 1.25,
        "Router\npicks none / denoise / declip / both", GREEN, 14)
    notes(s, "Be explicit: the live product still runs DSP. Our model is demonstrated separately.")


def literature_slide(prs):
    s = new_slide(prs, "Literature review", "02 · Background")
    add_bullets(s, [
        "Spectral subtraction (Boll 1979) → Wiener (Lim & Oppenheim 1979)",
        "Statistical MMSE (Ephraim & Malah 1984); decision-directed SNR (Scalart & Filho 1996)",
        "DNN regression on log-power spectra (Xu et al. 2014)",
        "Mask prediction / U-Net (Park & Lee 2017); SEGAN (Pascual et al. 2017)",
        "VoiceBank-DEMAND (Valentini-Botinhao et al. 2016): speaker-disjoint protocol",
        "Declipping: spline baseline, sparse recovery (Kitic et al. 2015), survey (Zaviska et al. 2021)",
        "Explainability: saliency (2014), LIME (2016), SHAP (2017)",
    ], size=16.5, gap=9)
    notes(s, "Do not recite every paper. Say: classical DSP → learned regression/masking → "
             "benchmark → declipping → explainability, and that we borrow the design space, "
             "not the architectures.")


def objectives_slide(prs):
    s = new_slide(prs, "Objectives", "02 · Scope")
    items = [
        ("1", "Diagnose", "predict SNR (dB) and clipped fraction from log-mel"),
        ("2", "Repair", "train denoiser, declipper and router from scratch"),
        ("3", "Measure", "speaker-disjoint splits, explicit baselines, seen/unseen gap"),
        ("4", "Explain", "PCA, correlation, separability, saliency/LIME/SHAP"),
    ]
    y = 1.55
    for num, head, sub in items:
        box(s, 0.75, y, 0.7, 0.7, num, ORANGE, 20)
        tf = s.shapes.add_textbox(Inches(1.65), Inches(y - 0.05),
                                  Inches(10.6), Inches(0.85)).text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        r = p.add_run()
        r.text = head + " — "
        r.font.size = Pt(20)
        r.font.bold = True
        r.font.name = FONT
        r.font.color.rgb = NAVY
        r2 = p.add_run()
        r2.text = sub
        r2.font.size = Pt(18)
        r2.font.name = FONT
        r2.font.color.rgb = DARK
        y += 1.15

    tf = s.shapes.add_textbox(Inches(0.75), Inches(6.15),
                              Inches(11.8), Inches(0.9)).text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = ("Non-claim: this is not state of the art. It is a small, reproducible, "
              "honestly measured pipeline.")
    r.font.size = Pt(13)
    r.font.italic = True
    r.font.name = FONT
    r.font.color.rgb = GREY
    notes(s, "Emphasise the non-claim; it protects you in the viva.")


def eda_slide(prs):
    s = new_slide(prs, "Dataset and EDA", "03 · Data")
    add_bullets(s, [
        "VoiceBank-DEMAND clean speech + DEMAND noise, 16 kHz",
        "11,572 clips · 28 speakers · 16 noise files",
        "Train / validation: 9,988 / 1,584 (speaker-disjoint)",
        "Held-out test: 824 clips, two unseen speakers (p232, p257)",
        "SNR near-uniform 0–30 dB (mean 15.04, std 8.67)",
        "Clipped fraction: median 0.0079, mean 0.0309, max 0.469",
        "Durations 1.09–15.11 s (median 2.68 s)",
        "Leakage check: PASS — no speaker in two splits",
    ], left=0.5, width=5.4, size=15, gap=7)
    add_picture_fit(s, FIG / "fig_eda_histograms.png", 6.0, 1.55, 7.0, 5.2)
    add_caption(s, "SNR is near-uniform by construction; clipping is long-tailed; clips are short.")
    notes(s, "Explain why SNR is uniform: it stops the regressor memorising a prior.")


def data_structure_slide(prs):
    s = new_slide(prs, "Splits and noise coverage", "03 · Data")
    add_picture_fit(s, FIG / "fig_eda_structure.png", 0.45, 1.5, 8.4, 5.2)
    add_bullets(s, [
        "Speaker-disjoint, not noise-disjoint",
        "The same noise file can appear in train and validation",
        "So the score is optimistic for unseen noise types",
        "We state this as a limitation, not hide it",
        "Exact labels: damage applied by construction",
    ], left=9.1, top=1.7, width=3.9, size=15, gap=10)
    notes(s, "This slide pre-empts the obvious leakage question.")


def preprocess_slide(prs):
    s = new_slide(prs, "Preprocessing", "03 · Data")
    steps = [
        ("16 kHz\nmono", BLUE),
        ("STFT\n512, hop 160", BLUE),
        ("64-band\nlog-mel", BLUE),
        ("per-clip\nstandardise", GREEN),
        ("labels:\nSNR, clip", ORANGE),
    ]
    x = 0.65
    for text, col in steps:
        box(s, x, 2.0, 2.15, 1.2, text, col, 15)
        if x < 10.5:
            arrow(s, x + 2.2, 2.46)
        x += 2.55
    add_bullets(s, [
        "STFT: 512-point FFT, hop 160 → 100 frames per second",
        "64 mel filters; the input is a 64 × T log-mel image",
        "Per-clip standardisation removes loudness, keeps spectral shape",
        "SNR normalised by 30 so both L1 terms are comparable",
        "Labels are exact: we mixed and clipped the audio ourselves",
    ], top=3.75, left=0.8, width=11.8, size=17, gap=9)
    notes(s, "Per-clip, not global: a global mean leaks test statistics.")


def architecture_slide(prs):
    s = new_slide(prs, "The diagnoser", "04 · Model")
    blocks = [
        ("input\n64 × T", BLUE),
        ("Conv 16 → 32 → 64\nBN + ReLU + pool", BLUE),
        ("adaptive\n4 × 4 pool", BLUE),
        ("FC → 128-D\nembedding", GREEN),
    ]
    x = 0.55
    for text, col in blocks:
        box(s, x, 1.75, 2.55, 1.35, text, col, 13)
        arrow(s, x + 2.62, 2.28)
        x += 2.95
    box(s, 11.55, 1.35, 1.55, 0.9, "SNR\n× 30", ORANGE, 12)
    box(s, 11.55, 2.55, 1.55, 0.9, "clip\nsigmoid", ORANGE, 12)

    add_bullets(s, [
        "154,978 parameters — trains on CPU",
        "Loss = L1(normalised SNR) + L1(clipped fraction)",
        "L1, not MSE: the clipped fraction is long-tailed",
        "Two heads share one trunk, so noise and clipping inform each other",
        "Adaptive pool makes any clip length work",
    ], top=3.35, left=0.8, width=11.8, size=17, gap=9)
    notes(s, "If asked why two heads: one shared representation, two output scales.")


def results_slide(prs):
    s = new_slide(prs, "Results against baselines", "05 · Results")
    add_picture_fit(s, FIG / "fig_model_comparison.png", 0.35, 1.45, 8.5, 5.1)
    stat_card(s, 9.1, 1.55, "2.09 dB", "test SNR MAE\n(DSP: 4.91 dB)", GREEN, 3.7, 1.15)
    stat_card(s, 9.1, 2.9, "0.945", "SNR correlation\n(DSP: 0.865)", BLUE, 3.7, 1.15)
    stat_card(s, 9.1, 4.25, "0.0120", "clipped-fraction MAE\n(F1 0.896)", ORANGE, 3.7, 1.15)
    add_caption(s, "Held-out test: 824 clips from two unseen speakers. Model halves the DSP's SNR error.")
    notes(s, "These are the three numbers to memorise. Note the test is speaker-disjoint.")


def generalisation_slide(prs):
    s = new_slide(prs, "It learned the damage, not the voice", "05 · Results")
    add_picture_fit(s, FIG / "fig_seen_unseen.png", 0.5, 1.5, 7.9, 5.1)
    add_bullets(s, [
        "Seen speakers: 1.95 dB",
        "Unseen speakers: 2.32 dB",
        "Gap: +0.38 dB",
        "",
        "A speaker-memorising model would blow up on unseen voices",
        "A small gap is the key generalisation check",
        "Validation beat the mean predictor: 2.32 vs 7.56 dB",
    ], left=8.7, top=1.6, width=4.3, size=15, gap=8)
    notes(s, "This is the single most important slide for the viva.")


def dimred_slide(prs):
    s = new_slide(prs, "Dimensionality and correlation", "05 · Analysis")
    add_picture_fit(s, FIG / "fig_pca_scree.png", 0.4, 1.45, 6.2, 5.2)
    add_picture_fit(s, FIG / "fig_correlation_heatmap.png", 6.7, 1.45, 6.2, 5.2)
    add_caption(s, "Left: 8,768 raw dims; comp 1 = 9.5%, top-50 = 67.1%. "
                   "Right: peak–clip −0.60, crest–clip −0.55; no hand feature predicts SNR.")
    notes(s, "The correlation matrix shows no shortcut: strongest hand feature with SNR is only −0.33.")


def separability_slide(prs):
    s = new_slide(prs, "Class separability — stated honestly", "05 · Analysis")
    add_picture_fit(s, FIG / "fig_clip_classification.png", 0.5, 1.5, 6.0, 4.8)
    add_bullets(s, [
        "Binary F1 = 0.896",
        "But majority 'always clipped' F1 ≈ 0.906",
        "So F1 is NOT the headline",
        "The headline is regression MAE = 0.0120",
        "",
        "Raw 2-D PCA: Fisher ≈ 0, probe 0.492 < majority 0.7625",
        "That is a 2-D projection problem, not a model problem",
        "Fix: repeat on the 128-D learned embedding, 70/30 probe",
    ], left=6.9, top=1.6, width=6.1, size=15, gap=8)
    notes(s, "Say the majority baseline out loud. It is the question the examiner is waiting for.")


def explain_slide(prs):
    s = new_slide(prs, "Explainability", "06 · Explainability")
    add_picture_fit(s, FIG / "fig_explainability.png", 0.4, 1.45, 8.2, 5.1)
    add_bullets(s, [
        "Gradient saliency (guaranteed)",
        "Low mel bands dominate:",
        (1, "mel 1 = 3.5%, mel 4/5 = 2.7%"),
        "Attention is distributed:",
        (1, "top 10% cells = 23.2%"),
        "Bands: low 29.7 / mid 32.1 / high 38.3%",
        "LIME agrees on the low band",
        "SHAP on an 8×8 pooled grid",
    ], left=8.8, top=1.55, width=4.2, size=14, gap=7)
    notes(s, "Interpretation: low bands carry speech energy; high-band share suggests noise-floor reading.")


def honesty_slide(prs):
    s = new_slide(prs, "What did not work", "06 · Honest results")
    add_picture_fit(s, FIG / "fig_training_histories.png", 0.45, 1.5, 7.6, 5.1)
    add_bullets(s, [
        "Denoiser: +7.69 dB SI-SDR — works",
        "Declipper: −0.10 dB — negative result",
        (1, "magnitude mask cannot restore phase"),
        (1, "time-domain U-Net stayed at identity"),
        "Router: 38.75% oracle agreement",
        (1, "declipper adds no gain → choices collapse"),
        (1, "'denoise' and 'both' are nearly tied"),
        "We report the failures, not just the wins",
    ], left=8.3, top=1.55, width=4.7, size=13.5, gap=6)
    notes(s, "Examiners reward honest negative results. Say the router is weak because of the declipper.")


def conclusion_slide(prs):
    s = new_slide(prs, "Conclusion and future work", "Wrap-up")
    add_bullets(s, [
        "A 155k-parameter diagnoser predicts SNR and clipped fraction from one clip",
        "It halves the DSP's SNR error and generalises to unseen speakers",
        "The denoiser works; the declipper is a negative result; the router is weak",
        "Every number is measured against an explicit baseline",
    ], top=1.45, left=0.7, width=11.9, size=18, gap=9)
    add_bullets(s, [
        "Future work",
        (1, "phase-aware / complex-spectrum declipper"),
        (1, "router trained on realised SI-SDR gain"),
        (1, "test on real phone recordings"),
        (1, "seed variance + hyper-parameter sweep"),
        (1, "ship the diagnoser as a product readout, DSP stays the repair"),
    ], top=4.05, left=0.7, width=11.9, size=16, gap=7)
    notes(s, "End on the measurement-before-repair idea, then move to the demo.")


def demo_slide(prs):
    s = new_slide(prs, "Demo & questions", "Live")
    add_bullets(s, [
        "python scripts/demo.py --smoke --denoise",
        "python scripts/demo.py --audio your_recording.wav --denoise",
        "notebooks/Colab_Final_Demo.ipynb (no local Python needed)",
        "",
        "The model needs no labels at inference — it is a regressor",
        "Audelle /features/clean runs DSP; our model is demoed separately",
    ], top=1.55, left=0.8, width=11.8, size=19, gap=12)
    box(s, 0.8, 5.15, 11.7, 1.2,
        "Model SNR vs DSP baseline  ·  clipped fraction  ·  denoised waveform",
        NAVY, 18)
    notes(s, "Fallback: show outputs/figures and outputs/demo/smoke_result.json if the live run fails.")


# ---------------------------------------------------------------------------
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Build the presentation deck.")
    ap.add_argument("--out", type=Path,
                    default=ROOT / "docs" / "ML_Term_Presentation.pptx")
    ap.add_argument("--meta", type=Path,
                    default=ROOT / "docs" / "report_meta.json")
    args = ap.parse_args(argv)

    import json
    meta = (json.loads(args.meta.read_text(encoding="utf-8"))
            if args.meta.is_file() else {})

    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W)
    prs.slide_height = Inches(SLIDE_H)

    title_slide(prs, meta)
    problem_slide(prs)
    product_slide(prs)
    literature_slide(prs)
    objectives_slide(prs)
    eda_slide(prs)
    data_structure_slide(prs)
    preprocess_slide(prs)
    architecture_slide(prs)
    results_slide(prs)
    generalisation_slide(prs)
    dimred_slide(prs)
    separability_slide(prs)
    explain_slide(prs)
    honesty_slide(prs)
    conclusion_slide(prs)
    demo_slide(prs)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(args.out))
    print(f"wrote {args.out}  ({args.out.stat().st_size // 1024} KB, "
          f"{len(prs.slides)} slides)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
