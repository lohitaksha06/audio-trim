#!/usr/bin/env python3
"""23-slide ML deck — dense AG-ORBF style (v3).

Bigger type, bigger figures, and a plain-English takeaway band on every slide so
no page is half-empty and bullets explain instead of just naming things.

    python scripts/build_deck_v2.py

Output: docs/ML_Term_Presentation.pptx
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
OUT = ROOT / "docs" / "Audelle_ML_Final_Presentation.pptx"

CREAM = RGBColor(0xFD, 0xFC, 0xFA)
MAROON = RGBColor(0x8C, 0x1D, 0x40)
DARK = RGBColor(0x2B, 0x2F, 0x36)
GREY = RGBColor(0x52, 0x55, 0x5A)
LGREY = RGBColor(0x8A, 0x8F, 0x99)
CARD = RGBColor(0xF3, 0xF1, 0xEC)
BAND = RGBColor(0xF6, 0xE9, 0xEE)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Segoe UI"
TOTAL = 23

NAME1 = "Aditi Singhal"
ROLL1 = "BL.SC.U4CSE24002"
NAME2 = "Lohitaksha Patary"
ROLL2 = "BL.SC.U4CSE24025"


def new_slide(prs, kicker, title, takeaway=None):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = CREAM
    if kicker:
        kb = s.shapes.add_textbox(Inches(0.6), Inches(0.3), Inches(9.5), Inches(0.32))
        r = kb.text_frame.paragraphs[0].add_run()
        r.text = kicker.upper()
        r.font.name = FONT
        r.font.size = Pt(12)
        r.font.bold = True
        r.font.color.rgb = MAROON
    tb = s.shapes.add_textbox(Inches(0.6), Inches(0.6), Inches(12.15), Inches(0.75))
    tf = tb.text_frame
    tf.word_wrap = True
    r = tf.paragraphs[0].add_run()
    r.text = title
    r.font.name = FONT
    r.font.size = Pt(32)
    r.font.bold = True
    r.font.color.rgb = MAROON
    if takeaway:
        band = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(6.25), Inches(12.15), Inches(0.75))
        band.fill.solid()
        band.fill.fore_color.rgb = BAND
        band.line.fill.background()
        tf2 = band.text_frame
        tf2.word_wrap = True
        tf2.margin_left = Inches(0.18)
        tf2.margin_top = Inches(0.05)
        p = tf2.paragraphs[0]
        r = p.add_run()
        r.text = takeaway
        r.font.name = FONT
        r.font.size = Pt(13.5)
        r.font.color.rgb = DARK
    return s


def footer(s, n):
    b = s.shapes.add_textbox(Inches(0.6), Inches(7.1), Inches(6.5), Inches(0.28))
    r = b.text_frame.paragraphs[0].add_run()
    r.text = "23CSE301 \u00b7 Audelle ML \u2014 Fix My Recording"
    r.font.name = FONT
    r.font.size = Pt(9.5)
    r.font.color.rgb = LGREY
    b2 = s.shapes.add_textbox(Inches(11.6), Inches(7.1), Inches(1.15), Inches(0.28))
    p = b2.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    r2 = p.add_run()
    r2.text = f"{n} / {TOTAL}"
    r2.font.name = FONT
    r2.font.size = Pt(9.5)
    r2.font.color.rgb = LGREY


def bullets(s, x, y, w, h, items, size=16):
    box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(7)
        r = p.add_run()
        r.text = "\u2022 " + item
        r.font.name = FONT
        r.font.size = Pt(size)
        r.font.color.rgb = DARK


def card(s, x, y, w, h, title, lines, size=13.5, fill=CARD):
    shp = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    shp.line.fill.background()
    tf = shp.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.16)
    tf.margin_right = Inches(0.16)
    tf.margin_top = Inches(0.1)
    p0 = tf.paragraphs[0]
    r0 = p0.add_run()
    r0.text = title
    r0.font.name = FONT
    r0.font.size = Pt(size + 2)
    r0.font.bold = True
    r0.font.color.rgb = MAROON
    p0.space_after = Pt(3)
    for line in lines:
        p = tf.add_paragraph()
        p.space_after = Pt(3)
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


def table(s, x, y, w, h, data, col_w=None, size=13):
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
            cell.margin_left = Inches(0.06)
            cell.margin_right = Inches(0.06)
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
    tb = s.shapes.add_textbox(Inches(0.7), Inches(0.95), Inches(11.9), Inches(1.9))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = "Audelle \u2014 Fix My Recording"
    r.font.name = FONT
    r.font.size = Pt(40)
    r.font.bold = True
    r.font.color.rgb = MAROON
    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    r2 = p2.add_run()
    r2.text = "Four small neural models that measure, explain and repair damaged speech"
    r2.font.name = FONT
    r2.font.size = Pt(18)
    r2.font.color.rgb = GREY

    tb2 = s.shapes.add_textbox(Inches(0.7), Inches(3.05), Inches(11.9), Inches(0.4))
    p = tb2.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    rr = p.add_run()
    rr.text = "23CSE301 \u00b7 Term project \u00b7 Final presentation"
    rr.font.name = FONT
    rr.font.size = Pt(14)
    rr.font.color.rgb = GREY

    table(s, 1.6, 3.7, 10.1, 1.35, [
        ["Author", "Roll number"],
        [NAME1, ROLL1],
        [NAME2, ROLL2],
    ], col_w=[5.6, 4.5], size=13)

    tb3 = s.shapes.add_textbox(Inches(1.6), Inches(5.35), Inches(10.1), Inches(0.5))
    p = tb3.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    rr = p.add_run()
    rr.text = "Dept. of CSE, Amrita School of Computing, Bengaluru \u00b7 Amrita Vishwa Vidyapeetham"
    rr.font.name = FONT
    rr.font.size = Pt(12)
    rr.font.color.rgb = DARK

    stats = [("11,572", "labelled clips"), ("28 + 2", "speakers"), ("154,978", "diagnoser weights")]
    x = 1.3
    for big, small in stats:
        card(s, x, 5.95, 3.5, 1.0, big, [small], size=11)
        x += 3.63
    footer(s, n)

    # 2 — problem
    n += 1
    s = new_slide(prs, "Problem", "What goes wrong with a phone recording",
                  "A fixed DSP rule fixes the same way every time; a learned model can measure the damage first and repair only what is actually wrong.")
    card(s, 0.6, 1.5, 6.0, 2.7, "Two kinds of damage",
         ["Noise \u2014 steady unwanted sound on top of the voice: a fan, traffic, a busy room. The voice is still there, just buried.",
          "Clipping \u2014 the loudest peaks are sliced flat because the file ran out of room. The missing peak is gone for good."])
    card(s, 6.95, 1.5, 5.8, 2.7, "Why it matters",
         ["A fixed DSP repair applies one rule to every recording, loud or quiet.",
          "It cannot say how noisy or how clipped a file is \u2014 so it cannot choose a gentle or a strong repair, or warn the user."])
    card(s, 0.6, 4.45, 12.15, 1.55, "What we build",
         ["From one recording: measure the noise level (SNR = voice versus background, in dB) and the clipped share, then repair it and report both numbers to the user."])
    footer(s, n)

    # 3 — literature (paper → result → gap → what we did)
    n += 1
    s = new_slide(prs, "Background", "Literature review and research gaps",
                  "Each row is a real paper and the gap we took from it — measure first, then repair, with exact labels, on a CPU.")
    table(s, 0.35, 1.5, 12.65, 4.3, [
        ["Ref.", "Paper (year)", "What they did", "Result", "Gap we found → what we did"],
        ["[1]", "Boll (1979)", "Spectral subtraction: estimate the noise from silence, then subtract it.", "Fast, no training.", "Needs silence and cannot measure clipping → we regress SNR from the whole clip."],
        ["[3]", "Ephraim & Malah (1984)", "Statistical MMSE amplitude estimator.", "Strong DSP baseline.", "Denoise only → we add a clipped-fraction head."],
        ["[4]", "Xu et al. (2014)", "DNN regression on log-power spectra.", "Big gain over DSP.", "Regression only, no measurement → our diagnoser writes real values."],
        ["[5]", "Park & Lee (2017)", "U-Net predicts a cell-wise keep-mask.", "Strong denoising.", "A mask cannot restore clip phase → our declipper edits the waveform."],
        ["[7][8]", "Valentini-Botinhao (2016); Thiemann (2013)", "VoiceBank-DEMAND benchmark: four fixed SNRs, bundled noisy files.", "Standard benchmark.", "Fixed levels, hidden damage → we mix continuous SNR 0–30 dB with exact labels."],
        ["[9]", "Kitic et al. (2015)", "A-SPADE sparse declipping.", "Good at full-scale clipping.", "Only flat-tops at 1.0 → we test realistic 15–90% clipping."],
    ], col_w=[0.8, 2.6, 3.55, 1.6, 4.1], size=10)
    note = s.shapes.add_textbox(Inches(0.35), Inches(5.95), Inches(12.6), Inches(0.3))
    nr = note.text_frame.paragraphs[0].add_run()
    nr.text = "— = not reported in our setting. Full citations in the report (11 references); every row names the gap we found and what we built to close it."
    nr.font.name = FONT
    nr.font.size = Pt(10)
    nr.font.color.rgb = GREY
    footer(s, n)

    # 4 — dataset sources
    n += 1
    s = new_slide(prs, "Data \u00b7 Sources", "Two public datasets, combined into one",
                  "Clean speech gives the correct answer; noise gives realistic damage. Mixing them lets us control the exact SNR and clipping, so every label is exact.")
    table(s, 0.5, 1.5, 12.3, 2.2, [
        ["Part", "Source", "What we used"],
        ["Clean speech", "VoiceBank-DEMAND \u2014 Univ. of Edinburgh DataShare, record 10283/2791 (Valentini-Botinhao 2016)", "clean utterances at 16 kHz; 28 speakers + p232, p257"],
        ["Noise", "DEMAND \u2014 Zenodo record 1227121 (Thiemann 2013)", "16 real noise recordings at 16 kHz (hallway, living room, office, park, \u2026)"],
    ], col_w=[1.6, 6.6, 4.1], size=11)
    bullets(s, 0.6, 3.95, 12.15, 2.0, [
        "The 16 kHz VoiceBank files come from the public HuggingFace mirror JacobLinCool/VoiceBank-DEMAND-16k; the DEMAND zips come straight from Zenodo \u2014 all fetched by scripts/download_data.py.",
        "We deliberately did not use the pre-mixed \u201cnoisy\u201d VoiceBank files: they fix only four noise levels and hide how the damage was made.",
    ], size=14)
    footer(s, n)

    # 5 — construction
    n += 1
    s = new_slide(prs, "Data \u00b7 Construction", "How the 11,572 labelled clips were made",
                  "Because we apply the damage ourselves, the true SNR and the true clipped fraction are known exactly \u2014 no hand labelling and no guesswork.")
    bullets(s, 0.6, 1.5, 7.6, 3.1, [
        "1.  Take one clean VoiceBank sentence.",
        "2.  Add one DEMAND noise recording at a random SNR between 0 and 30 dB.",
        "3.  Normalise the peak to 0.6\u20131.0, then hard-clip at 15\u201390% of the peak.",
        "4.  Store the true SNR and the true clipped fraction as the labels.",
    ], size=14)
    card(s, 8.35, 1.5, 4.4, 3.1, "The splits",
         ["Train 9,988 \u00b7 Val 1,584 \u00b7 Test 824.",
          "Split by speaker, never by utterance, so a voice is never in two places.",
          "Test speakers p232 and p257 appear nowhere in training."])
    table(s, 0.5, 4.85, 12.3, 1.15, [
        ["Property", "Value"],
        ["Clips / speakers / noise", "11,572  \u00b7  28  \u00b7  16"],
        ["Clipped clips", "80.2%  (mean 3.1%, max 46.9%)   \u00b7  SNR 0\u201330 dB (mean 15.0)"],
    ], col_w=[3.2, 9.1], size=11.5)
    footer(s, n)

    # 6 — preprocessing
    n += 1
    s = new_slide(prs, "Data \u00b7 Preprocessing", "Turning sound into a picture the model can read",
                  "The model never sees the raw waveform. It reads a log-mel picture of sound \u2014 time on one side, pitch on the other, brightness = loudness \u2014 which is why training is fast on a CPU.")
    steps = [("1", "Load", "any WAV, FLAC or OGG file"), ("2", "16 kHz mono", "standard speech rate"),
             ("3", "Frame", "512 samples (32 ms), hop 160"), ("4", "Mel filterbank", "64 bands, spaced like hearing"),
             ("5", "Log + scale", "compress the range")]
    x = 0.6
    for num, t, d in steps:
        card(s, x, 1.5, 2.35, 1.85, f"{num} \u00b7 {t}", [d], size=10)
        x += 2.46
    figure(s, "fig_eda_histograms.png", 1.3, 3.55, 10.7, 2.55)
    footer(s, n)

    # 7 — system flow
    n += 1
    s = new_slide(prs, "System", "Four models, one flow",
                  "The diagnoser measures, the router chooses, and the denoiser and declipper repair \u2014 each model does one job and is checked against its own baseline.")
    figure(s, "fig_project_flow.png", 1.0, 1.45, 11.3, 4.6)
    footer(s, n)

    # 8 — diagnoser architecture
    n += 1
    s = new_slide(prs, "Model 1 \u00b7 Diagnoser", "A small CNN that reads the picture",
                  "Under 155k weights and 615 KB \u2014 it trains on a laptop CPU in minutes, yet beats the DSP estimate by more than 2\u00d7 on unseen speakers.")
    figure(s, "fig_diagnoser_flow.png", 0.8, 1.45, 8.0, 4.6)
    card(s, 9.15, 1.45, 3.6, 2.1, "The network",
         ["3 conv blocks (16/32/64) + 4\u00d74 pool + 128-dense.",
          "154,978 parameters \u00b7 615 KB."], size=12)
    card(s, 9.15, 3.75, 3.6, 2.3, "Two heads",
         ["SNR (dB): voice vs background.",
          "Clipped %: share flattened.",
          "Loss = L1(SNR/30) + L1(clip)."], size=12)
    footer(s, n)

    # 9 — how it decides
    n += 1
    s = new_slide(prs, "Model 1 \u00b7 How it decides", "One forward pass, in plain words",
                  "The two numbers are regressed directly, so they are real values \u2014 for example 8.3 dB and 4.1% \u2014 not just \u201cnoisy / not noisy\u201d labels.")
    bullets(s, 0.6, 1.5, 12.15, 2.3, [
        "Input: the 64 \u00d7 time picture, standardised per clip so loud and quiet files are treated the same.",
        "The conv stack finds patterns \u2014 hiss, flat peaks, voice energy \u2014 and the dense layer combines them.",
        "Each head writes one number; there is no thresholding and no rule book.",
    ], size=14)
    card(s, 0.6, 4.0, 6.0, 2.0, "Why two heads share one trunk",
         ["Noise and clipping are both properties of the same waveform, so one fingerprint answers both \u2014 cheaper and less prone to overfitting."])
    card(s, 6.95, 4.0, 5.8, 2.0, "Worked example",
         ["A clip truly at 10 dB / 3% clipped \u2192 the model says 8.5 dB / 4.2% \u2014 1.5 dB and 0.8 points off."])
    footer(s, n)

    # 10 — models 2-4
    n += 1
    s = new_slide(prs, "Models 2\u20134", "Denoiser, declipper and router \u2014 in plain words",
                  "\u201cDeclipper\u201d just means it rebuilds the flattened peaks; the router is a short list of yes/no questions that picks which repair to run.")
    table(s, 0.5, 1.5, 12.3, 3.4, [
        ["Model", "Plain-English job", "How it works", "Result"],
        ["2 \u00b7 Denoiser", "remove steady background noise", "a U-Net predicts a keep-mask for every time-frequency cell", "+7.69 dB SI-SDR"],
        ["3 \u00b7 Declipper", "rebuild the flattened peaks", "a Wave-U-Net edits the raw waveform samples directly", "+1.83 dB SI-SDR"],
        ["4 \u00b7 Router", "choose which repair to apply", "a depth-3 decision tree on (SNR, clipped %)", "38.8% oracle agreement"],
    ], col_w=[1.8, 3.4, 5.2, 2.0], size=11)
    card(s, 0.6, 5.05, 6.0, 1.1, "Why the first declipper failed",
         ["A magnitude mask cannot restore phase, so it scored \u22120.10 dB."], size=11.5)
    card(s, 6.95, 5.05, 5.8, 1.1, "Why the router is weak",
         ["When the declipper adds little, \u201cdenoise\u201d and \u201cboth\u201d sound alike."], size=11.5)
    footer(s, n)

    # 11 — repair curves
    n += 1
    s = new_slide(prs, "Models 2\u20134 \u00b7 Curves", "How the repair models learned",
                  "Validation is on speakers the model never heard, so these curves show real improvement, not memorisation \u2014 the declipper only climbs once the loss is right.")
    figure(s, "fig_training_histories.png", 0.8, 1.45, 8.4, 4.6)
    bullets(s, 9.4, 1.5, 3.35, 4.5, [
        "Denoiser climbs to about +7.7 dB and settles.",
        "Declipper stays near 0 with an L1 loss, then climbs with an SI-SDR loss.",
        "Curves are validation, not training \u2014 honest by construction.",
    ], size=13)
    footer(s, n)

    # 12 — training
    n += 1
    s = new_slide(prs, "Training", "How we trained it, without the maths",
                  "Everything trains on a CPU in minutes: small models, a small but well-built dataset, and early stopping on a speaker-disjoint validation split.")
    cards = [
        ("Data", ["11,572 clips, 16 kHz, 1 s crops, a new random SNR every epoch."]),
        ("Objective", ["Adam; L1 on SNR and on clipped fraction; 25 epochs; ~13 s per epoch."]),
        ("Guardrails", ["4 CPU threads, gradient clipping, best checkpoint picked on validation."]),
        ("Split", ["Speaker-disjoint \u2014 test voices are never seen while training."]),
    ]
    x = 0.6
    for t, lines in cards:
        card(s, x, 1.5, 2.95, 2.1, t, lines, size=11)
        x += 3.07
    figure(s, "fig_learning_curve.png", 1.6, 3.9, 10.1, 2.2)
    footer(s, n)

    # 13 — metrics
    n += 1
    s = new_slide(prs, "Metrics", "The metrics, in plain words",
                  "A metric without its baseline is not a result \u2014 so every number on the next slides is shown next to the DSP, mean-predictor or noisy-input baseline.")
    table(s, 0.5, 1.5, 12.3, 4.2, [
        ["Metric", "What it means", "Better"],
        ["MAE SNR (dB)", "average error of the predicted noise level", "lower"],
        ["SNR correlation", "how closely predictions track the truth (0\u20131)", "higher"],
        ["Clipped-fraction error", "average error of the predicted clipped share", "lower"],
        ["SI-SDR", "how much of the output is the wanted sound, not the error", "higher"],
        ["Clip F1", "balance of precision and recall for \u201cis this clipped?\u201d", "higher"],
        ["Oracle agreement", "how often the router picks the best pipeline", "higher"],
    ], col_w=[3.0, 7.5, 1.8], size=12)
    footer(s, n)

    # 14 — main results
    n += 1
    s = new_slide(prs, "Results", "Main result on unseen speakers",
                  "On speakers it has never heard, the model\u2019s noise estimate is less than half as far off as the DSP\u2019s \u2014 2.09 vs 4.91 dB.")
    table(s, 0.5, 1.5, 7.5, 3.4, [
        ["824 clips, 2 unseen speakers", "Ours", "DSP", "Better?"],
        ["SNR error (MAE, dB)", "2.09", "4.91", "2.3\u00d7 lower"],
        ["SNR correlation", "0.945", "0.865", "yes"],
        ["Clipped-fraction error", "0.0120", "none", "new"],
        ["Clip detection F1", "0.896", "0.000", "different"],
    ], col_w=[3.1, 1.4, 1.4, 1.6], size=11)
    figure(s, "fig_deck_result.png", 8.3, 1.45, 4.4, 3.4)
    card(s, 0.6, 5.1, 12.15, 1.0, "Careful reading",
         ["The F1 row is a definition, not a win \u2014 the shipped detector only looks for full-scale flat-tops."], size=11.5)
    footer(s, n)

    # 15 — fit
    n += 1
    s = new_slide(prs, "Results \u00b7 Fit", "Is it overfitting? Seen vs unseen",
                  "A small seen-vs-unseen gap (+0.38 dB) means the model learned the damage, not the speakers \u2014 the usual sign of a healthy fit.")
    figure(s, "fig_seen_unseen.png", 0.8, 1.45, 7.6, 4.6)
    card(s, 8.9, 1.45, 3.85, 2.1, "The gap",
         ["Seen 1.95 dB, unseen 2.32 dB \u2014 only +0.38 dB apart."], size=12)
    card(s, 8.9, 3.75, 3.85, 2.3, "How to read it",
         ["Over-fit \u2192 training far better than validation.",
          "Under-fit \u2192 both high.",
          "We sit between: both low, gap small."], size=12)
    footer(s, n)

    # 16 — separability
    n += 1
    s = new_slide(prs, "Analysis \u00b7 Separability", "Can the features tell clips apart?",
                  "Clipping barely separates in two dimensions, which is exactly why a CNN is needed; SNR separates better, and t-SNE shows the same clusters.")
    figure(s, "fig_separability_2dpca.png", 0.7, 1.45, 6.3, 4.4)
    figure(s, "analysis_tsne_clip.png", 7.1, 1.45, 5.6, 4.4)
    footer(s, n)

    # 17 — dimensionality
    n += 1
    s = new_slide(prs, "Analysis \u00b7 Dimensionality", "PCA: how much information the picture carries",
                  "Eight thousand raw values per clip, but even 50 components leave a third unexplained \u2014 so we let the CNN find the structure instead of hand-picking features.")
    figure(s, "fig_pca_scree.png", 0.8, 1.45, 7.8, 4.6)
    bullets(s, 8.9, 1.5, 3.85, 4.5, [
        "8,768 raw values per clip.",
        "Component 1 explains 9.5%; the top two 14.2%.",
        "Even 50 components leave ~33% unexplained.",
    ], size=13)
    footer(s, n)

    # 18 — correlation
    n += 1
    s = new_slide(prs, "Analysis \u00b7 Correlation", "What the hand features tell us",
                  "Hand-made features carry signal but not enough on their own \u2014 for example louder peaks mean more clipping (\u22120.60), which the CNN exploits along with much more.")
    figure(s, "fig_correlation_heatmap.png", 0.8, 1.45, 7.8, 4.6)
    bullets(s, 8.9, 1.5, 3.85, 4.5, [
        "peak \u2194 clipped fraction: \u22120.60 (louder peaks clip more).",
        "crest \u2194 clipped: \u22120.55; RMS \u2194 SNR: \u22120.33.",
        "zero-crossing \u2194 centroid: +0.56.",
    ], size=13)
    footer(s, n)

    # 19 — explainability
    n += 1
    s = new_slide(prs, "Analysis \u00b7 Explainability", "Which parts of the sound drive the answer",
                  "The model listens to low-frequency voice energy spread over time \u2014 not one band and not the file\u2019s loudness \u2014 and LIME and SHAP agree with this saliency map.")
    figure(s, "fig_explainability.png", 0.6, 1.45, 8.4, 4.55)
    bullets(s, 9.2, 1.5, 3.55, 4.5, [
        "Saliency is the slope of the SNR output at each cell; bright cells pushed the answer.",
        "Attention sits on low-frequency speech energy (mel 1, 4, 5) spread over time.",
        "LIME and SHAP point at the same cells \u2014 a cross-check, not a replacement.",
    ], size=13)
    footer(s, n)

    # 20 — demo
    n += 1
    s = new_slide(prs, "Demo", "Live demo: one recording in, two readings and clean audio out",
                  "The page runs from the saved checkpoints \u2014 nothing trains live \u2014 so it starts instantly and gives the same numbers the report reports.")
    figure(s, "fig_app_top.png", 0.7, 1.45, 7.6, 4.5)
    bullets(s, 8.7, 1.5, 4.05, 4.5, [
        "Upload or record, then press \u201cFix my recording\u201d.",
        "Shows SNR, clipped % and a cleaned WAV.",
        "Example: \u22123.2 dB \u2192 5.4 dB SNR; clipped 11.3% \u2192 2.2%.",
    ], size=13)
    footer(s, n)

    # 21 — conclusion
    n += 1
    s = new_slide(prs, "Conclusion", "What worked, what did not",
                  "Two models work well, one is a small real gain, one is weak \u2014 and we report it that way, because an honest benchmark is the point of the project.")
    card(s, 0.6, 1.5, 6.0, 2.9, "Worked",
         ["Diagnoser: 2.09 dB SNR error, 0.945 correlation.",
          "Denoiser: +7.69 dB SI-SDR.",
          "Declipper: +1.83 dB once the loss was right."])
    card(s, 6.95, 1.5, 5.8, 2.9, "Weak or failed",
         ["Magnitude-mask declipper failed (\u22120.10 dB).",
          "Router only 38.8% \u2014 because the declipper adds little."])
    card(s, 0.6, 4.7, 12.15, 1.3, "Future work",
         ["GPU training for larger models, real phone recordings, dereverberation, and a learned repair order."])
    footer(s, n)

    # 22 — deliverables
    n += 1
    s = new_slide(prs, "Deliverables", "What we hand in",
                  "The report, this deck, the full code and a one-page demo \u2014 all reproducible from the scripts with a documented test gate.")
    table(s, 0.5, 1.5, 12.3, 3.2, [
        ["Item", "Where"],
        ["IEEE report", "docs/ML_Term_Report_IEEE_fixed.pdf (9 pages, Times New Roman)"],
        ["Deck", "docs/ML_Term_Presentation.pptx (this file, 23 slides)"],
        ["Code", "ml-project/scripts \u2014 data, training, evaluation, analysis, explainability"],
        ["Demo", "ml-project/project \u2014 python app.py \u2192 http://127.0.0.1:7860"],
    ], col_w=[2.2, 10.1], size=12)
    footer(s, n)

    # 23 — references
    n += 1
    s = new_slide(prs, "References", "Thank you \u00b7 Questions?",
                  "Full citations for every method and dataset used, so the benchmark can be reproduced and checked.")
    bullets(s, 0.6, 1.5, 12.15, 4.6, [
        "[1] Boll, spectral subtraction, IEEE TASSP 1979.  [2] Lim & Oppenheim, Proc. IEEE 1979.",
        "[3] Ephraim & Malah, MMSE short-time spectral amplitude, 1984.",
        "[4] Xu et al., DNN regression for speech enhancement, 2014.",
        "[5] Park & Lee, U-Net mask, Interspeech 2017.  [6] Pascual et al., SEGAN, 2017.",
        "[7] Valentini-Botinhao et al., VoiceBank-DEMAND, 2016.  [8] Thiemann et al., DEMAND, 2013.",
        "[9] Kitic et al., A-SPADE declipping, 2015.  [10] Ribeiro et al., LIME, 2016.  [11] Lundberg & Lee, SHAP, 2017.",
    ], size=13)
    footer(s, n)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT))
    print(f"saved {OUT} ({len(prs.slides._sldIdLst)} slides)")


if __name__ == "__main__":
    main()
