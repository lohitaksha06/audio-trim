# Demo Script — Audelle "Fix my recording"

**Format:** 20 minutes talk + 10 minutes interaction. 30 marks total (6 initial
progress + 10 individual viva + 14 final presentation). The demo must run on
**saved models** — `outputs/models/diagnoser.pt` already exists (615 KB).

---

## Before you walk in (10-minute checklist)

1. **No internet needed.** Run everything from the downloaded `ml-project` folder.
2. Install once, if the demo laptop does not have it:
   ```bash
   pip install torch numpy scipy matplotlib python-docx
   ```
3. Prove the pipeline works **before** the presentation:
   ```bash
   python scripts/demo.py --smoke --denoise
   ```
   You should see a table with `model` and `DSP baseline` columns and two WAVs in
   `outputs/demo/`.
4. Keep a **backup**: the same figures are already in `outputs/figures/` and the
   smoke result is in `outputs/demo/smoke_result.json`. If the live demo fails,
   show the saved figures and read the saved numbers.
5. Have one short WAV ready (10–20 s of your own voice recorded on a phone, or a
   VoiceBank test clip). Put it in the project folder.

---

## The one-sentence story

> "A phone recording has two kinds of damage — noise and clipping. Our model
> looks at the spectrogram and predicts **how much of each** in one pass; the
> product uses that number to decide whether to denoise, declip, or leave the
> file alone."

Say this on slide 1 and again before the demo.

---

## Slide-by-slide (≈14 slides)

| # | Slide | What to say | Time |
| --- | --- | --- | --- |
| 1 | Title + one-sentence story | "Fix my recording: measure the damage before repairing it." | 1 min |
| 2 | Problem: noise + clipping | Show a clean waveform, a noisy one, a clipped one. Name SNR and clipped fraction. | 2 min |
| 3 | Why the product needs it | `/features/clean` repairs with fixed DSP but cannot report a number or choose a repair. | 1 min |
| 4 | Literature (1 slide) | Spectral subtraction → Wiener → MMSE → DNN regression/masking → SEGAN; VoiceBank-DEMAND speaker-disjoint protocol. | 2 min |
| 5 | Objectives | Four models; diagnoser is the focus; every result against an explicit baseline. | 1 min |
| 6 | Data + EDA | 11,572 clips, 28 speakers, 16 noises; 80.2% clipped; near-uniform SNR 0–30 dB. Show `fig_eda_histograms.png` + `fig_eda_structure.png`. | 2 min |
| 7 | Preprocessing | 16 kHz → 64-band log-mel, 512 FFT, hop 160; per-clip standardisation; exact labels by construction. | 1 min |
| 8 | Model | 3 conv blocks → 4×4 pool → 128-D → two heads (SNR ×30, clip sigmoid). 154,978 params. L1+L1 loss. | 2 min |
| 9 | Results vs baselines | **2.09 vs 4.91 dB** SNR MAE (test); corr **0.945 vs 0.865**; clip MAE **0.0120**; F1 **0.896**. Show `fig_model_comparison.png`. | 2 min |
| 10 | Generalisation | Seen 1.95 vs unseen 2.32 dB → gap **+0.38 dB**. "It learned the damage, not the voice." Show `fig_seen_unseen.png`. | 1 min |
| 11 | Dimensionality + correlation | PCA: 2 comps = 14.2%, 50 comps = 67.1%. Correlation: peak–clip −0.60, crest–clip −0.55; no hand feature predicts SNR. Show `fig_pca_scree.png`, `fig_correlation_heatmap.png`. | 2 min |
| 12 | Class separability | Binary F1 0.896 but majority F1 ≈ 0.906 → regression is the headline. Raw 2-D PCA Fisher ≈ 0; learned 128-D embedding probe (held-out) is the honest check. Show `fig_clip_classification.png`, `fig_separability_embedding.png`. | 2 min |
| 13 | Explainability | Low mel bands dominate (mel 1 = 3.5%, mel 4/5 = 2.7%); top 10% cells only 23.2% → distributed attention; LIME agrees; SHAP on pooled grid. Show `fig_explainability.png`, `fig_shap_mel_importance.png`. | 2 min |
| 14 | Honest limitations + conclusion | Declipper −0.10 dB (negative result) → router weak (38.75%). Speaker-disjoint but not noise-disjoint; not comparable to published PESQ. | 1 min |
| 15 | Live demo | See below. | 4 min |

If you run short, cut slides 4 and 11 in half, never the demo or the limitations.

---

## Live demo (4 minutes)

### Option A — the safe demo (recommended)

```bash
python scripts/demo.py --smoke --denoise
```

Walk the audience through the printed table:

- **model** column: predicted SNR and clipped fraction.
- **DSP baseline** column: what the shipped estimator says.
- `(synthetic truth)` row: how close the model is when the truth is known.
- Outputs: `outputs/demo/smoke_input.wav`, `smoke_denoised.wav`, and
  `smoke_waveforms.png` (red = input, blue = denoised).

### Option B — your own recording

```bash
python scripts/demo.py --audio my_phone_recording.wav --denoise
```

Say: *"No ground truth is needed — the model is a regressor, so it can score a
file it has never seen."* Then play input and denoised.

### Option C — Colab (if the venue laptop has no Python)

Open `notebooks/Colab_Final_Demo.ipynb`, run cells 1–4 (install, unzip, smoke,
upload). The notebook also regenerates the embedding and SHAP figures.

---

## The 60-second version (if the demo machine dies)

1. Show `fig_model_comparison.png`: "2.09 dB error versus 4.91 dB for the DSP."
2. Show `fig_seen_unseen.png`: "0.38 dB gap on unseen speakers."
3. Show `fig_explainability.png`: "It listens to the low frequencies where
   speech lives."
4. Show `fig_training_histories.png`: "And here is what did **not** work — the
   declipper; we report it honestly."

---

## Where is the demo shown — on Audelle?

**No.** The Audelle product's `/features/clean` page runs the existing **DSP**
repair, not this trained model. The ML model is demonstrated through
`scripts/demo.py` and the Colab notebook, on the project's saved checkpoint.
Audelle is the **motivation and the baseline**, not the deployment target. Say
that explicitly — pretending the live product runs the model is the one thing
that will cost marks in the viva.

If asked "could it be integrated?", the answer is: yes, the diagnoser is 615 KB
and runs in well under a second on CPU; it would sit in front of `/features/clean`
as a readout and router input. That is future work, not a claim.

---

## Q&A ammunition (numbers to have ready)

- Test: **2.09 dB** vs **4.91 dB** SNR MAE; **0.945** vs **0.865** correlation.
- Clip MAE **0.0120**; F1 **0.896** (majority F1 ≈ 0.906, stated).
- Seen/unseen: **1.95 / 2.32 dB**, gap **+0.376**.
- Denoiser **+7.69 dB** SI-SDR; declipper **−0.10 dB**; router **38.75%**.
- PCA: comp1 **9.5%**, top-2 **14.2%**, top-50 **67.1%**.
- Correlation: peak–clip **−0.596**, crest–clip **−0.546**.
- Saliency: mel 1 **3.5%**, top-10% cells **23.2%**, high band **38.3%**.
