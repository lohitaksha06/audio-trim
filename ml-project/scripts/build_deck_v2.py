#!/usr/bin/env python3
"""23-slide ML deck in the AG-ORBF reference style.

Cream page, maroon titles, Segoe UI, a small left-aligned section kicker (no
"Component N" pills), plain-English explanations, model names, dataset sources
and construction, and visual analysis (learning/repair curves, correlation
heatmap, saliency, separability, t-SNE, PCA, router).

    python scripts/build_deck_v2.py

Output: docs/ML_Term_Presentation_v2.pptx
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "outputs" / "figures"
OUT = ROOT / "docs" / "ML_Term_Presentation_v2.pptx"

CREAM = RGBColor(0xFD, 0xFC, 0xFA)
MAROON = RGBColor(0x8C, 0x1D, 0x40)
DARK = RGBColor(0x2B, 0x2F, 0x36)
GREY = RGBColor(0x60, 0x62, 0x67)
LGREY = RGBColor(0x8A, 0x8F, 0x99)
CARD = RGBColor(0xF3, 0xF1, 0xEC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Segoe UI"
TOTAL = 23

NAME1 = "Aditi Singhal"
ROLL1 = "BL.SC.U4CSE24002"
NAME2 = "Lohitaksha Patary"
ROLL2 = "BL.SC.U4CSE24025"


def new_slide(prs, kicker, title):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = CREAM
    if kicker:
        kb = s.shapes.add_textbox(Inches(0.62), Inches(0.34), Inches(9.0), Inches(0.3))
        r = kb.text_frame.paragraphs[0].add_run()
        r.text = kicker.upper()
        r.font.name = FONT
        r.font.size = Pt(10)
        r.font.bold = True
        r.font.color.rgb = MAROON
    tb = s.shapes.add_textbox(Inches(0.62), Inches(0.6), Inches(12.1), Inches(0.62))
    tf = tb.text_frame
    tf.word_wrap = True
    r = tf.paragraphs[0].add_run()
    r.text = title
    r.font.name = FONT
    r.font.size = Pt(23)
    r.font.bold = True
    r.font.color.rgb = MAROON
    return s


def footer(s, n):
    b = s.shapes.add_textbox(Inches(0.62), Inches(7.08), Inches(6.0), Inches(0.28))
    r = b.text_frame.paragraphs[0].add_run()
    r.text = "23CSE301 \u00b7 Audelle \u00b7 Fix my recording"
    r.font.name = FONT
    r.font.size = Pt(9)
    r.font.color.rgb = LGREY
    b2 = s.shapes.add_textbox(Inches(11.6), Inches(7.08), Inches(1.1), Inches(0.28))
    p = b2.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    r2 = p.add_run()
    r2.text = f"{n} / {TOTAL}"
    r2.font.name = FONT
    r2.font.size = Pt(9)
    r2.font.color.rgb = LGREY


def bullets(s, x, y, w, h, items, size=12.5):
    box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        text, level = item if isinstance(item, tuple) else (item, 0)
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(5)
        r = p.add_run()
        r.text = ("\u2022 " if level == 0 else "    \u2013 ") + text
        r.font.name = FONT
        r.font.size = Pt(size if level == 0 else size - 1)
        r.font.bold = level == 0
        r.font.color.rgb = DARK if level == 0 else GREY


def card(s, x, y, w, h, title, lines, size=11, fill=CARD):
    shp = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    shp.line.fill.background()
    tf = shp.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.14)
    tf.margin_right = Inches(0.14)
    tf.margin_top = Inches(0.08)
    p0 = tf.paragraphs[0]
    r0 = p0.add_run()
    r0.text = title
    r0.font.name = FONT
    r0.font.size = Pt(size + 1.5)
    r0.font.bold = True
    r0.font.color.rgb = MAROON
    p0.space_after = Pt(2)
    for line in lines:
        p = tf.add_paragraph()
        p.space_after = Pt(2)
        r = p.add_run()
        r.text = line
        r.font.name = FONT
        r.font.size = Pt(size)
        r.font.color.rgb = DARK


def figure(s, name, x, y, w, h):
    path = FIG / name
    im = Image.open(path)
    iw, ih = im.size
    ar = iw / ih
    if w / h > ar:
        nh = h
        nw = nh * ar
    else:
        nw = w
        nh = nw / ar
    cx = x + (w - nw) / 2
    cy = y + (h - nh) / 2
    s.shapes.add_picture(str(path), Inches(cx), Inches(cy), Inches(nw), Inches(nh))


def table(s, x, y, w, h, data, col_w=None, size=10.5):
    rows, cols = len(data), len(data[0])
    gt = s.shapes.add_table(rows, cols, Inches(x), Inches(y), Inches(w), Inches(h)).table
    if col_w:
        for i, cw in enumerate(col_w):
            gt.columns[i].width = Inches(cw)
    for r in range(rows):
        for c in range(cols):
            cell = gt.cell(r, c)
            cell.text = str(data[r][c])
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.05)
            cell.margin_right = Inches(0.05)
            for p in cell.text_frame.paragraphs:
                for run in p.runs:
                    run.font.name = FONT
                    run.font.size = Pt(size)
                    run.font.bold = (r == 0)
                    run.font.color.rgb = WHITE if r == 0 else DARK
            cell.fill.solid()
            cell.fill.fore_color.rgb = MAROON if r == 0 else (CREAM if r % 2 else CARD)
    return gt


def main():
    prs = Presentation()
    prs.slide_width = Inches(13.33)
    prs.slide_height = Inches(7.5)
    n = 0

    # 1 — title
    n += 1
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = CREAM
    tb = s.shapes.add_textbox(Inches(0.8), Inches(1.15), Inches(11.7), Inches(1.7))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = "Audelle \u2014 Fix My Recording"
    r.font.name = FONT
    r.font.size = Pt(34)
    r.font.bold = True
    r.font.color.rgb = MAROON
    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    r2 = p2.add_run()
    r2.text = "Four small neural models that diagnose, denoise and declip damaged speech"
    r2.font.name = FONT
    r2.font.size = Pt(16)
    r2.font.color.rgb = GREY

    tb2 = s.shapes.add_textbox(Inches(0.8), Inches(3.15), Inches(11.7), Inches(0.35))
    p = tb2.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    rr = p.add_run()
    rr.text = "23CSE301 \u00b7 Term project \u00b7 Final presentation"
    rr.font.name = FONT
    rr.font.size = Pt(13)
    rr.font.color.rgb = GREY

    table(s, 1.9, 3.7, 9.5, 1.2, [
        ["Author", "Roll number"],
        [NAME1, ROLL1],
        [NAME2, ROLL2],
    ], col_w=[5.0, 4.5], size=12)

    tb3 = s.shapes.add_textbox(Inches(1.9), Inches(5.15), Inches(9.5), Inches(0.6))
    p = tb3.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    rr = p.add_run()
    rr.text = "Dept. of CSE, Amrita School of Computing, Bengaluru \u00b7 Amrita Vishwa Vidyapeetham"
    rr.font.name = FONT
    rr.font.size = Pt(11)
    rr.font.color.rgb = DARK

    # stats strip
    stats = [("11,572", "labelled clips"), ("28 + 2", "speakers"), ("154,978", "diagnoser weights")]
    x = 1.4
    for big, small in stats:
        card(s, x, 5.95, 3.4, 0.95, big, [small], size=10)
        x += 3.65
    footer(s, n)

    # 2 — problem
    n += 1
    s = new_slide(prs, "Problem", "What goes wrong with a phone recording")
    card(s, 0.62, 1.35, 6.0, 2.5, "Two kinds of damage",
         ["Noise \u2014 unwanted sound on top of the voice (fan, traffic, a room).",
          "Clipping \u2014 the loudest peaks are sliced flat because the file ran out of room; the missing peak never comes back."])
    card(s, 7.0, 1.35, 5.7, 2.5, "Why it matters",
         ["A fixed DSP repair applies the same rule to every file.",
          "It cannot say how noisy or how clipped a file is \u2014 so it cannot choose the right repair or warn the user."])
    card(s, 0.62, 4.05, 12.1, 1.2, "Problem statement",
         ["From one recording, measure how noisy it is (SNR = voice versus background) and how much is clipped, then repair it."])
    bullets(s, 0.62, 5.45, 12.1, 1.4, [
        "Objective: four small models trained from scratch \u2014 a diagnoser, a denoiser, a declipper and a router \u2014 each measured against a baseline.",
    ])
    footer(s, n)

    # 3 — literature
    n += 1
    s = new_slide(prs, "Background", "Literature review and the gap")
    card(s, 0.62, 1.35, 5.9, 2.7, "Classical DSP",
         ["Spectral subtraction (Boll 1979), Wiener filtering (Lim & Oppenheim 1979), statistical MMSE (Ephraim & Malah 1984)."])
    card(s, 6.9, 1.35, 5.8, 2.7, "Learned models",
         ["DNN regression (Xu 2014), U-Net masks (Park & Lee 2017), GANs (SEGAN 2017).",
          "Benchmark: VoiceBank-DEMAND (Valentini-Botinhao 2016); noise: DEMAND (Thiemann 2013)."])
    card(s, 0.62, 4.25, 12.1, 2.2, "The gap we fill",
         ["No published system turns one phone recording into a calibrated measurement AND a repair chain, with exact labels and a reproducible CPU benchmark.",
          "Declipping is usually shown only at full-scale flat-tops; we test it at realistic thresholds."])
    footer(s, n)

    # 4 — dataset sources
    n += 1
    s = new_slide(prs, "Data \u00b7 Sources", "Two public datasets, combined into one")
    table(s, 0.5, 1.35, 12.3, 2.0, [
        ["Part", "Source", "What we used"],
        ["Clean speech", "VoiceBank-DEMAND \u2014 Univ. of Edinburgh DataShare, record 10283/2791 (Valentini-Botinhao 2016)", "clean utterances, 16 kHz; 28 speakers + p232, p257"],
        ["Noise", "DEMAND \u2014 Zenodo record 1227121 (Thiemann 2013)", "16 noise recordings, 16 kHz (hallway, living room, office, park, \u2026)"],
    ], col_w=[1.5, 6.4, 4.4], size=9.5)
    bullets(s, 0.62, 3.55, 12.1, 2.4, [
        "16 kHz VoiceBank from the public HuggingFace mirror JacobLinCool/VoiceBank-DEMAND-16k; DEMAND zips straight from Zenodo \u2014 fetched by scripts/download_data.py.",
        "We did NOT use the pre-mixed \u201cnoisy\u201d files \u2014 we build the damage ourselves from the clean halves (next slide).",
    ])
    card(s, 0.62, 5.3, 12.1, 1.1, "Why combine them",
         ["Clean speech gives the ground truth; noise gives realistic damage. Mixing the two lets us control the exact SNR and clipping \u2014 so every label is exact."])
    footer(s, n)

    # 5 — dataset construction
    n += 1
    s = new_slide(prs, "Data \u00b7 Construction", "How the 11,572 labelled clips were made")
    bullets(s, 0.62, 1.35, 7.4, 2.6, [
        "1.  Take one clean VoiceBank sentence.",
        "2.  Add one DEMAND noise recording at a random SNR between 0 and 30 dB.",
        "3.  Normalise the peak to 0.6\u20131.0, then hard-clip at 15\u201390% of the peak.",
        "4.  Store the true SNR and the true clipped fraction \u2014 no hand labelling.",
    ], size=12)
    card(s, 8.2, 1.35, 4.5, 2.6, "The splits",
         ["Train 9,988 \u00b7 Val 1,584 \u00b7 Test 824.",
          "Split by speaker, never by utterance.",
          "Test speakers p232 and p257 appear nowhere in training."])
    table(s, 0.62, 4.2, 12.1, 2.2, [
        ["Property", "Value"],
        ["Clips", "11,572 \u00b7 28 speakers \u00b7 16 noise recordings"],
        ["Clipped clips", "80.2%  (clipped fraction mean 3.1%, max 46.9%)"],
        ["SNR range", "0\u201330 dB, mean 15.0"],
        ["Duration", "1.1 \u2013 15.1 s"],
    ], col_w=[3.0, 9.1], size=10.5)
    footer(s, n)

    # 6 — preprocessing
    n += 1
    s = new_slide(prs, "Data \u00b7 Preprocessing", "Turning sound into a picture the model can read")
    steps = [("1", "Load", "any WAV, FLAC or OGG"), ("2", "16 kHz mono", "standard speech rate"),
             ("3", "Frame", "512 samples (32 ms), hop 160"), ("4", "Mel filterbank", "64 bands, like hearing"),
             ("5", "Log + scale", "compress the range")]
    x = 0.62
    for num, t, d in steps:
        card(s, x, 1.35, 2.35, 1.9, f"{num} \u00b7 {t}", [d], size=9.5)
        x += 2.47
    bullets(s, 0.62, 3.5, 12.1, 1.2, [
        "The result is one 64 \u00d7 time \u201cpicture of sound\u201d \u2014 a log-mel spectrogram: time on one side, pitch on the other, brightness = loudness.",
        "The model never sees the raw waveform; it reads this picture. That is why learning is fast on a CPU.",
    ], size=12)
    figure(s, "fig_eda_histograms.png", 1.4, 4.7, 10.5, 2.1)
    footer(s, n)

    # 7 — system flow
    n += 1
    s = new_slide(prs, "System", "Four models, one flow")
    figure(s, "fig_project_flow.png", 0.9, 1.3, 11.5, 3.7)
    bullets(s, 0.62, 5.15, 12.1, 1.6, [
        "Diagnoser (small CNN) \u2192 Denoiser (U-Net) \u2192 Declipper (Wave-U-Net) \u2192 Router (decision tree).",
        "The diagnoser measures; the router chooses; the denoiser and declipper repair.",
    ], size=12)
    footer(s, n)

    # 8 — diagnoser architecture
    n += 1
    s = new_slide(prs, "Model 1 \u00b7 Diagnoser", "A small CNN that reads the picture")
    figure(s, "fig_diagnoser_flow.png", 0.9, 1.3, 7.2, 3.5)
    card(s, 8.4, 1.3, 4.3, 1.5, "The model",
         ["3 conv blocks (16/32/64) + adaptive 4\u00d74 pool + one 128-dense layer.",
          "154,978 parameters \u00b7 615 KB \u00b7 trains on a CPU."])
    card(s, 8.4, 3.0, 4.3, 1.8, "Two outputs, one trunk",
         ["SNR (dB) \u2014 voice versus background noise.",
          "Clipped fraction \u2014 share of samples flattened.",
          "Loss = L1(SNR/30) + L1(clip)."])
    footer(s, n)

    # 9 — how it decides
    n += 1
    s = new_slide(prs, "Model 1 \u00b7 How it decides", "One forward pass, in plain words")
    bullets(s, 0.62, 1.35, 12.1, 2.0, [
        "Input: the 64 \u00d7 time picture, standardised per clip.",
        "The conv stack finds patterns (hiss, flat peaks); the dense layer combines them; two heads each write one number.",
        "No thresholding, no rules \u2014 the two numbers are regressed directly, so they are real values (e.g. 8.3 dB, 4.1%).",
    ], size=12)
    card(s, 0.62, 3.55, 5.9, 2.0, "Why two heads share a trunk",
         ["Noise and clipping are both properties of the same waveform, so one fingerprint serves both answers.",
          "It is cheaper and it regularises \u2014 the trunk cannot overfit one task."])
    card(s, 6.9, 3.55, 5.8, 2.0, "Worked example",
         ["A clip truly at 10 dB / 3% clipped \u2192 the model says 8.5 dB / 4.2%.",
          "That is 1.5 dB and 0.8 points off \u2014 it lands in the \u00b12 dB bucket."])
    footer(s, n)

    # 10 — models 2-4
    n += 1
    s = new_slide(prs, "Models 2\u20134", "Denoiser, declipper and router \u2014 in plain words")
    table(s, 0.5, 1.35, 12.3, 3.3, [
        ["Model", "Plain-English job", "How it works", "Result"],
        ["2 \u00b7 Denoiser", "remove steady background noise", "U-Net predicts a keep-mask for every time-frequency cell", "+7.69 dB SI-SDR"],
        ["3 \u00b7 Declipper", "rebuild the flattened peaks", "Wave-U-Net edits the raw waveform samples directly", "+1.83 dB SI-SDR"],
        ["4 \u00b7 Router", "choose which repair to apply", "depth-3 decision tree on (SNR, clipped %)", "38.8% oracle agreement"],
    ], col_w=[1.7, 3.4, 5.2, 2.0], size=10)
    card(s, 0.62, 4.9, 5.9, 1.5, "Why the first declipper failed",
         ["Clipping damages phase as well as loudness; a magnitude mask cannot put the timing back (\u22120.10 dB)."])
    card(s, 6.9, 4.9, 5.8, 1.5, "Why the router is weak",
         ["When the declipper adds little, \u201cdenoise\u201d and \u201cboth\u201d sound the same, so the tree cannot separate them."])
    footer(s, n)

    # 11 — repair curves
    n += 1
    s = new_slide(prs, "Models 2\u20134 \u00b7 Curves", "How the repair models learned")
    figure(s, "fig_training_histories.png", 0.9, 1.3, 8.4, 3.6)
    bullets(s, 9.5, 1.35, 3.2, 3.5, [
        "Denoiser climbs to +7.7 dB and stabilises.",
        "Declipper needs the right loss (SI-SDR, not L1) to climb.",
        "Validation = unseen speakers, so the curve is honest.",
    ], size=11)
    footer(s, n)

    # 12 — training
    n += 1
    s = new_slide(prs, "Training", "How we trained it, without the maths")
    cards = [
        ("Data", ["11,572 clips, 16 kHz, 1 s crops, random SNR each epoch."]),
        ("Optimiser", ["Adam; L1 on SNR + clipped fraction; 25 epochs; ~13 s/epoch on a CPU."]),
        ("Guardrails", ["4 threads, gradient clipping, best checkpoint chosen on validation."]),
        ("Split", ["Speaker-disjoint \u2014 the test voices are never seen while training."]),
    ]
    x = 0.62
    for t, lines in cards:
        card(s, x, 1.35, 2.95, 1.9, t, lines, size=10)
        x += 3.08
    figure(s, "fig_learning_curve.png", 2.0, 3.5, 9.3, 3.1)
    footer(s, n)

    # 13 — metrics
    n += 1
    s = new_slide(prs, "Metrics", "The metrics, in plain words")
    table(s, 0.5, 1.35, 12.3, 3.4, [
        ["Metric", "What it means", "Better"],
        ["MAE SNR (dB)", "average error of the predicted noise level", "lower"],
        ["SNR correlation", "how closely predictions track the truth (0\u20131)", "higher"],
        ["Clipped-fraction error", "average error of the predicted clipped share", "lower"],
        ["SI-SDR", "how much of the output is the wanted sound, not the error", "higher"],
        ["Clip F1", "balance of precision and recall for \u201cis this clipped?\u201d", "higher"],
        ["Oracle agreement", "how often the router picks the best pipeline", "higher"],
    ], col_w=[3.0, 7.5, 1.8], size=11)
    footer(s, n)

    # 14 — main results
    n += 1
    s = new_slide(prs, "Results", "Main result on unseen speakers")
    table(s, 0.5, 1.35, 7.5, 3.2, [
        ["On 824 clips from 2 unseen speakers", "Ours", "Shipped DSP", "Better?"],
        ["SNR error (MAE, dB)", "2.09", "4.91", "2.3\u00d7 lower"],
        ["SNR correlation", "0.945", "0.865", "yes"],
        ["Clipped-fraction error", "0.0120", "no estimate", "new"],
        ["Clip detection F1", "0.896", "0.000", "different definition"],
    ], col_w=[3.1, 1.4, 1.7, 1.3], size=10)
    figure(s, "fig_deck_result.png", 8.3, 1.3, 4.4, 3.2)
    card(s, 0.62, 4.8, 12.1, 1.6, "What this means",
         ["On speakers the model has never heard, its noise estimate is less than half as far off as the DSP\u2019s (2.09 vs 4.91 dB).",
          "The F1 row is a definition, not a win \u2014 the shipped detector only looks for full-scale flat-tops."])
    footer(s, n)

    # 15 — fit
    n += 1
    s = new_slide(prs, "Results \u00b7 Fit", "Is it overfitting? Seen vs unseen")
    figure(s, "fig_seen_unseen.png", 0.9, 1.3, 7.2, 3.6)
    card(s, 8.4, 1.35, 4.3, 1.7, "The gap",
         ["Seen speakers 1.95 dB, unseen 2.32 dB.",
          "Gap +0.38 dB \u2014 the model learned the damage, not the voices."])
    card(s, 8.4, 3.2, 4.3, 1.7, "Under-fit / over-fit",
         ["Over-fit \u2192 train \u226a validation. Under-fit \u2192 both high.",
          "We are in between: both low, gap small."])
    footer(s, n)

    # 16 — separability
    n += 1
    s = new_slide(prs, "Analysis \u00b7 Separability", "Can the features tell clips apart?")
    figure(s, "fig_separability_2dpca.png", 0.9, 1.3, 6.6, 3.4)
    figure(s, "analysis_tsne_clip.png", 7.8, 1.3, 4.9, 3.4)
    card(s, 0.62, 5.0, 12.1, 1.4, "Reading it",
         ["Clipped vs not overlaps heavily in 2-D (2-D Fisher \u2248 0) \u2014 clipping is a subtle cue, so a CNN is needed.",
          "SNR separates better (Fisher 0.54); t-SNE shows the same clusters. Probes are in-sample, so optimistic."])
    footer(s, n)

    # 17 — dimensionality
    n += 1
    s = new_slide(prs, "Analysis \u00b7 Dimensionality", "PCA: how much information the picture carries")
    figure(s, "fig_pca_scree.png", 0.9, 1.3, 7.2, 3.6)
    bullets(s, 8.4, 1.35, 4.3, 3.6, [
        "8,768 raw values per clip.",
        "Component 1 explains 9.5%; top-2 14.2%.",
        "Even 50 components leave ~33% unexplained \u2014 the picture is high-dimensional, so we let the CNN find the structure.",
    ], size=11)
    footer(s, n)

    # 18 — correlation
    n += 1
    s = new_slide(prs, "Analysis \u00b7 Correlation", "What the hand features tell us")
    figure(s, "fig_correlation_heatmap.png", 0.9, 1.3, 7.0, 3.7)
    bullets(s, 8.2, 1.35, 4.5, 3.7, [
        "peak \u2194 clipped fraction: \u22120.60 (louder peaks clip more).",
        "crest-factor \u2194 clipped: \u22120.55; RMS \u2194 SNR: \u22120.33.",
        "zero-crossing \u2194 centroid: +0.56.",
        "Hand features alone are weak \u2014 the CNN finds more.",
    ], size=11)
    footer(s, n)

    # 19 — explainability
    n += 1
    s = new_slide(prs, "Analysis \u00b7 Explainability", "Which parts of the sound drive the answer")
    figure(s, "fig_explainability.png", 0.9, 1.3, 7.4, 3.7)
    bullets(s, 8.5, 1.35, 4.2, 3.7, [
        "Saliency = slope of the SNR output w.r.t. each cell; bright = it pushed the answer.",
        "Attention sits on low-frequency speech energy (mel 1, 4, 5) spread over time.",
        "LIME and SHAP agree \u2014 a cross-check, not a replacement.",
    ], size=11)
    footer(s, n)

    # 20 — demo
    n += 1
    s = new_slide(prs, "Demo", "Live demo: give a recording, get two readings and clean audio")
    figure(s, "fig_app_top.png", 0.9, 1.3, 6.6, 3.6)
    bullets(s, 7.8, 1.35, 4.9, 3.6, [
        "Upload or record \u2192 \u201cFix my recording\u201d.",
        "Shows SNR, clipped %, and a cleaned WAV.",
        "Example: \u22123.2 dB \u2192 5.4 dB SNR; clipped 11.3% \u2192 2.2%.",
        "Runs from the saved checkpoints; nothing trains live.",
    ], size=11)
    footer(s, n)

    # 21 — conclusion
    n += 1
    s = new_slide(prs, "Conclusion", "What worked, what did not")
    card(s, 0.62, 1.35, 5.9, 2.5, "Worked",
         ["Diagnoser: 2.09 dB SNR error, 0.945 correlation.",
          "Denoiser: +7.69 dB SI-SDR.",
          "Declipper: +1.83 dB once the loss was right."])
    card(s, 6.9, 1.35, 5.8, 2.5, "Weak / failed",
         ["Magnitude-mask declipper failed (\u22120.10 dB).",
          "Router only 38.8% \u2014 because the declipper adds little."])
    card(s, 0.62, 4.05, 12.1, 1.3, "Future work",
         ["GPU training for larger models, real phone recordings, dereverberation, a learned repair order."])
    footer(s, n)

    # 22 — deliverables
    n += 1
    s = new_slide(prs, "Deliverables", "What we hand in")
    table(s, 0.5, 1.35, 12.3, 2.6, [
        ["Item", "Where"],
        ["IEEE report", "docs/ML_Term_Report_IEEE_fixed.pdf (9 pages, Times New Roman)"],
        ["Deck", "docs/ML_Term_Presentation_v2.pptx (this file, 23 slides)"],
        ["Code", "ml-project/scripts \u2014 data, training, evaluation, analysis, explainability"],
        ["Demo", "ml-project/project \u2014 python app.py \u2192 http://127.0.0.1:7860"],
    ], col_w=[2.2, 10.1], size=10.5)
    footer(s, n)

    # 23 — references
    n += 1
    s = new_slide(prs, "References", "Thank you \u00b7 Questions?")
    bullets(s, 0.62, 1.35, 12.1, 3.6, [
        "[1] Boll, spectral subtraction, IEEE TASSP 1979.  [2] Lim & Oppenheim, Proc. IEEE 1979.",
        "[3] Ephraim & Malah, MMSE short-time spectral amplitude, 1984.",
        "[4] Xu et al., DNN regression for speech enhancement, 2014.",
        "[5] Park & Lee, U-Net mask, Interspeech 2017.  [6] Pascual et al., SEGAN, 2017.",
        "[7] Valentini-Botinhao et al., VoiceBank-DEMAND, 2016.  [8] Thiemann et al., DEMAND, 2013.",
        "[9] Kitic et al., A-SPADE declipping, 2015.  [10] Ribeiro et al., LIME, 2016.  [11] Lundberg & Lee, SHAP, 2017.",
    ], size=11)
    footer(s, n)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT))
    print(f"saved {OUT} ({len(prs.slides._sldIdLst)} slides)")


if __name__ == "__main__":
    main()
