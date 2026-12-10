#!/usr/bin/env python3
"""Build the Audelle ML term report (IEEE-style, Amrita) as a .docx.

Reproducible: python scripts/build_audelle_report.py
Output: docs/Audelle_ML_Term_Report.docx
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "outputs" / "figures"
OUT = ROOT / "docs" / "Audelle_ML_Term_Report.docx"

MAROON = RGBColor(0x8C, 0x1D, 0x40)
BODY_FONT = "Times New Roman"


def set_columns(section, num, space=360):
    sectPr = section._sectPr
    cols = sectPr.find(qn("w:cols"))
    if cols is None:
        cols = OxmlElement("w:cols")
        sectPr.append(cols)
    cols.set(qn("w:num"), str(num))
    cols.set(qn("w:space"), str(space))


def style_body(doc):
    st = doc.styles["Normal"]
    st.font.name = BODY_FONT
    st.font.size = Pt(10)
    st.paragraph_format.space_after = Pt(0)
    st.paragraph_format.line_spacing = 1.0


def para(doc, text, size=10, bold=False, italic=False, align=None, space_after=4, color=None):
    p = doc.add_paragraph()
    if align is not None:
        p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    r = p.add_run(text)
    r.font.name = BODY_FONT
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.italic = italic
    if color is not None:
        r.font.color.rgb = color
    return p


def heading(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(text)
    r.font.name = BODY_FONT
    r.font.size = Pt(9)
    r.font.bold = True
    r.font.all_caps = True
    r.font.color.rgb = RGBColor(0x2B, 0x2F, 0x36)


def figure(doc, name, caption, width=3.3):
    path = FIG / name
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(1)
    p.add_run().add_picture(str(path), width=Inches(width))
    c = doc.add_paragraph()
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.paragraph_format.space_after = Pt(6)
    r = c.add_run(caption)
    r.font.name = BODY_FONT
    r.font.size = Pt(8)
    r.font.italic = True


def main():
    doc = Document()
    style_body(doc)

    sec1 = doc.sections[0]
    sec1.page_width, sec1.page_height = Inches(8.5), Inches(11)
    sec1.left_margin = sec1.right_margin = Inches(0.7)
    sec1.top_margin = sec1.bottom_margin = Inches(0.7)
    set_columns(sec1, 1)

    # ---- Title block (single column) ----
    para(doc, "Fix My Recording: Lightweight Neural Models that Diagnose, Denoise and Declip Damaged Speech",
         size=18, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=6, color=MAROON)
    para(doc, "Lohitaksha Patary, Aditi Singhal", size=11, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=1)
    para(doc, "Dept. of CSE, Amrita School of Computing, Bengaluru · Amrita Vishwa Vidyapeetham, India",
         size=9, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=1)
    para(doc, "bl.sc.u4cse24025@bl.students.amrita.edu · bl.sc.u4cse24002@bl.students.amrita.edu",
         size=9, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)

    para(doc, "Abstract—Phone and laptop recordings arrive damaged in two common ways: steady background "
              "noise and hard clipping. A fixed DSP repair cannot say how much damage exists, so it cannot "
              "choose the right repair or warn the user. We train four small neural models from scratch — a "
              "diagnoser that predicts the signal-to-noise ratio (SNR) and clipped fraction, a denoiser, a "
              "declipper, and a router that selects a repair chain from the diagnosis. On a speaker-disjoint "
              "held-out set of 824 clips from two unseen speakers, the diagnoser reaches an SNR MAE of "
              "2.09 dB against 4.91 dB for a faithful NumPy port of the shipped DSP estimator, with an SNR "
              "correlation of 0.945. The denoiser improves SI-SDR by 7.69 dB. The declipper was tried three "
              "ways and reaches 1.83 dB only when optimising SI-SDR directly on realistic clipping. The router "
              "is weak (38.75% oracle agreement) because the declipper adds little gain. We report every "
              "number against an explicit baseline and state the limitations plainly.",
         size=9, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=4, bold=False)
    para(doc, "Index Terms—speech enhancement, noise estimation, audio declipping, convolutional neural "
              "network, VoiceBank-DEMAND, explainability, LIME, SHAP.", size=9, italic=True, space_after=6)

    # ---- two-column body ----
    doc.add_section(WD_SECTION.CONTINUOUS)
    sec2 = doc.sections[-1]
    set_columns(sec2, 2)
    sec2.left_margin = sec2.right_margin = Inches(0.7)
    sec2.top_margin = sec2.bottom_margin = Inches(0.7)

    heading(doc, "I. Introduction")
    para(doc, "A recording is a list of numbers, 16,000 per second. Two things ruin it: noise (unwanted "
              "sound added on top) and clipping (loud peaks flattened because the file ran out of room). "
              "Both are common in phone and laptop recordings. Our product, Audelle, already repairs such "
              "recordings with fixed DSP, but it cannot measure the damage, so it cannot choose the right "
              "repair or warn when a recording is beyond saving.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    para(doc, "This project trains small models from scratch that (1) diagnose the noise and clipped "
              "fraction, (2) remove noise, (3) restore clipped peaks, and (4) route a recording to the right "
              "repair chain. The diagnoser is the first stage and the focus of this report. We measure every "
              "model against an explicit baseline because a metric without its baseline is not a result.",
         align=WD_ALIGN_PARAGRAPH.JUSTIFY)

    heading(doc, "II. Literature Review")
    para(doc, "Classical speech enhancement estimates a noise spectrum from silence, then subtracts "
              "(spectral subtraction, Boll 1979) or weights it (Wiener, Lim & Oppenheim 1979). Statistical "
              "MMSE estimators (Ephraim & Malah 1984) replaced ad-hoc subtraction with a cost function. "
              "Neural methods then learned the mapping directly: DNN regression on log-power spectra (Xu "
              "2014), U-Net mask predictors (Park & Lee 2017) and conditional GANs (SEGAN, Pascual 2017). "
              "The standard benchmark, VoiceBank-DEMAND (Valentini-Botinhao 2016), pairs 28 training "
              "speakers with 2 unseen test speakers at four SNRs, using DEMAND noise (Thiemann 2013); its "
              "speaker-disjoint protocol is why we split by speaker. Declipping uses cubic-spline "
              "interpolation as the cheap baseline, with sparse methods (A-SPADE, Kitic 2015) and DNN "
              "declippers improving on it. Explainability uses LIME (Ribeiro 2016) and SHAP (Lundberg 2017). "
              "Our gap: few small, CPU-trainable models with exact labels and an honest, reproducible "
              "benchmark.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)

    heading(doc, "III. Dataset and Preprocessing")
    para(doc, "We use VoiceBank-DEMAND clean speech (11,572 training utterances from 28 speakers; 824 test "
              "utterances from 2 unseen speakers; 48 kHz downsampled to 16 kHz; CC BY 4.0) and DEMAND noise "
              "(three environments). Rather than the bundled noisy halves, we build the damage ourselves: "
              "mix DEMAND noise at a continuous SNR drawn uniformly from 0–30 dB, then hard-clip at a random "
              "threshold. Because we apply the damage, the SNR and clipped fraction are exact labels. The "
              "split is speaker-disjoint — 9,988 train, 1,584 validation (4 held-out speakers), 824 test (2 "
              "unseen speakers) — so a voice never appears on both sides. Archive checksums are recorded.",
         align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    figure(doc, "fig_eda_histograms.png", "Fig. 1. Distributions of SNR, clipped fraction and duration for the 11,572 mixture clips.")

    heading(doc, "IV. Methodology")
    para(doc, "Four small models are trained from scratch. The diagnoser is a convolutional network over "
              "64-band log-mel spectrograms with two regression heads (SNR in dB, clipped fraction), about "
              "155k parameters. The denoiser is a U-Net that predicts a magnitude mask, applied with the "
              "noisy phase. The declipper is a time-domain Wave-U-Net that predicts a residual added to the "
              "clipped waveform. The router is a decision tree over the diagnoser's outputs that selects one "
              "of four repair pipelines, labelled by oracle search.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    figure(doc, "fig_project_flow.png", "Fig. 2. Pipeline: damaged input → diagnoser → repair chain → output.")
    figure(doc, "fig_diagnoser_flow.png", "Fig. 3. Diagnoser: log-mel → CNN → SNR and clipped-fraction heads.")

    heading(doc, "V. Experimental Setup")
    para(doc, "Diagnosis is scored with SNR MAE (dB), clipped-fraction MAE, Pearson correlation and a binary "
              "clipping view (precision, recall, F1). Enhancement and declipping are scored with SI-SDR "
              "improvement over the input. Routing is scored by agreement with the oracle. Baselines are the "
              "mean predictor (diagnoser) and a NumPy port of the shipped DSP estimator. All models train on "
              "CPU with four threads.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)

    heading(doc, "VI. Results")
    para(doc, "The diagnoser predicts SNR to within 2.09 dB mean error on the unseen test speakers, against "
              "4.91 dB for the DSP estimator and 7.56 dB for predicting the mean; its SNR correlation is "
              "0.945. The denoiser improves SI-SDR by 7.69 dB. The declipper gives a small but real gain of "
              "1.83 dB — only after the loss was changed from L1 to a direct SI-SDR loss and the clipping "
              "made realistic; two earlier attempts (magnitude mask, L1 time-domain) did not beat the input. "
              "The router reaches 38.75% agreement, because the declipper adds little gain and the remaining "
              "choices are nearly tied.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)

    t = doc.add_table(rows=5, cols=3)
    try:
        t.style = "Light Grid Accent 1"
    except Exception:
        t.style = "Table Grid"
    data = [
        ["Model", "Result", "Baseline"],
        ["Diagnoser", "2.09 dB SNR MAE", "4.91 dB (DSP)"],
        ["Denoiser", "+7.69 dB SI-SDR", "0 dB (input)"],
        ["Declipper", "+1.83 dB SI-SDR", "0 dB (input)"],
        ["Router", "38.75% agreement", "—"],
    ]
    for r in range(5):
        for c in range(3):
            cell = t.cell(r, c)
            cell.text = data[r][c]
            for p in cell.paragraphs:
                for run in p.runs:
                    run.font.size = Pt(8)
                    run.font.name = BODY_FONT
                    if r == 0:
                        run.font.bold = True
    para(doc, "TABLE I. Results on held-out, unseen speakers.", size=8, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=6)

    para(doc, "The seen-versus-unseen gap is +0.38 dB (1.95 dB on training speakers vs 2.32 dB on unseen "
              "speakers on validation), small enough that the model is learning the damage, not the voices. "
              "A binary clipping view gives precision 0.854, recall 0.943 and F1 0.896, but with 80% of "
              "clips clipped the majority baseline already scores F1≈0.906, so the regression MAE is the "
              "real strength.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    figure(doc, "fig_model_comparison.png", "Fig. 4. Model results against their baselines.")
    figure(doc, "fig_seen_unseen.png", "Fig. 5. Seen vs unseen speakers: the overfitting gap is small.")
    figure(doc, "fig_learning_curve.png", "Fig. 6. Diagnoser learning curve over 25 epochs.")
    figure(doc, "fig_clip_classification.png", "Fig. 7. Binary clipping detection (precision/recall/F1).")

    heading(doc, "VII. Dimensionality and Correlation Analysis")
    para(doc, "PCA on the 641-dimensional feature vector shows the top two components explain 14.2% of the "
              "variance and the top fifty 67.1%; t-SNE on the top fifty gives the 2-D views. Correlation "
              "analysis shows peak amplitude and clipped fraction are strongly negative (-0.60), and RMS and "
              "SNR are negatively correlated (-0.33). Hand features alone are weak; the CNN captures more.",
         align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    figure(doc, "fig_pca_scree.png", "Fig. 8. PCA scree: variance explained by component.")
    figure(doc, "fig_correlation_heatmap.png", "Fig. 9. Correlation between hand features and labels.")

    heading(doc, "VIII. Explainability")
    para(doc, "Gradient saliency (|∂SNR/∂log-mel|) shows the model attends most to low frequencies (0–250 Hz) "
              "and early frames, which is consistent with how noise and voice energy distribute. LIME fits a "
              "local linear surrogate on an 8×8 pooled grid and gives readable per-prediction weights. Both "
              "are reported without claiming more than they show.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    figure(doc, "fig_explainability.png", "Fig. 10. Saliency and LIME explanation for the diagnoser.")

    heading(doc, "IX. Limitations")
    para(doc, "Synthetic damage is why labels are exact and also why the benchmark is not the real world; "
              "every result is paired with real recordings. Splits are speaker-disjoint but not "
              "noise-disjoint. Our clipping is hard clipping at a random threshold, not ADC or soft limiting. "
              "The models are small (~155k–300k parameters) and trained on CPU with one seed; no seed "
              "variance is reported. The declipper gain is small, and the router is weak because of it.",
         align=WD_ALIGN_PARAGRAPH.JUSTIFY)

    heading(doc, "X. Conclusion and Future Work")
    para(doc, "The diagnoser and denoiser are genuine, working models; the declipper is a small real gain "
              "found only with the right loss and realistic clipping; the router is weak. Future work: GPU "
              "training for larger models, real phone recordings, dereverberation, and a learned repair order.",
         align=WD_ALIGN_PARAGRAPH.JUSTIFY)

    heading(doc, "References")
    refs = [
        "[1] S. F. Boll, “Suppression of acoustic noise in speech using spectral subtraction,” IEEE Trans. ASSP, 1979.",
        "[2] J. S. Lim and A. V. Oppenheim, “Enhancement and bandwidth compression of noisy speech,” Proc. IEEE, 1979.",
        "[3] Y. Ephraim and D. Malah, “Speech enhancement using a minimum-mean square error short-time spectral amplitude estimator,” IEEE Trans. ASSP, 1984.",
        "[4] Y. Xu et al., “A regression approach to speech enhancement based on deep neural networks,” IEEE/ACM TASLP, 2014.",
        "[5] S. R. Park and J. W. Lee, “A fully convolutional neural network for speech enhancement,” Interspeech, 2017.",
        "[6] S. Pascual, A. Bonafonte, J. Serra, “SEGAN: Speech Enhancement Generative Adversarial Network,” Interspeech, 2017.",
        "[7] C. Valentini-Botinhao et al., “Noisy speech database for training speech enhancement algorithms and TTS models,” Univ. of Edinburgh, 2016.",
        "[8] J. Thiemann, N. Ito, E. Vincent, “The Diverse Environments Multi-channel Acoustic Noise Database (DEMAND),” 2013.",
        "[9] S. Kitic et al., “A-SPADE: A generalized algorithm for audio declipping,” 2015.",
        "[10] M. T. Ribeiro, S. Singh, C. Guestrin, “Why should I trust you? Explaining the predictions of any classifier (LIME),” KDD, 2016.",
        "[11] S. M. Lundberg and S.-I. Lee, “A unified approach to interpreting model predictions (SHAP),” NeurIPS, 2017.",
    ]
    for r in refs:
        para(doc, r, size=8, space_after=2, align=WD_ALIGN_PARAGRAPH.JUSTIFY)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT))
    print(f"saved {OUT}")


if __name__ == "__main__":
    main()
