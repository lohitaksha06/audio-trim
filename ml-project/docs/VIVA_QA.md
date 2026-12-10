# Viva Q&A — Audelle "Fix my recording"

Answers are short on purpose. Every number here is from `outputs/RESULTS.md` or a
figure in `outputs/figures/`. If you do not know something, say "we did not test
that; it is in the limitations" — that scores better than inventing a number.

---

## The basics

**Q1. What is your project in one sentence?**
We train a small neural network that listens to a recording and predicts two
numbers — the noise level (SNR in dB) and how much of it is clipped — so a repair
product can decide what to fix and tell the user how bad the file is.

**Q2. What is the ML area?**
Supervised **multi-output regression** on audio. Specifically: audio/speech
processing with a convolutional neural network on log-mel spectrograms, plus
dimensionality reduction (PCA/t-SNE), correlation analysis, class separability,
and explainability (saliency, LIME, SHAP).

**Q3. What is the input and the output?**
Input: one mono recording, resampled to 16 kHz, converted to a 64-band log-mel
spectrogram (512-point FFT, hop 160 → 100 frames/s), standardised per clip.
Output: two numbers — SNR in dB (0–30) and clipped fraction in [0, 1].

**Q4. Is this classification or regression?**
Regression. The targets are continuous. We *derive* a binary "is it clipped?"
label only to report class separability, and we report its majority-class
baseline so it is not misleading.

**Q5. Where is the demo? On Audelle?**
No. The Audelle `/features/clean` page runs the existing DSP repair, not this
model. The demo is a standalone Gradio page, `app.py`, that loads the saved
checkpoints and accepts an upload or a microphone recording. Audelle is the
motivation and the baseline. We do not claim the live product runs our model.

---

## Data

**Q6. What data did you use?**
VoiceBank-DEMAND clean speech (16 kHz) mixed with DEMAND noise. 11,572 clips,
28 speakers, 16 noise files. Train/validation 9,988/1,584; the two official
unseen speakers (`p232`, `p257`, 824 clips) are the held-out test set.

**Q7. How do you know the labels are correct?**
We build the damage ourselves: mix clean speech with noise at a known SNR, then
hard-clip at a known threshold. The SNR and clipped fraction are recorded at
construction time, so there is no label-estimation error.

**Q8. Why continuous SNR 0–30 dB instead of the standard 0/5/10/15?**
With four fixed levels a regressor can memorise the levels instead of learning a
noise-to-speech ratio. Continuous SNR forces it to interpolate. The cost is that
our numbers are not directly comparable to published PESQ/STOI results — we say
so in the limitations.

**Q9. Is the split leaking?**
No speaker leakage: the leakage check passes (28 speakers, none in two splits).
But the split is **not noise-disjoint** — the same noise file can appear in train
and validation. That makes the score optimistic for unseen *noise types*. Stated
as a limitation.

**Q10. Why per-clip standardisation and not global?**
A global mean would leak test statistics into training and would make a quiet
recording look artificially noisy. Per-clip standardisation removes loudness and
keeps the spectral shape, which is what the label depends on.

---

## Model and training

**Q11. Describe the architecture.**
Three conv blocks (16/32/64 channels) with batch-norm and ReLU, max-pooling, an
adaptive average pool to 4×4 so any length works, a fully connected layer to a
128-D embedding, then two heads: linear ×30 for SNR and sigmoid for clipped
fraction. 154,978 parameters.

**Q12. Why two heads instead of one?**
The two targets have different ranges and meanings. Normalising SNR to [0,1]
and using a sigmoid for the fraction lets one shared trunk learn a representation
that serves both, while each head uses the right output activation.

**Q13. Why L1 loss and not MSE?**
The clipped fraction is long-tailed — most clips are near zero, a few are large.
MSE would let the rare large values dominate the gradient. L1 is robust to that.
We also normalise SNR by 30 so the two L1 terms are on a comparable scale.

**Q14. How long did it train, and did it overfit?**
25 epochs, batch 64, Adam, on CPU. Best validation loss was epoch 17 (0.0892);
final was 0.0923/0.0919 train/val. The small gap, and the seen-vs-unseen result,
say it did not overfit badly.

**Q15. One seed only?**
Yes. That is a limitation: no seed variance or confidence interval. We report it
rather than hide it.

---

## Results

**Q16. What is your headline number?**
Held-out test SNR MAE **2.09 dB**, versus **4.91 dB** for a NumPy port of the
shipped DSP estimator — roughly half the error — with correlation **0.945** vs
**0.865**. Clipped-fraction MAE **0.0120**.

**Q17. Is 2.09 dB good?**
It is good *relative to the baseline on this protocol*. It is not comparable to
published VoiceBank-DEMAND PESQ/STOI numbers, because our SNR is continuous and
our clipping is synthetic. We claim a 2.3× error reduction over the DSP, not
state of the art.

**Q18. Your clip F1 is 0.896 — is that impressive?**
Not by itself. The positive rate is 80%, so "always predict clipped" already
scores F1 ≈ 0.906. That is why the headline is the regression MAE (0.0120), and
why we print the majority baseline next to the F1.

**Q19. How do you know it did not memorise the speakers?**
Seen speakers: 1.95 dB; unseen speakers: 2.32 dB. The gap is **+0.38 dB**. A
speaker-memorising model would blow up on unseen voices. This is the key
generalisation check.

**Q20. Why does the DSP clip F1 show 0.000?**
It is a definitional difference, not a fair fight. The shipped detector looks for
flat-tops at ±1.0 (ADC saturation). Our synthetic clipping happens at arbitrary
thresholds. We report the number but explicitly do not claim the model is
infinitely better.

**Q21. What about the declipper?**
Two attempts. A magnitude-mask U-Net made things slightly worse (−0.10 dB
SI-SDR): clipping damages phase as well as magnitude, and a real-valued mask
cannot restore timing. The retry is a time-domain Wave-U-Net trained with an
SI-SDR loss on realistic clipping (0.5–0.95 of the peak); it gains **+1.83 dB**
at its best validation epoch (13). That is a real gain, but heavier clipping
still defeats it, so we report the condition with the number.

**Q22. Then why is the router weak?**
Because on a typical clip the declipper adds little. With "declip" rarely
changing the outcome, the four pipelines collapse into "denoise" (225 clips)
and "both" (168 clips), which are almost tied, so a depth-3 tree cannot separate
them. 38.75% oracle agreement is the structural consequence, not a tuning
failure.

**Q23. What did the denoiser achieve?**
**+7.69 dB** SI-SDR improvement on unseen speakers. That one genuinely works.

---

## Dimensionality, correlation, separability

**Q24. What did PCA show?**
On 800 clips × 8,768 raw log-mel features: component 1 explains 9.5%, component 2
4.8%, top-2 together 14.2%, top-50 67.1%. The spectrum is genuinely
high-dimensional, so a 2-D picture cannot capture it.

**Q25. Your 2-D separability looked bad. Is that a problem?**
In 2-D raw PCA the Fisher ratio for clipping is ≈0 and the nearest-centroid probe
is 0.492, *below* the 0.7625 majority rate. That is a statement about the 2-D
projection, not the model. The honest follow-up — repeat the probe on the
model's 128-D embedding — is future work, and the report says so rather than
quoting a number we did not measure.

**Q26. What did the correlation matrix tell you?**
Clipping correlates strongly negatively with peak (−0.596) and crest factor
(−0.546) — clipping flattens peaks, a sanity check that the label means what we
think. No hand feature predicts SNR well (strongest is rms–SNR at −0.330), which
is *why* we need the learned spectrogram model. No shortcut leak exists.

**Q27. Why t-SNE if you already have PCA?**
PCA is linear and preserves global variance; t-SNE shows local neighbourhoods.
We use t-SNE on the top-50 PCA components as a qualitative complement, not as a
statistical test. It is optional and the code falls back to PCA if scikit-learn
is missing.

---

## Explainability

**Q28. What method did you use, and why?**
Gradient saliency is the guaranteed method: backpropagate the SNR head to the
input log-mel and take |gradient|. It needs no extra package. LIME is available
and agrees. SHAP runs via `analysis_extra.py` on a pooled grid when the package
is installed.

**Q29. What did the explanation show?**
The lowest mel bands dominate: mel 1 (28–86 Hz) 3.5%, mel 4 2.7%, mel 5 2.7%,
mel 3 2.5%, mel 0 2.4%. Attention is distributed — the top 10% of cells hold only
23.2% — and the band split is low 29.7% / mid 32.1% / high 38.3%.

**Q30. How do you interpret that?**
Speech energy and voiced harmonics live in the low bands, so it is reassuring
that the model reads them. The sizable high-band share suggests it also reads the
noise floor above 2 kHz, where stationary noise lives. We call that an
interpretation, not proof.

**Q31. Is saliency trustworthy for a BatchNorm CNN?**
It is a local linear approximation and can be noisy. That is exactly why we
cross-check with LIME, and why we do not present a single cell as "the reason".
The consistent low-band message across methods is the claim; any single pixel is
not.

**Q32. SHAP was missing in your first run — did you fake it?**
No. The first run recorded "SHAP not installed" and fell back to saliency + LIME.
The final script computes real SHAP when the package is present; the report
marks it pending rather than inventing values.

---

## Methodology / criticism

**Q33. Is this really machine learning, or just DSP?**
The diagnoser is a trained CNN with 154,978 learned parameters; the DSP is only
the *baseline it beats*. The comparison is the point: same task, learned vs
hand-designed, measured on the same held-out set.

**Q34. Why not use a pretrained model like Whisper or a speech-enhancement repo?**
The brief is to train from scratch and measure against a baseline. A pretrained
model would make the comparison meaningless. Our contribution is the measurement
discipline, not raw scale.

**Q35. What would you do with more time?**
(i) A phase-aware or complex-spectrum declipper, since magnitude masking is the
wrong tool; (ii) a router trained on realised SI-SDR gain instead of oracle
labels; (iii) test on real phone recordings; (iv) seed variance and a small
hyper-parameter sweep; (v) integrate the diagnoser as a product readout with DSP
as the repair fallback.

**Q36. What is the biggest weakness of the work?**
The benchmark is synthetic and single-seed. The clipping model (hard clip at a
random threshold) does not cover ADC clipping, post-resample clipping or soft
limiting, and the split is not noise-disjoint. We list all of these in Section 8.

**Q37. If I gave you a random WAV right now, could you score it?**
Yes — run `python app.py`, upload the file (or record it), and press "Fix my
recording". It needs no labels because it is a regressor. The page shows the
model's SNR and clipped fraction next to the DSP estimate, and gives you a
cleaned file.

---

## Numbers cheat-sheet

| Quantity | Value |
| --- | ---: |
| Test SNR MAE (model / DSP) | 2.09 / 4.91 dB |
| Test SNR correlation (model / DSP) | 0.945 / 0.865 |
| Test clipped-fraction MAE | 0.0120 |
| Test clip F1 (majority F1) | 0.896 (≈0.906) |
| Validation vs mean predictor (SNR) | 2.32 vs 7.56 dB |
| Seen / unseen SNR MAE | 1.95 / 2.32 dB (gap +0.376) |
| Denoiser SI-SDR gain | +7.69 dB |
| Declipper SI-SDR gain | +1.83 dB (realistic clipping) |
| Router oracle agreement | 38.75% |
| PCA comp 1 / top-2 / top-50 | 9.5% / 14.2% / 67.1% |
| Correlation peak–clip / crest–clip | −0.596 / −0.546 |
| Saliency mel 1 / top-10% cells | 3.5% / 23.2% |
| Parameters | 154,978 |
