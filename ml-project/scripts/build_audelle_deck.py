#!/usr/bin/env python3
"""Build the Audelle ML final-presentation deck from the 23CSE301 template.

Reproduces the template's design (Inter, Amrita maroon #8C1D40, component badges,
cream callout box, footer + page numbers) and fills it with the ML project:
diagnoser, denoiser, declipper, router — with real figures and numbers.

    python scripts/build_audelle_deck.py

Output: docs/Audelle_ML_Final_Presentation.pptx
"""

from __future__ import annotations

import os
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "docs" / "assets" / "template.pptx"
LOGO = ROOT / "docs" / "assets" / "amrita_logo.png"
FIG = ROOT / "outputs" / "figures"
OUT = ROOT / "docs" / "Audelle_ML_Final_Presentation.pptx"

MAROON = RGBColor(0x8C, 0x1D, 0x40)
CHARCOAL = RGBColor(0x2B, 0x2F, 0x36)
GRAY = RGBColor(0x60, 0x62, 0x67)
LIGHTGRAY = RGBColor(0x8A, 0x8F, 0x99)
CREAM = RGBColor(0xFF, 0xF4, 0xD6)
LIGHT = RGBColor(0xE8, 0xE8, 0xE6)
OFFWHITE = RGBColor(0xFD, 0xFC, 0xFA)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Inter"

AUTHOR1 = ("Lohitaksha Patary", "BL.SC.U4CSE24025")
AUTHOR2 = ("Aditi Singhal", "BL.SC.U4CSE24002")


def wipe_slides(prs):
    sld = prs.slides._sldIdLst
    for sid in list(sld):
        prs.part.drop_rel(sid.rId)
        sld.remove(sid)


def add_slide(prs, layout_idx=1):
    s = prs.slides.add_slide(prs.slide_layouts[layout_idx])
    for ph in list(s.placeholders):
        try:
            if ph.placeholder_format.idx != 0:  # keep title (idx 0)
                ph._element.getparent().remove(ph._element)
        except Exception:
            pass
    return s


def set_title(s, text):
    t = s.shapes.title
    t.left, t.top, t.width, t.height = Inches(0.89), Inches(0.66), Inches(11.9), Inches(0.5)
    tf = t.text_frame
    tf.clear()
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = text
    r.font.name = FONT
    r.font.size = Pt(25)
    r.font.bold = True
    r.font.color.rgb = MAROON


def badge(s, label):
    return  # component badges removed from every slide (per request)
    shp = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(11.0), Inches(0.34), Inches(1.62), Inches(0.3))
    shp.fill.solid()
    shp.fill.fore_color.rgb = LIGHT
    shp.line.fill.background()
    tf = shp.text_frame
    tf.clear()
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    r.font.name = FONT
    r.font.size = Pt(10.5)
    r.font.bold = True
    r.font.color.rgb = MAROON


def footer(s, n, total):
    b = s.shapes.add_textbox(Inches(0.89), Inches(6.95), Inches(4.5), Inches(0.3))
    r = b.text_frame.paragraphs[0].add_run()
    r.text = "23CSE301 · Audelle ML — Fix My Recording"
    r.font.name = FONT
    r.font.size = Pt(10)
    r.font.color.rgb = LIGHTGRAY
    b2 = s.shapes.add_textbox(Inches(11.4), Inches(6.95), Inches(1.1), Inches(0.3))
    p2 = b2.text_frame.paragraphs[0]
    p2.alignment = PP_ALIGN.RIGHT
    r2 = p2.add_run()
    r2.text = f"{n} / {total}"
    r2.font.name = FONT
    r2.font.size = Pt(10)
    r2.font.color.rgb = LIGHTGRAY


def bullets(s, x, y, w, h, items, size=13, color=CHARCOAL):
    box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.05)
    for i, item in enumerate(items):
        text, level = item if isinstance(item, tuple) else (item, 0)
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.level = 0
        p.space_after = Pt(5)
        r = p.add_run()
        r.text = ("• " if level == 0 else "    – ") + text
        r.font.name = FONT
        r.font.size = Pt(size if level == 0 else size - 1)
        r.font.bold = level == 0
        r.font.color.rgb = color if level == 0 else GRAY
    return box


def callout(s, lines, y=4.55, h=1.28):
    shp = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.89), Inches(y), Inches(11.56), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = CREAM
    shp.line.fill.background()
    tf = shp.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.22)
    tf.margin_top = Inches(0.1)
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(3)
        r = p.add_run()
        r.text = line
        r.font.name = FONT
        r.font.size = Pt(12.5)
        r.font.color.rgb = CHARCOAL
        if i == 0:
            r.font.bold = True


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


def table(s, x, y, w, h, data, col_w=None, size=11):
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
                    run.font.color.rgb = WHITE if r == 0 else CHARCOAL
            cell.fill.solid()
            cell.fill.fore_color.rgb = MAROON if r == 0 else (OFFWHITE if r % 2 else LIGHT)
    return gt


def main():
    prs = Presentation(str(TEMPLATE))
    wipe_slides(prs)
    total = 21
    n = 0

    # ---------------- Slide 0: title ----------------
    s = prs.slides.add_slide(prs.slide_layouts[0])
    s.shapes.add_picture(str(LOGO), Inches(4.72), Inches(0.45), Inches(3.89), Inches(1.08))
    tb = s.shapes.add_textbox(Inches(0.8), Inches(1.7), Inches(11.7), Inches(1.5))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = "Fix My Recording: Lightweight Neural Models that Diagnose, Denoise and Declip Damaged Speech"
    r.font.name = FONT
    r.font.size = Pt(29)
    r.font.bold = True
    r.font.color.rgb = MAROON

    tb2 = s.shapes.add_textbox(Inches(0.8), Inches(3.3), Inches(11.7), Inches(0.35))
    p = tb2.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = "23CSE301 · Term project · Final presentation"
    r.font.name = FONT
    r.font.size = Pt(15)
    r.font.color.rgb = GRAY

    # authors table
    table(
        s, 1.2, 3.9, 5.9, 1.1,
        [["Author", "Roll number"], [AUTHOR1[0], AUTHOR1[1]], [AUTHOR2[0], AUTHOR2[1]]],
        col_w=[3.5, 2.4], size=12,
    )

    info = s.shapes.add_textbox(Inches(7.3), Inches(3.9), Inches(5.3), Inches(1.9))
    tfi = info.text_frame
    tfi.word_wrap = True
    for i, line in enumerate([
        "Subject code: 23CSE301",
        "Team ID: Audelle",
        "Dept. of CSE, Amrita School of Computing, Bengaluru",
        "Amrita Vishwa Vidyapeetham, India",
    ]):
        pp = tfi.paragraphs[0] if i == 0 else tfi.add_paragraph()
        pp.space_after = Pt(4)
        rr = pp.add_run()
        rr.text = line
        rr.font.name = FONT
        rr.font.size = Pt(13)
        rr.font.bold = True
        rr.font.color.rgb = CHARCOAL

    # ---------------- Slide 1: C1 problem ----------------
    n += 1
    s = add_slide(prs)
    set_title(s, "Problem, background and motivation")
    badge(s, "Component 1")
    bullets(s, 0.89, 1.35, 5.9, 2.8, [
        "Phone and laptop recordings arrive damaged: steady noise and hard clipping.",
        "Clipping flattens the loudest peaks (the ADC ran out of range); noise adds a constant hiss.",
        "A fixed DSP repair cannot say how much damage exists, so it cannot warn or choose.",
        "Goal: small models, trained from scratch, that measure and repair the damage.",
    ], size=12.5)
    callout(s, [
        "Problem statement: given a damaged voice recording, predict the noise and clipped fraction, then apply the right repair.",
        "Objectives: train a diagnoser, a denoiser, a declipper and a router; evaluate each against an explicit baseline.",
    ])
    footer(s, n, total)

    # ---------------- Slide 2: C2 literature ----------------
    n += 1
    s = add_slide(prs)
    set_title(s, "Literature review and research gaps")
    badge(s, "Component 2")
    bullets(s, 0.89, 1.3, 11.5, 3.1, [
        "Classical enhancement: spectral subtraction (Boll 1979), Wiener (Lim & Oppenheim 1979), MMSE (Ephraim & Malah 1984).",
        "Neural enhancement: DNN regression (Xu 2014), U-Net masks (Park & Lee 2017), SEGAN (Pascual 2017).",
        "Benchmarks: VoiceBank-DEMAND (Valentini-Botinhao 2016), DEMAND noise (Thiemann 2013).",
        "Declipping: cubic-spline interpolation; sparse methods (A-SPADE, Kitic 2015); DNN declippers.",
        "Explainability: LIME (Ribeiro 2016), SHAP (Lundberg 2017).",
        "Gap: few small, CPU-trainable models with exact labels and an honest, reproducible benchmark.",
    ], size=12)
    footer(s, n, total)

    # ---------------- Slide 3: C3 dataset ----------------
    n += 1
    s = add_slide(prs)
    set_title(s, "Dataset: VoiceBank-DEMAND + DEMAND noise")
    badge(s, "Component 3")
    table(s, 0.89, 1.3, 5.6, 2.2, [
        ["Item", "Value"],
        ["Train utterances", "11,572 (28 speakers)"],
        ["Test utterances", "824 (2 unseen speakers)"],
        ["Rate", "48 kHz → 16 kHz"],
        ["License", "CC BY 4.0"],
    ], col_w=[2.8, 2.8], size=11)
    bullets(s, 6.8, 1.3, 5.7, 2.9, [
        "We build the damage ourselves: mix DEMAND noise at continuous SNR (0–30 dB), then hard-clip at random levels.",
        "Because we applied the damage, the SNR and clipped % are exact labels.",
        "Speaker-disjoint split: 9,988 train / 1,584 val / 824 test.",
        "SHA-256 + CRC recorded in data_provenance.md.",
    ], size=12)
    footer(s, n, total)

    # ---------------- Slide 4: C3 dataset sources ----------------
    n += 1
    s = add_slide(prs)
    set_title(s, "Dataset sources — and how the 11,572 clips were made")
    badge(s, "Component 3")
    table(s, 0.6, 1.28, 12.1, 1.55, [
        ["Part", "Source", "What we used"],
        ["Clean speech", "VoiceBank-DEMAND — Univ. of Edinburgh DataShare, record 10283/2791 (Valentini-Botinhao et al., 2016)", "VoiceBank clean utterances, 16 kHz; 28 speakers + unseen test p232, p257"],
        ["Noise", "DEMAND environmental noise — Zenodo record 1227121 (Thiemann et al., 2013)", "16 noise recordings, 16 kHz (OHALLWAY, DLIVING, OMEETING, NPARK, …)"],
    ], col_w=[1.7, 6.2, 4.2], size=10)
    bullets(s, 0.89, 3.05, 11.56, 2.0, [
        "We COMBINED two public sources into one training set: clean VoiceBank speech + DEMAND environmental noise — fetched by scripts/download_data.py (16 kHz via the HuggingFace mirror, DEMAND from Zenodo).",
        "Each clip = one clean sentence + one DEMAND noise mixed at a random SNR 0–30 dB, then normalised and hard-clipped at a random threshold.",
        "Because we apply the damage, the true SNR and clipped fraction are exact (no hand labelling). Speaker-disjoint: 9,988 train / 1,584 val; p232 + p257 = 824 test.",
        "Raw audio is not shipped (size + licensing); models, metrics and build scripts are in the repo. Cited as refs [7] and [8].",
    ], size=11)
    footer(s, n, total)

    # ---------------- Slide 5: C3 EDA ----------------
    n += 1
    s = add_slide(prs)
    set_title(s, "Data exploration and preprocessing")
    badge(s, "Component 3")
    figure(s, "fig_eda_histograms.png", 0.89, 1.25, 7.6, 3.15)
    bullets(s, 8.7, 1.3, 3.8, 3.0, [
        "SNR uniform 0–30 dB (mean 15.0).",
        "Clipped fraction heavy-tailed (mean 3.1%).",
        "Durations 1.1–15.1 s.",
        "Leakage check: PASS — no speaker in two splits.",
        "DC offset ≈ 0.",
    ], size=11)
    footer(s, n, total)

    # ---------------- Slide 5: C4 methodology ----------------
    n += 1
    s = add_slide(prs)
    set_title(s, "Methodology: four small models from scratch")
    badge(s, "Component 4")
    figure(s, "fig_project_flow.png", 0.89, 1.2, 11.56, 3.2)
    bullets(s, 0.89, 4.55, 11.5, 1.4, [
        "Diagnoser (CNN) predicts SNR + clipped fraction; Denoiser (U-Net) removes noise;",
        "Declipper (Wave-U-Net) restores peaks; Router (decision tree) picks the repair chain.",
    ], size=12.5)
    footer(s, n, total)

    # ---------------- Slide 6: C4 diagnoser architecture ----------------
    n += 1
    s = add_slide(prs)
    set_title(s, "Diagnoser — a small CNN (154,978 parameters)")
    badge(s, "Component 4")
    figure(s, "fig_diagnoser_flow.png", 0.89, 1.2, 7.4, 3.3)
    bullets(s, 8.5, 1.3, 4.0, 3.3, [
        "Input: 64-band log-mel spectrogram.",
        "3 conv blocks + pooling + 2 regression heads.",
        "155k parameters, trained on CPU in ~8 min.",
        "Heads: SNR (dB) and clipped fraction.",
    ], size=12)
    footer(s, n, total)

    # ---------------- Slide 7: C4 metrics plain words ----------------
    n += 1
    s = add_slide(prs)
    set_title(s, "How we measure: the metrics in plain words")
    badge(s, "Component 4")
    table(s, 0.89, 1.3, 11.56, 2.9, [
        ["Metric", "What it means", "Better"],
        ["MAE SNR (dB)", "Average error of the predicted noise level", "lower"],
        ["MAE clipped", "Average error of the predicted clipped fraction", "lower"],
        ["Correlation", "How well predictions track the true SNR", "higher"],
        ["SI-SDR", "How much of the output is the wanted signal", "higher"],
        ["Oracle agreement", "How often the router picks the best pipeline", "higher"],
    ], col_w=[2.6, 7.0, 1.96], size=11.5)
    footer(s, n, total)

    # ---------------- Slide 8: C4 main results ----------------
    n += 1
    s = add_slide(prs)
    set_title(s, "Main results — four models vs their baselines")
    table(s, 0.45, 1.2, 8.4, 2.95, [
        ["Model", "Architecture (params)", "Result", "Baseline"],
        ["Diagnoser", "Small CNN (155k)", "2.09 dB SNR MAE", "4.91 dB (DSP)"],
        ["Denoiser", "U-Net mask (96k)", "+7.69 dB SI-SDR", "0 dB (input)"],
        ["Declipper", "Wave-U-Net (297k)", "+1.83 dB SI-SDR", "0 dB (input)"],
        ["Router", "Decision tree", "38.8% agree", "—"],
    ], col_w=[1.5, 2.7, 2.2, 2.0], size=10)
    figure(s, "fig_model_comparison.png", 9.0, 1.2, 3.6, 2.9)
    callout(s, [
        "Diagnoser and denoiser are strong; the declipper is a small real gain; the router is weak because the declipper adds little.",
    ], y=4.35, h=1.0)
    footer(s, n, total)

    # ---------------- Slide 9: C4 performance analysis ----------------
    n += 1
    s = add_slide(prs)
    set_title(s, "Reading the numbers — what the performance means")
    bullets(s, 0.89, 1.3, 11.56, 2.7, [
        "Diagnoser: 2.09 dB mean SNR error, 0.945 correlation; 78% of unseen clips within ±3 dB, 93% within ±5 dB — 2.3× better than DSP.",
        "Denoiser: +7.69 dB SI-SDR over the noisy input on speakers never seen in training — a genuinely useful clean-up.",
        "Declipper: +1.83 dB only after switching to a direct SI-SDR loss on realistic clipping; a magnitude mask failed (~0 dB).",
        "Router: 38.8% agreement — weak, because the declipper adds little gain and the remaining choices are nearly tied.",
        "Overfitting check: seen vs unseen gap is +0.38 dB — the model learned the damage, not the voices.",
    ], size=12)
    callout(s, [
        "Honest reading: two models are strong, one is a small real gain, one is weak — every number is measured against an explicit baseline.",
    ], y=4.2, h=0.95)
    footer(s, n, total)

    # ---------------- Slide 9: C4 splits + overfitting ----------------
    n += 1
    s = add_slide(prs)
    set_title(s, "Train / validation / test: is it overfitting?")
    badge(s, "Component 4")
    figure(s, "fig_seen_unseen.png", 0.89, 1.25, 7.2, 3.1)
    bullets(s, 8.4, 1.3, 4.1, 2.9, [
        "Train 9,988 · Val 1,584 · Test 824.",
        "Speaker-disjoint: a voice is never in two splits.",
        "Seen 1.95 vs unseen 2.32 dB.",
        "Gap +0.38 dB → learns the damage, not the voices.",
    ], size=11.5)
    footer(s, n, total)

    # ---------------- Slide 10: C4 learning curve ----------------
    n += 1
    s = add_slide(prs)
    set_title(s, "Training: learning curve and stability")
    badge(s, "Component 4")
    figure(s, "fig_learning_curve.png", 0.89, 1.25, 8.3, 3.2)
    bullets(s, 9.4, 1.3, 3.1, 3.1, [
        "25 epochs, 13 s/epoch on CPU.",
        "Val loss falls with train loss.",
        "Best checkpoint saved by val score.",
        "Gradient clipping keeps it stable.",
    ], size=11)
    footer(s, n, total)

    # ---------------- Slide 11: C4 class separability ----------------
    n += 1
    s = add_slide(prs)
    set_title(s, "Class separability: is a clip clipped?")
    badge(s, "Component 4")
    figure(s, "fig_clip_classification.png", 0.89, 1.25, 6.6, 3.2)
    bullets(s, 7.8, 1.3, 4.7, 3.0, [
        "Binary view: clipped vs not (≥0.1%).",
        "Precision 0.854, Recall 0.943, F1 0.896.",
        "Majority baseline F1 ≈ 0.906 (80% are clipped), so the real strength is the regression MAE (0.012).",
    ], size=11.5)
    footer(s, n, total)

    # ---------------- Slide 12: C5 PCA ----------------
    n += 1
    s = add_slide(prs)
    set_title(s, "Dimensionality analysis: PCA")
    badge(s, "Component 5")
    figure(s, "fig_pca_scree.png", 0.89, 1.25, 7.2, 3.2)
    bullets(s, 8.4, 1.3, 4.1, 3.0, [
        "641-d features per clip from the log-mel.",
        "Top-2 components: 14.2% of variance.",
        "Top-50: 67.1%.",
        "t-SNE on the top-50 for the 2-D views.",
    ], size=11.5)
    footer(s, n, total)

    # ---------------- Slide 13: C5 correlation ----------------
    n += 1
    s = add_slide(prs)
    set_title(s, "Correlation analysis")
    badge(s, "Component 5")
    figure(s, "fig_correlation_heatmap.png", 0.89, 1.2, 7.0, 3.4)
    bullets(s, 8.2, 1.3, 4.3, 3.2, [
        "peak ↔ clipped fraction: −0.60 (louder peaks clip more).",
        "RMS ↔ SNR: −0.33 (noisier files read louder).",
        "zero-crossing ↔ centroid: +0.56.",
        "Hand features alone are weak; the CNN finds more.",
    ], size=11.5)
    footer(s, n, total)

    # ---------------- Slide 14: C6 explainability ----------------
    n += 1
    s = add_slide(prs)
    set_title(s, "Explainability: LIME and gradient saliency")
    badge(s, "Component 6")
    figure(s, "fig_explainability.png", 0.89, 1.2, 7.4, 3.4)
    bullets(s, 8.5, 1.3, 4.0, 3.2, [
        "Saliency: |∂ SNR / ∂ log-mel|.",
        "Model looks at low frequencies (0–250 Hz) and early frames.",
        "LIME: a local linear surrogate on an 8×8 pooled grid.",
        "Interpretable without claiming more than it shows.",
    ], size=11.5)
    footer(s, n, total)

    # ---------------- Slide 15: C6 router ----------------
    n += 1
    s = add_slide(prs)
    set_title(s, "Router: which repair to apply?")
    badge(s, "Component 6")
    figure(s, "fig_router.png", 0.89, 1.2, 7.4, 3.3)
    bullets(s, 8.5, 1.3, 4.0, 3.1, [
        "Decision tree over (predicted SNR, clipped %).",
        "Labels from oracle search over 4 pipelines.",
        "38.8% agreement with the oracle.",
        "Weak because the declipper adds little gain — choices near-tied.",
    ], size=11.5)
    footer(s, n, total)

    # ---------------- Slide 16: conclusion ----------------
    n += 1
    s = add_slide(prs)
    set_title(s, "Conclusion: what worked, what did not")
    badge(s, "Conclusion")
    bullets(s, 0.89, 1.3, 5.8, 3.0, [
        "Works: Diagnoser (2.09 dB) and Denoiser (+7.69 dB SI-SDR).",
        "Real but small: Declipper (+1.83 dB) — needs SI-SDR loss + realistic clipping.",
        "Weak: Router (38.8%) because the declipper adds little gain.",
        "Honest: three declipper attempts; only the SI-SDR one beat the input.",
    ], size=12)
    callout(s, [
        "Future work: GPU training for larger models, real phone recordings, dereverberation, and a learned (not hand-written) repair order.",
    ])
    footer(s, n, total)

    # ---------------- Slide 17: code/report/demo ----------------
    n += 1
    s = add_slide(prs)
    set_title(s, "Code, report and demo")
    badge(s, "Delivery")
    bullets(s, 0.89, 1.3, 5.8, 3.1, [
        "ml-project/scripts — data, training, evaluation, analysis, explainability.",
        "ml-project/outputs — RESULTS.md, metric JSONs, saved checkpoints.",
        "Every script has a --smoke mode (runs in minutes, no download).",
        "Reproduce: preprocess → train → evaluate → report.",
    ], size=12)
    bullets(s, 6.9, 1.3, 5.6, 3.1, [
        "Live product: audelle.vercel.app/features/clean",
        "Checkpoints: diagnoser.pt, denoiser.pt, declipper_td.pt.",
        "Report: docs/ML_Term_Report.md (+.docx).",
        "Deck: docs/Audelle_ML_Final_Presentation.pptx.",
    ], size=12)
    footer(s, n, total)

    # ---------------- Slide 18: references / thanks ----------------
    n += 1
    s = add_slide(prs)
    set_title(s, "Thank you · Questions?")
    badge(s, "References")
    bullets(s, 0.89, 1.3, 11.5, 3.4, [
        "[1] Boll, “Suppression of acoustic noise in speech,” IEEE TASSP, 1979.",
        "[2] Lim & Oppenheim, “Enhancement and bandwidth compression of noisy speech,” Proc. IEEE, 1979.",
        "[3] Ephraim & Malah, “Speech enhancement using MMSE short-time spectral amplitude estimator,” 1984.",
        "[4] Xu et al., “A regression approach to speech enhancement based on deep neural networks,” 2014.",
        "[5] Park & Lee, “Reducing spectral detail for robust speech enhancement,” / U-Net mask work, 2017.",
        "[6] Pascual et al., “SEGAN: Speech Enhancement Generative Adversarial Network,” 2017.",
        "[7] Valentini-Botinhao et al., VoiceBank-DEMAND, 2016.  [8] Thiemann et al., DEMAND, 2013.",
        "[9] Kitic et al., “A-SPADE: sparse audio declipping,” 2015.  [10] Ribeiro et al., LIME, 2016.",
        "[11] Lundberg & Lee, SHAP, 2017.",
    ], size=11)
    footer(s, n, total)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT))
    print(f"saved {OUT}  ({len(prs.slides._sldIdLst)} slides)")


if __name__ == "__main__":
    main()
