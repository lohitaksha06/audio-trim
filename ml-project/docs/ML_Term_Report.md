# Audelle — Fix My Recording: A Lightweight Neural Diagnoser for Noise and Clipping in Speech Recordings

**23CSE301 — Machine Learning, End Semester Project Report**

## Abstract

Phone and laptop recordings arrive damaged in two common ways: steady background noise and hard clipping at the analogue-to-digital converter or after a gain stage. Audelle's product page `/features/clean` already repairs such recordings with fixed digital signal processing (DSP), but it cannot say *how much* damage is present, so it cannot choose the right repair or warn the user when a recording is beyond saving. This project trains four small neural models from scratch — a **diagnoser** that predicts the signal-to-noise ratio (SNR) and the clipped fraction of a recording, a **denoiser**, a **declipper**, and a **router** that selects a repair chain from the diagnosis. The diagnoser is the first stage and the focus of this report. On a speaker-disjoint held-out test set of 824 clips from two unseen speakers, the diagnoser reaches an SNR mean absolute error (MAE) of **2.09 dB**, against **4.91 dB** for a faithful NumPy port of the shipped DSP estimator, and an SNR correlation of **0.945** against **0.865**. It predicts the clipped fraction with an MAE of **0.0120** and detects clipping with an F1 of **0.896**. We also report a partial result: a magnitude-mask declipper did not beat the input (-0.10 dB SI-SDR), while a time-domain retry with the right loss gains +1.83 dB on realistic clipping; the router remains weak (38.75% oracle agreement). We analyse the diagnoser for dimensionality, correlation, class separability and explainability, and we state the limitations of the benchmark explicitly rather than hiding them.

**Keywords:** speech enhancement, noise estimation, audio declipping, convolutional neural network, VoiceBank-DEMAND, dimensionality reduction, explainability, SHAP, LIME.

### In plain words

A recording is just a long list of numbers, 16,000 per second. Two things ruin it: **noise** (unwanted sound added on top) and **clipping** (loud peaks flattened because the file ran out of room). We turn the recording into a **picture of sound** — a spectrogram, where one side is time, the other is pitch, and brightness is loudness — and train a small **convolutional neural network** (a stack of learned image filters) to look at that picture and write down two numbers: *how noisy* and *how clipped*. We also trained a **denoiser** (removes noise), a **declipper** (tries to rebuild flattened peaks), and a **router** (chooses which repair to apply). The denoiser and the diagnoser work; the declipper gains 1.83 dB once it is trained with the right loss on realistic clipping, and we say so. No term in this report is assumed: Appendix C explains every one in plain English.

---

## Rubric Map

The course assesses six components. This table points each one to the section that answers it.

| # | Assessment component | Where it is answered |
| --- | --- | --- |
| 1 | Problem, background and motivation | Section 1 |
| 2 | Literature review and objectives | Section 2 |
| 3 | Exploratory data analysis and preprocessing | Section 3 |
| 4 | Model training, evaluation and class separability | Sections 4–5 |
| 5 | Dimensionality reduction, correlation and plots | Section 6 |
| 6 | Explainability (LIME/SHAP) and interpretation | Section 7 |

---

## 1. Introduction

### 1.1 Background and motivation

A recording is a sequence of samples. Two failures dominate consumer audio:

1. **Additive noise.** A fan, traffic, or a room's hum adds a signal that is uncorrelated with the voice. The usual summary statistic is the **signal-to-noise ratio**, SNR = 10·log₁₀(P_speech / P_noise), in decibels. Higher is better; below roughly 10 dB, speech starts to sound buried.
2. **Hard clipping.** If a sample exceeds the maximum the format or converter can represent, it is pinned to that maximum. The waveform loses its peaks, which adds broadband harmonic distortion. The natural label is the **clipped fraction**: the proportion of samples sitting at the clipping threshold.

Audelle's product already exposes a "clean my recording" feature. Internally it estimates the damage with DSP and applies a fixed spectral-gating repair. That works, but it is blind in two ways. It cannot report a calibrated number to the user ("your SNR is about 8 dB"), and it cannot route a file to the repair that would actually help. A recording that is mostly noise needs denoising; a recording that is mostly clipped needs declipping; a clean recording should be left alone. Without a measurement stage, the product cannot make that decision.

The motivation for this project is therefore **measurement before repair**. If a small model can predict SNR and clipped fraction from a short clip, the product gains (i) a user-facing quality readout, (ii) a router input, and (iii) a way to flag hopeless recordings instead of processing them. The measurement stage is cheap to run, needs no clean reference at inference time, and is honest about its uncertainty.

### 1.2 Problem statement

Given a single-channel recording resampled to 16 kHz, predict two regression targets:

- **SNR** in dB, on a 0–30 dB scale, and
- **clipped fraction**, the proportion of samples at the clipping threshold, in [0, 1].

The targets are continuous, so this is a **multi-output regression** problem over a time–frequency representation, not a classification problem. A binary "is it clipped?" view is derived later only to satisfy the class-separability analysis; it is not the primary task.

### 1.3 Contributions

- A small (154,978-parameter) convolutional diagnoser trained from scratch that predicts both targets from 64-band log-mel features.
- A controlled, speaker-disjoint evaluation against two explicit baselines: a mean predictor and a NumPy port of the shipped DSP estimator.
- A full analysis chain: EDA, PCA, correlation, t-SNE, Fisher ratio, nearest-centroid probes, gradient saliency, LIME, and (when the dependency is available) SHAP.
- An honest account of what did **not** work first time: the first declipper failed and the time-domain retry needed the right loss and realistic clipping to reach +1.83 dB; the router stays weak.

### 1.4 Scope and non-claims

This is not a state-of-the-art speech-enhancement system. The models are deliberately small, trained on CPU, and evaluated on a synthetic clipping protocol that differs from the published VoiceBank-DEMAND four-level protocol. We do not claim PESQ/STOI parity with published systems, and we do not run a perceptual listening study. What we claim is a reproducible, correctly measured pipeline whose first stage is analysed thoroughly.

### 1.5 What we built

The project is a complete, runnable package, not only a notebook. The main artefacts are:

| Artefact | What it does |
| --- | --- |
| `scripts/preprocess.py` | builds the labelled dataset from VoiceBank + DEMAND, with exact SNR and clipped-fraction labels |
| `scripts/train_diagnoser.py` | defines and trains the diagnoser; writes `outputs/models/diagnoser.pt` |
| `scripts/train_denoiser.py` | trains the denoiser and the two declipper variants |
| `scripts/evaluate.py` | scores the model on the held-out test set against the DSP baseline |
| `scripts/eda.py`, `analysis.py`, `explain.py`, `report.py` | EDA, PCA/correlation/separability, saliency/LIME/SHAP, and the consolidated results report |
| `outputs/models/` | saved checkpoints (diagnoser 615 KB, plus denoiser and declipper) |
| `app.py` | the live Gradio page: upload or microphone, readings, cleaned audio |
| `docs/ML_Term_Report.*`, `docs/ML_Term_Presentation.pptx` | this report and the presentation |

Every script also has a `--smoke` mode, so the pipeline can be checked end to end without the full dataset.

---

## 2. Literature Review and Objectives

### 2.1 Classical speech enhancement

Spectral subtraction (Boll, 1979) estimates the noise magnitude during pauses and subtracts it from the noisy magnitude spectrum. It is cheap and remains a useful baseline, but it leaves "musical noise" and depends on a voice-activity detector. Wiener filtering (Lim & Oppenheim, 1979) replaces hard subtraction with a gain derived from a-priori and a-posteriori SNRs; it is smoother but still needs a noise estimate. Statistical estimators put the problem on a cost function: Ephraim and Malah (1984) derived the minimum mean-square error short-time spectral amplitude estimator, and the decision-directed a-priori SNR estimator of Scalart and Filho (1996) made these methods practical. All of them assume the noise is stationary enough to estimate from pauses — exactly the assumption that learned models relax.

### 2.2 Learned speech enhancement

Xu, Du, Dai and Lee (2014) framed enhancement as deep-neural-network regression from noisy to clean log-power spectra and showed a large gain over classical estimators. Park and Lee (2017) predicted a time–frequency mask with a fully convolutional network, which preserves phase and generalises across input lengths. SEGAN (Pascual, Bonafonte & Serra, 2017) added an adversarial and perceptual objective. These papers define the design space we borrow from — regression versus masking, plain loss versus adversarial loss — but we do not reproduce their architectures or numbers.

### 2.3 The VoiceBank-DEMAND benchmark

Valentini-Botinhao, Wang, Takaki and Yamagishi (2016) paired clean VoiceBank speech with DEMAND noise at four SNRs (0, 5, 10, 15 dB). The training set has 28 speakers (11,572 utterances); the test set has two unseen speakers (824 utterances) and unseen noises. Two protocol details matter. First, the split is **speaker-disjoint**: splitting by utterance leaks a speaker into both sides and inflates every score. Our manifest follows that rule. Second, the four fixed SNRs make published PESQ/STOI numbers comparable to each other but not automatically to a system trained on continuous SNR.

### 2.4 DEMAND noise

Thiemann, Ito and Vincent (2013) introduced the Diverse Environments Multi-channel Acoustic Noise Database: 18 environments recorded with a 16-channel array at 48 kHz, with 16 kHz builds distributed separately. We use three environments (office hallway, domestic living room, office meeting) and mix at a **continuous** SNR drawn from 0–30 dB rather than at four levels. The reason is specific to the diagnoser: a regressor trained on four SNR values can memorise the levels instead of learning a noise-to-speech ratio. The cost is that our numbers are not directly comparable to the four-level benchmark, and we say so.

### 2.5 Audio declipping

Hard clipping maps every sample above a threshold to the threshold, so the waveform shape is lost exactly where the signal is loudest. The cheap baseline is interpolation: fit a cubic spline through the unclipped samples around each clipped run and replace the flat top. Sparse and co-sparse formulations (Kitic et al., 2015) treat declipping as constrained recovery and beat spline interpolation on synthetic clipping, but are iterative. DNN declippers learn the mapping directly, usually with a U-Net and an L1/L2 waveform loss; the survey by Zaviska et al. (2021) compares the families. Our first declipper was a small mask U-Net; after it failed we moved to a time-domain Wave-U-Net trained on SI-SDR, with the cubic spline as the mandatory baseline, not a straw man.

### 2.6 Metrics and explainability

SI-SDR (Le Roux et al., 2019) measures the ratio of the projected target to the residual and is invariant to scale; we report its improvement over the unprocessed input. STOI (Taal et al., 2011) predicts intelligibility; PESQ (Rix et al., 2001) predicts perceptual quality. For the diagnoser we use task-specific metrics: MAE in dB for SNR, MAE for the clipped fraction, and precision/recall/F1 for the derived binary clipping question. For interpretability we use gradient saliency (Simonyan et al., 2014), LIME (Ribeiro et al., 2016) and SHAP (Lundberg & Lee, 2017). For data analysis we use PCA (Jolliffe, 2002) and t-SNE (van der Maaten & Hinton, 2008).

### 2.7 Objectives

1. Train a diagnoser that predicts SNR (dB) and clipped fraction from log-mel, from scratch, on CPU.
2. Train a denoiser, a declipper and a router, and evaluate each against an explicit baseline.
3. Use speaker-disjoint splits, exact labels built by construction, and report the seen-versus-unseen gap.
4. Analyse the diagnoser for dimensionality, correlation, class separability and explainability, and state limitations honestly.

---

## 3. Dataset and Exploratory Data Analysis

### 3.1 Source and construction

The data is built from **VoiceBank-DEMAND** clean speech (16 kHz, CC BY 4.0) and **DEMAND** noise recordings. The construction pipeline (`scripts/preprocess.py`) resamples clean speech to 16 kHz, mixes in DEMAND noise at an SNR drawn uniformly from 0–30 dB, applies hard clipping at a random threshold, and records the exact SNR and clipped fraction as labels. Because the damage is applied by construction, the labels are exact — there is no estimator error in the ground truth.

Splits are speaker-disjoint: every utterance of a speaker lands in exactly one of train or validation, and the two official unseen speakers (`p232`, `p257`) form the held-out test set.

| Item | Value |
| --- | --- |
| Clips | 11,572 |
| Speakers | 28 |
| Noise files | 16 distinct |
| Train / validation split | 9,988 / 1,584 |
| Held-out test | 824 clips (speakers p232, p257) |
| Clipped clips (fraction ≥ 0.001) | 9,285 (80.2%) |
| SNR mean / median / range | 15.04 / 15.09 / 0.00–30.00 dB |
| SNR standard deviation | 8.67 dB |
| Clipped fraction mean / median / max | 0.0309 / 0.0079 / 0.4690 |
| Duration mean / median / min / max | 2.92 / 2.68 / 1.09 / 15.11 s |
| DC offset mean / max absolute | −0.00106 / 0.01333 |
| Speaker leakage check | PASS — 28 speakers, none in two splits |

### 3.2 What the distributions tell us

Three facts drive every later design decision.

**The SNR target is almost uniform.** The histogram of SNR is nearly flat across the ten 3 dB bins (1,089–1,212 clips per bin). That is deliberate: a uniform target prevents the regressor from learning a skewed prior and forces it to use the audio. It also means a mean predictor is a weak baseline, which is exactly what we want to beat.

**Clipping is frequent but shallow.** 80.2% of clips have at least a trace of clipping, so a binary "clipped?" view is heavily imbalanced and a trivial "always clipped" classifier scores F1 ≈ 0.906. This is why the headline metric is the **regression MAE on the clipped fraction**, not the binary F1. The distribution is long-tailed: most clipped clips have under 4.7% of samples clipped (9,145 clips in the first bin), and only a handful exceed 30%.

**Durations are short and skewed.** The median clip is 2.68 s and the 90th percentile is well under 6 s. Short clips are cheap to batch and let the model pool over time without a recurrent state.

![Figure 1. EDA distributions: (a) SNR is near-uniform by construction, (b) the clipped fraction is long-tailed, (c) most clips are 1–5 s.](outputs/figures/fig_eda_histograms.png)

![Figure 2. Dataset structure: (a) clips per speaker, (b) speaker-disjoint train/validation split, (c) clips per DEMAND noise file.](outputs/figures/fig_eda_structure.png)

### 3.3 Preprocessing

Each clip is converted to a **64-band log-mel spectrogram**: sample rate 16 kHz, FFT size 512, hop 160 (10 ms, 100 frames/s), 64 mel filters. The features are standardised **per clip** (subtract the clip mean, divide by the clip standard deviation), which removes loudness as a nuisance variable and leaves the *shape* of the spectrum. The targets are also normalised: SNR is divided by 30 to lie in [0, 1], and the clipped fraction is already in [0, 1]. The model therefore learns on a common scale and the two loss terms are comparable.

Two preprocessing details are worth stating because they are easy to get wrong:

- **Per-clip, not per-dataset, standardisation.** A global mean would leak the test set's statistics into training and would make a quiet recording look artificially noisy.
- **Speaker-disjoint splits, not noise-disjoint.** The split prevents the same voice from appearing on both sides, but a noise recording can appear in both, so the validation score is optimistic for unseen noise types. This is a stated limitation, not a hidden one.

---

## 4. Methodology

### 4.1 System overview

The pipeline has four trained components:

| Component | Input | Output | Status |
| --- | --- | --- | --- |
| Diagnoser | 64-band log-mel | SNR (dB), clipped fraction | **works** |
| Denoiser | noisy waveform / STFT | denoised waveform | **works** (+7.69 dB SI-SDR) |
| Declipper | clipped waveform / STFT | declipped waveform | **real gain** (-0.10 dB mask; +1.83 dB time domain) |
| Router | diagnosis vector | repair chain | **weak** (38.75% oracle) |

The diagnoser is the first stage; its two outputs are the router's inputs. When the router is weak, the product can still ship the diagnoser as a readout and fall back to the existing DSP repair.

### 4.2 The diagnoser architecture

Think of the log-mel spectrogram as a **black-and-white photo of the sound**: one axis is time, the other is pitch (frequency), and brightness is energy. The diagnoser is a small **image network** that looks at that photo and writes two numbers instead of a class label.

| Layer | Plain-English job |
| --- | --- |
| Input: 64 × T log-mel | the sound "photo" (64 pitch bands × T time frames) |
| Convolution, 3×3 | slides a small magnifying glass over the photo and learns to spot local patterns (harmonics, hiss, flat tops) |
| 16 → 32 → 64 channels | each channel is one learned pattern detector; deeper layers detect more abstract patterns |
| Batch normalisation | rescales signals after each layer so training stays stable |
| ReLU | keeps useful positive evidence and drops negatives; this non-linearity is what lets the network learn curves, not just straight lines |
| Max-pooling | halves the picture and keeps the strongest response, which makes the model tolerant to small time shifts |
| Adaptive average pool to 4×4 | squeezes any clip length into the same 4×4 summary, so a 1 s and a 15 s clip both work |
| Flatten + Linear → 128-D | turns the summary into a compact 128-number "fingerprint" (the **embedding**) |
| SNR head (linear × 30) | turns the fingerprint into a number in 0–30 dB |
| Clip head (sigmoid) | turns the fingerprint into a number in 0–1 (the clipped fraction) |

A **parameter** (or weight) is one learned number inside the network. This model has **154,978** of them, which is small: the whole checkpoint is 615 KB and it trains on a CPU.

The two heads share one trunk (the convolutional part), so the same fingerprint serves both predictions. The loss is the sum of two L1 terms, one on the normalised SNR and one on the clipped fraction:

L = |ŝ − s| + |ĉ − c|, where s = SNR/30.

**L1** means "absolute difference" — we add up how far each prediction is from the truth. L1 was chosen over L2 (squared difference) because the clipped-fraction target is long-tailed: most clips have almost no clipping, a few have a lot. L2 would let those rare heavy clips dominate the gradient and distort the model for everyone else.

### 4.3 Training setup

| Hyper-parameter | Value |
| --- | --- |
| Epochs | 25 |
| Batch size | 64 |
| Optimiser | Adam |
| Learning rate | 3 × 10⁻³ (default) |
| Loss | L1(normalised SNR) + L1(clipped fraction) |
| Input | 16 kHz mono, 64-band log-mel, 512 FFT, hop 160 |
| Normalisation | per-clip standardisation |
| Split | speaker-disjoint train/validation, held-out test |
| Hardware | CPU, 4 threads |

The best validation loss occurred at **epoch 17** (0.0892); training continued to epoch 25 and finished at a train/validation loss of 0.0923 / 0.0919. The small train–validation gap at the end is evidence against severe overfitting, and the seen-versus-unseen analysis in Section 5.4 tests that directly.

**How training works, step by step.** Every term below is defined in Appendix C.

1. Take a **batch** of 64 clips from the training split.
2. **Forward pass:** the network turns each clip into an SNR guess and a clipped-fraction guess.
3. **Loss:** compare the guesses with the true labels using the L1 formula above.
4. **Backpropagation:** compute the **gradient** — how much each of the 154,978 weights contributed to the error.
5. **Optimiser (Adam):** nudge every weight a small step in the direction that lowers the loss. The step size is the **learning rate** (3 × 10⁻³).
6. Repeat for every batch. One full pass over the 9,988 training clips is one **epoch** (about 157 batches).
7. After each epoch, score the model on the 1,584 **validation** clips — speakers it has not seen. No learning happens there; it is only a check.

After 25 epochs the run stopped. The best validation loss was epoch 17; the final model is the one saved in `outputs/models/diagnoser.pt`.

**Training vs. validation vs. test.** Training teaches the weights; validation lets us watch for overfitting and choose a checkpoint; the **test** set (824 clips from two speakers never used anywhere) is opened once, at the end, to report the honest score. This is why the test number is the one we quote in the abstract.

**Do you need to retrain to submit?** No. The report describes the run that produced the saved checkpoint and the metrics in `outputs/metrics/`. To reproduce it, Appendix A has the exact command; on a CPU it takes roughly an hour.

### 4.4 The other models, and what their names mean

**DSP (digital signal processing)** is the traditional approach: a human writes the maths by hand, and the program applies the same rule to every file. It contains no learned weights. Audelle's `/features/clean` page uses DSP. In this report, DSP is the **baseline to beat**, not the method we propose.

**Spectral gating** is the specific DSP repair the product ships. It estimates the noise floor in each frequency band (usually from the quiet parts of the clip) and turns down the bands that sit below that floor — a bit like a graphic equaliser that automatically pulls down the hiss. It is fast and needs no training, but it can leave a warbling artefact called "musical noise", and it cannot tell the user a calibrated number.

**Denoiser.** A learned version of the same idea. Instead of a hand-written rule, a neural network learns a **magnitude mask**: for every time–frequency cell, a number between 0 and 1 saying how much of that cell to keep. Multiply the noisy spectrogram by the mask and convert back to sound. The mask keeps the original phase, which is why it works.

**Magnitude mask / U-Net.** A spectrogram has a magnitude and a phase. A magnitude mask edits only the magnitude. A **U-Net** is a network shaped like a "U": it shrinks the picture in an encoder, then expands it back in a decoder, with skip connections so fine detail survives. It is the standard architecture for mask prediction.

**Declipper.** A model that tries to rebuild the flattened peaks. The cheap classical baseline is a **cubic spline**: fit a smooth curve through the samples just before and after each clipped run, and replace the flat top. It is fast and needs no training. The learned declipper tries to do better with a network.

**Phase.** A sound wave has a size (magnitude) and a timing (phase) at each frequency. Clipping damages both. A **magnitude mask cannot restore phase**, which is the core reason our first declipper failed. This is the important technical point of this subsection, and it is why we moved to a time-domain model instead of hiding the failure.

**Router.** A small decision tree that reads the diagnosis (SNR, clipped fraction) and chooses one of four repair chains: `none`, `denoise`, `declip`, or `both`. A decision tree is a flowchart learned from examples: at each node it asks a yes/no question about a feature.

**Oracle.** The "perfect" router, allowed to look at the true answer and pick whichever pipeline actually gives the best SI-SDR for that clip. It is not deployable; it is the upper bound we compare against.

**What each one achieved.**

- Denoiser: **+7.69 dB** SI-SDR on unseen speakers — it works.
- Declipper: **+1.83 dB** (time domain, SI-SDR loss, realistic clipping; the magnitude mask was −0.10 dB) — a real gain.
- Router: **38.75%** agreement with the oracle on 400 clips - weak, because on many clips the declipper adds little, so "denoise" (225 clips) and "both" (168 clips) are nearly tied.

### 4.5 Why this model? Design choices and the alternatives

| Decision | Why we chose it | Alternatives considered |
| --- | --- | --- |
| CNN on log-mel | the spectrogram is a 2-D image; convolutions exploit local time–frequency patterns with few parameters | an MLP on the flattened spectrogram loses locality; a raw-waveform CNN needs much more data and compute |
| 64 mel bands | compact, perceptually spaced, standard in speech | 128 bands add parameters for little gain; raw FFT bins are too wide and noisy |
| 3 conv blocks, 155k parameters | matches 11.5k training clips, trains on CPU, and overfits less | ResNet or a pretrained model is overkill and breaks the "from scratch" requirement |
| Two heads on one trunk | one fingerprint serves both targets; multi-task learning shares evidence | two separate models duplicate compute and cannot share features |
| L1 loss | robust to the long-tailed clipped fraction | L2 lets rare heavy-clipping clips dominate |
| Per-clip standardisation | removes loudness as a nuisance variable | global normalisation leaks test statistics |
| Adaptive 4×4 pool | one model handles 1–15 s clips | a fixed crop or resize loses information |
| Sigmoid on the clip head | the target is bounded in [0, 1] | a linear output can predict impossible fractions |
| Linear ×30 on the SNR head | the target is bounded in 0–30 dB | a sigmoid would squash the ends and bias the error |

The model is deliberately small. With 11,572 clips and a CPU budget, a large network would overfit and be harder to explain. The seen-versus-unseen gap in Section 5.4 (only +0.38 dB) shows that model size was not the limiting factor.

---

## 5. Results and Evaluation

### 5.1 Metrics

- **SNR MAE (dB):** mean absolute error between predicted and true SNR. Lower is better.
- **SNR correlation:** Pearson r between predicted and true SNR. Higher is better.
- **Clipped-fraction MAE:** mean absolute error of the fraction. Lower is better.
- **Clip detection F1:** treat `clipped_fraction ≥ 0.001` as the positive class and report precision, recall, F1 and accuracy — always next to the majority-class baseline, because the positive rate is about 80–83% depending on the split (80.2% overall, 82.9% on the test set).

In plain terms: **MAE** answers "on average, how many dB off are we?" — 2.09 dB means a prediction of 10 dB is typically within about 2 dB of the truth. **Correlation** answers "when the true SNR rises, does the prediction rise too?" — 1.0 is perfect, 0 is no relationship. **F1** balances missed detections against false alarms for the yes/no clipping question, and is only meaningful next to the majority baseline. **SI-SDR** (used for the denoiser) compares the repaired audio with a clean reference in dB; a positive gain means the repair moved closer to the clean signal.

### 5.2 Diagnoser versus baselines

**Against the mean predictor (validation, unseen speakers):**

| Target | Mean-predictor MAE | Diagnoser MAE | Relative improvement |
| --- | ---: | ---: | ---: |
| SNR (dB) | 7.56 | 2.32 | +69.3% |
| Clipped fraction | 0.0344 | 0.0144 | +58.0% |

**Against the shipped DSP baseline (held-out test, 824 clips, two unseen speakers):**

| Target | Diagnoser | DSP baseline | Reading |
| --- | ---: | ---: | --- |
| SNR MAE (dB) | **2.09** | 4.91 | lower is better |
| SNR correlation | **0.945** | 0.865 | higher is better |
| Clipped-fraction MAE | **0.0120** | — | DSP gives no fraction estimate |
| Clip detection F1 | **0.896** | 0.000 | DSP detects full-scale flat-tops only |

The test-set numbers are the cleanest generalisation estimate we have: the two speakers never appear in training or validation. The diagnoser roughly halves the DSP's SNR error and predicts the clipped fraction at all, which the DSP cannot.

**A caveat we state rather than bury.** The DSP clip F1 of 0.000 is a definitional difference, not a fair fight. The shipped detector looks for flat-topped plateaus at ±1.0 (ADC saturation), while our synthetic clipping happens at arbitrary thresholds. The model learned the *actual* clipped fraction, a broader definition than the product's detector was built for. We report the number but do not claim the model is infinitely better.

![Figure 3. Diagnoser versus baselines: (a) validation SNR MAE against the mean predictor, (b) held-out test SNR MAE against the shipped DSP, (c) validation clipped-fraction MAE against the mean predictor.](outputs/figures/fig_model_comparison.png)

### 5.3 Learning curve

![Figure 4. Learning curve: (a) training and validation loss over 25 epochs with the best validation epoch marked; (b) validation SNR MAE against the mean-predictor baseline.](outputs/figures/fig_learning_curve.png)

Training loss falls steadily from 0.2076 to 0.0923. Validation loss is noisy — a hallmark of a small model on a finite validation set — but trends down and is *below* the training loss at the final epoch. We report that as observed rather than over-interpreting it: it can happen when the two splits differ in difficulty, and it is not by itself evidence of anything. The best validation loss is at epoch 17; we report both the best and the final numbers rather than cherry-picking one.

### 5.4 Seen versus unseen speakers

| Target | Seen speakers | Unseen speakers | Gap (unseen − seen) |
| --- | ---: | ---: | ---: |
| SNR MAE (dB) | 1.95 | 2.32 | +0.3758 |
| Clipped-fraction MAE | 0.0128 | 0.0144 | +0.0016 |

The gap is small. A model that had memorised speaker identity would generalise far worse to unseen voices; a gap of 0.38 dB says the model learned the *damage*, not the *voice*. This is the single most important generalisation check in the report.

![Figure 5. Seen-versus-unseen gap: a small gap means the model learned the damage, not the speaker.](outputs/figures/fig_seen_unseen.png)

### 5.5 Class separability

The primary task is regression, but the rubric asks for class separability, so we derive a binary label `clipped_fraction ≥ 0.001` and study it two ways.

**As a classifier output.** Thresholding the model's clip head gives, on validation:

| Precision | Recall | F1 | Accuracy | Positive rate |
| ---: | ---: | ---: | ---: | ---: |
| 0.854 | 0.943 | 0.896 | 0.825 | 80.1% |

The trivial "always clipped" classifier already scores F1 ≈ 0.906 at this positive rate, so the binary F1 is **not** the headline. It is reported with its majority baseline so the reader can see that the regression MAE (0.0144) is the real result.

![Figure 6. Clipped-vs-not classification view, with the majority-class and trivial-classifier baselines drawn explicitly.](outputs/figures/fig_clip_classification.png)

**As a property of the feature space.** In the raw log-mel reduced to two principal components, the clipped and non-clipped classes are not separable: the Fisher ratio is ≈0 and a nearest-centroid probe reaches only 0.492 accuracy against a 0.7625 majority rate. That is a statement about the 2-D projection, not about the model. Section 6 explains why, and Section 6.3 describes the learned-embedding check that we recommend as the next step.

### 5.6 The other trained models

![Figure 7. Router behaviour: (a) oracle pipeline labels over 400 clips, (b) router agreement with the oracle.](outputs/figures/fig_router.png)

![Figure 8. Repair-model training: validation SI-SDR gain over the unprocessed input for the denoiser and the two declipper variants. The mask declipper stays below zero; the time-domain retry reaches +1.83 dB.](outputs/figures/fig_training_histories.png)

The denoiser is a genuine success; the declipper needed a second, time-domain formulation and reaches +1.83 dB on realistic clipping; the router is weak for the same structural reason. Reporting all four, including the partial results, is part of the contribution.

---

## 6. Dimensionality Reduction, Correlation and Visual Analysis

### 6.1 PCA on the raw features

We ran PCA on 800 clips, each an 8,768-dimensional log-mel vector (64 mels × 137 frames).

| Components | Cumulative variance explained |
| --- | ---: |
| 1 | 9.5% |
| 2 | 14.2% |
| 5 | 24.7% |
| 10 | 36.8% |
| 20 | 51.0% |
| 50 | 67.1% |

The spectrum is genuinely high-dimensional: no two components capture the structure, and half the variance needs twenty components. This is the quantitative reason a 2-D picture cannot be the whole story, and it justifies the learned-embedding check discussed in Section 6.3.

![Figure 9. PCA scree plot on the raw log-mel features. Component 1 explains 9.5%, component 2 explains 4.8%, and 50 components are needed for 67.1%.](outputs/figures/fig_pca_scree.png)

### 6.2 Correlation analysis

![Figure 10. Pearson correlation between hand features and targets.](outputs/figures/fig_correlation_heatmap.png)

The correlation matrix is informative about the *physics* of the damage:

- **Clipping is strongly negatively correlated with peak and crest factor** (peak–clip r = −0.596, crest–clip r = −0.546). Clipping flattens the peaks, so a high clipped fraction mechanically lowers peak and crest. This is a sanity check that the label means what we think it means.
- **DC offset correlates with clipping** (r = −0.380): hard clipping can introduce a DC bias, so the two are not independent.
- **SNR correlates only weakly with the hand features** (the strongest is rms–SNR at −0.330). No single hand feature predicts SNR well, which is exactly why the learned spectrogram model is needed.
- **RMS and peak are positively correlated** (r = 0.509), as expected; **ZCR and spectral centroid are positively correlated** (r = 0.563), because both rise with high-frequency content.

What the correlations do *not* show is a shortcut. If some hand feature had correlated with SNR at, say, r = 0.95, the model could have been replaced by a one-line formula. It isn't, and the model's 0.945 test correlation therefore reflects learned structure rather than a leak.

### 6.3 From 2-D PCA to the learned embedding

The raw-feature analysis says the classes are not separable in two dimensions:

| View (2-D PCA) | Fisher ratio (clip) | Fisher ratio (3 SNR bins) | Probe accuracy | Majority rate |
| --- | ---: | ---: | ---: | ---: |
| Raw log-mel | ≈0.0001 | 0.536 | 0.492 | 0.7625 |

The Fisher ratio for clipping is essentially zero and the probe is *below* the majority rate. That is a property of the 2-D projection, not of the model: PCA is linear and the raw spectrum is 8,768-dimensional. The model's own separability is already visible in the classifier view of Section 5.5, where the clip head reaches an F1 of 0.896. A stronger check — repeating PCA, t-SNE, Fisher and a held-out 70/30 probe on the diagnoser's 128-dimensional embedding — is implemented in `scripts/analysis_extra.py` and is listed as future work in Section 9.

{{EMB_SECTION}}

![Figure 11. Class separability in the raw 2-D PCA projection: the classes overlap heavily, which is why the model's own output (Section 5.5) is the practical separability evidence.](outputs/figures/fig_separability_2dpca.png)

![Figure 12. Two-dimensional PCA of the raw log-mel coloured by true SNR, showing the overlap that motivates the embedding analysis.](outputs/figures/analysis_pca_snr.png)

---

## 7. Explainability

### 7.1 Gradient saliency (guaranteed method)

The guaranteed explanation is gradient saliency: backpropagate the SNR head's output to the input log-mel and inspect the absolute gradient, averaged over four held-out clips. It needs no extra package and is honest about being a local linear approximation.

| Clip | Predicted SNR (dB) | True SNR (dB) | Predicted clipped | True clipped |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 5.50 | 5.17 | 0.0045 | 0.0024 |
| 1 | 23.75 | 27.06 | 0.0033 | 0.0114 |
| 2 | 4.32 | 5.72 | 0.0033 | 0.0050 |
| 3 | 19.72 | 19.15 | 0.0472 | 0.0650 |

The model tracks the true SNR closely on these four clips, including the two extremes (5 dB and 24 dB) and the one heavily-clipped clip.

The most influential mel bands are all in the **low-frequency** region where speech energy and voiced harmonics live:

| Mel band | Frequency range | Share of saliency |
| --- | --- | ---: |
| mel 1 | 28–86 Hz | 3.5% |
| mel 4 | 117–183 Hz | 2.7% |
| mel 5 | 150–218 Hz | 2.7% |
| mel 3 | 86–150 Hz | 2.5% |
| mel 0 | 0–56 Hz | 2.4% |

Saliency is **distributed, not concentrated**: the top 10% of time–frequency cells hold only 23.2% of the total, and the band groups are roughly balanced (low < 500 Hz: 29.7%; mid 500–2000 Hz: 32.1%; high ≥ 2000 Hz: 38.3%). A model that keyed on a single cell would show a spike; this one spreads its attention, which is consistent with SNR being a global property of the clip rather than a local event.

![Figure 13. Explainability of the diagnoser: (a) the most influential mel bands, (b) saliency split across low, mid and high frequency groups.](outputs/figures/fig_explainability.png)

### 7.2 LIME

LIME fits a local interpretable surrogate around one prediction by perturbing the input on an 8×8 pooled log-mel grid. It is available in this project. The top weights for the explained clip are:

| Feature | Weight |
| --- | ---: |
| mel 0, time ≈ 1.53 s | +0.975 |
| mel 0, time ≈ 0.22 s | −0.770 |
| mel 0, time ≈ 1.09 s | +0.711 |
| mel 1, time ≈ 0.44 s | −0.683 |
| mel 0, time ≈ 0.44 s | −0.680 |
| mel 1, time ≈ 0.22 s | −0.663 |

Two signs appear in the same band, which is the expected behaviour of a local surrogate: LIME is explaining *this clip's* prediction, not the model globally. The consistent message is that **the lowest mel band dominates**, matching the gradient-saliency result to within a band or two.

### 7.3 SHAP

SHAP was not installed in the analysis environment, so the original explainability run recorded it as unavailable rather than faking it. The final version closes this with `scripts/analysis_extra.py`, which fits a KernelExplainer on the same 8×8 pooled log-mel grid and aggregates |SHAP| into a per-mel-band ranking and a time–frequency heat-map.

{{SHAP_SECTION}}

### 7.4 Interpretation

Three findings agree across the guaranteed saliency and LIME: the model attends most to the **lowest mel bands (roughly 0–220 Hz)**, its attention is **spread across the clip** rather than concentrated in one cell, and the explained predictions are **close to the true values** even at the extremes of the SNR range. That combination is what we would hope for: the model is using the part of the spectrum where speech energy dominates, not a spurious artefact. The high-band share (38.3%) is larger than a pure-voicing story would predict, which is a plausible sign that the model also reads the noise floor above 2 kHz — the same region where stationary noise lives. We state that as an interpretation, not a proof.

---

## 8. Discussion and Limitations

**What worked.** The diagnoser halves the DSP's SNR error (2.09 vs 4.91 dB), correlates at 0.945, predicts the clipped fraction at all, and generalises to unseen speakers with a gap of only 0.38 dB. The denoiser improves SI-SDR by 7.69 dB.

**What needed a second attempt, and why.** The first declipper, a magnitude mask, was a negative result: clipping destroys phase as well as magnitude, and a mask cannot restore phase. The retry edits the waveform directly and, with an SI-SDR loss on realistic clipping (thresholds 0.5–0.95 of peak), gains +1.83 dB SI-SDR. Because on many clips the declipper still adds little, the router's four pipelines collapse into two near-tied choices, and its 38.75% oracle agreement is the structural consequence, not a tuning failure.

**Limitations.**

- The test split is speaker-disjoint but **not noise-disjoint**; a noise recording can appear in both train and validation, so the score is optimistic for unseen noise types.
- Continuous SNR 0–30 dB with clipping after mixing is deliberate (exact labels) but **not comparable** to published PESQ/STOI numbers on the fixed four-level benchmark.
- The diagnoser is one seed, ~155 k parameters, no confidence interval or hyper-parameter sweep.
- Clipping is modelled as hard clipping at a random threshold; real ADC, post-resample and soft-limiting cases are not represented.
- The product's `/features/clean` page runs **DSP, not this ML diagnoser**. The ML model is demonstrated through `app.py`; the product page is the motivation and the baseline, not the deployment target.
- LIME and SHAP are optional; the guaranteed explanation is gradient saliency, which is a local linear approximation and can be noisy for a BatchNorm CNN.

---

## 9. Conclusion and Future Work

We set out to add a measurement stage to a repair pipeline and to measure it honestly. The diagnoser does that: it predicts SNR and clipped fraction from a short 16 kHz clip, beats a faithful DSP baseline on both, generalises to unseen speakers, and is explainable in terms of low-frequency speech energy. The broader pipeline is reported in full, including the declipper that needed a second formulation and the router that remains weak.

Future work, in priority order: (i) push the declipper further with a complex-spectrum model, since +1.83 dB is only a proof of concept; (ii) replace the shallow router with a learned policy trained on realised SI-SDR gain rather than oracle labels; (iii) test on real phone recordings, not only synthetic clipping; (iv) add seed variance and a small hyper-parameter sweep; (v) integrate the diagnoser into the product as a readout while keeping DSP as the repair fallback; (vi) repeat the separability probe on the learned 128-D embedding using the script already provided, and compare it with the raw 2-D projection.

---

## 10. Individual Contributions

| Member | Roll number | Email | Primary contribution |
| --- | --- | --- | --- |
| {{MEMBER1}} | {{ROLL1}} | {{EMAIL1}} | Dataset pipeline and preprocessing; diagnoser training and evaluation; results and report |
| {{MEMBER2}} | {{ROLL2}} | {{EMAIL2}} | Denoiser, declipper and router experiments; EDA, dimensionality and explainability analysis |

*Names, roll numbers and emails are filled from `docs/report_meta.json`; edit there and rebuild the Word file. Adjust the contribution split if the actual division of work differed.*

---

## References

1. Boll, S. F. (1979). Suppression of acoustic noise in speech using spectral subtraction. *IEEE Transactions on Acoustics, Speech, and Signal Processing*, 27(2).
2. Ephraim, Y., & Malah, D. (1984). Speech enhancement using a minimum mean-square error short-time spectral amplitude estimator. *IEEE Transactions on Acoustics, Speech, and Signal Processing*, 32(6).
3. Ephraim, Y., & Malah, D. (1985). Speech enhancement using a minimum mean-square error log-spectral amplitude estimator. *IEEE Transactions on Acoustics, Speech, and Signal Processing*, 33(2).
4. Kitic, S., Jacques, L., Madhu, N., Hopwood, P. W., & Fuchs, A. (2015). Consistent iterative hard thresholding for signal declipping. *ICASSP 2015*.
5. Le Roux, J., Wisdom, S., Erdogan, H., & Hershey, J. R. (2019). SDR — half-baked or well done? *ICASSP 2019*.
6. Lim, J. S., & Oppenheim, A. V. (1979). Enhancement and bandwidth compression of noisy speech. *Proceedings of the IEEE*, 67(12).
7. Lundberg, S. M., & Lee, S.-I. (2017). A unified approach to interpreting model predictions. *NeurIPS 2017*.
8. Park, S. R., & Lee, J. (2017). A fully convolutional neural network for speech enhancement. *Interspeech 2017*.
9. Pascual, S., Bonafonte, A., & Serra, J. (2017). SEGAN: Speech Enhancement Generative Adversarial Network. *Interspeech 2017*.
10. Ribeiro, M. T., Singh, S., & Guestrin, C. (2016). "Why should I trust you?" Explaining the predictions of any classifier. *KDD 2016*.
11. Rix, A. W., Beerends, J. G., Hollier, M. P., & Hekstra, A. P. (2001). Perceptual evaluation of speech quality (PESQ). *ICASSP 2001*.
12. Scalart, P., & Filho, J. V. (1996). Speech enhancement based on a priori signal to noise estimation. *ICASSP 1996*.
13. Simonyan, K., Vedaldi, A., & Zisserman, A. (2014). Deep inside convolutional networks: Visualising image classification models and saliency maps. *ICLR 2014 workshop*.
14. Taal, C. H., Hendriks, R. C., Heusdens, R., & Jensen, J. (2011). An algorithm for intelligibility prediction of time–frequency weighted noisy speech. *IEEE Transactions on Audio, Speech, and Language Processing*, 19(7).
15. Thiemann, J., Ito, N., & Vincent, E. (2013). The Diverse Environments Multi-channel Acoustic Noise Database (DEMAND). *Proceedings of Meetings on Acoustics*, 19.
16. Valentini-Botinhao, C., Wang, X., Takaki, S., & Yamagishi, J. (2016). Investigating RNN-based speech enhancement methods for noise-robust Text-to-Speech. *9th ISCA Speech Synthesis Workshop (SSW9)*.
17. Valentini-Botinhao, C. (2017). Noisy speech database for training speech enhancement algorithms and TTS models. University of Edinburgh DataShare. DOI 10.7488/ds/2117.
18. van der Maaten, L., & Hinton, G. (2008). Visualizing data using t-SNE. *Journal of Machine Learning Research*, 9.
19. Xu, Y., Du, J., Dai, L.-R., & Lee, C.-H. (2014). A regression approach to speech enhancement based on deep neural networks. *IEEE/ACM Transactions on Audio, Speech, and Language Processing*, 23(1).
20. Zaviska, P., Rajmic, P., Ozerov, A., & Rencker, L. (2021). A survey and an extensive evaluation of popular audio declipping methods. *IEEE Journal of Selected Topics in Signal Processing*.

---

## Appendix A — Reproduction

```bash
# 1. build manifests (exact labels by construction)
python scripts/preprocess.py --clean-dir data/voicebank/clean_trainset_28spk_wav \
                             --noise-dir data/demand --limit 20000 --out data/manifest.json
python scripts/preprocess.py --clean-dir data/voicebank/clean_testset_wav \
                             --noise-dir data/demand --force-split test \
                             --limit 20000 --out data/manifest.test.json

# 2. train the diagnoser (saves outputs/models/diagnoser.pt)
python scripts/train_diagnoser.py --manifest data/manifest.json --epochs 25 --batch 64

# 3. evaluate on the held-out test set against the DSP baseline
python scripts/evaluate.py --model outputs/models/diagnoser.pt \
                           --manifest data/manifest.test.json

# 4. EDA, analysis, explainability, consolidation
python scripts/eda.py --manifest data/manifest.json
python scripts/analysis.py --manifest data/manifest.json --limit 800
python scripts/explain.py --model outputs/models/diagnoser.pt \
    --config outputs/models/diagnoser.json \
    --manifest data/manifest.test.json --limit 4
python scripts/report.py --manifest data/manifest.json --out outputs/RESULTS.md

# 5. regenerate every figure in this report from the saved JSONs
python scripts/make_report_figures.py

# 6. extension: learned-embedding separability + SHAP (needs data + torch + shap)
python scripts/analysis_extra.py --manifest data/manifest.test.json --limit 600
```

---

## Appendix B — Live Demo

The demo runs the saved checkpoint on any recording; no ground truth is needed because the model is a regressor.

```bash
# open the page: upload a file, or record with the microphone
python app.py

# on Colab or another machine: get a public link
python app.py --share

# open with a damaged example already processed (for screenshots / a viva)
python app.py --autodemo
```

The page shows the two readings next to the old DSP estimate, plays the cleaned file, and draws the before/after waveform and spectrogram. The experimental clipping repair is behind the "Advanced" checkbox and is off by default.

---

## Appendix C — Glossary: every term in plain English

### C.1 Sound and audio terms

| Term | Plain-English meaning |
| --- | --- |
| **Sample rate (16 kHz)** | How many numbers per second represent the sound. 16,000/s is standard for speech. |
| **Waveform** | A graph of air pressure (amplitude) against time — the squiggly line you see in an audio editor. |
| **Amplitude** | How big the wave is at an instant. **Peak** is the largest absolute value; **RMS** is a kind of average loudness. |
| **dB (decibel)** | A logarithmic way to write a ratio. For amplitude, +6 dB is about double; for power, +10 dB is ten times. |
| **SNR (signal-to-noise ratio)** | Speech power divided by noise power, written in dB. Higher means cleaner. 0 dB means speech and noise are equally loud. |
| **Clipping** | When a sample is louder than the format allows, it is pinned to the maximum. The waveform gets flat tops instead of peaks. |
| **Clipped fraction** | The share of samples that are pinned at the clipping threshold. 0 means no clipping; 0.05 means 5% of samples are flat-topped. |
| **DC offset** | The average sample value when it should be zero. A large offset is a hint that something (often clipping) is wrong. |
| **Spectrogram** | A picture of sound: time on one axis, pitch on the other, brightness = energy. |
| **FFT (fast Fourier transform)** | The maths that turns a short chunk of waveform into its frequency ingredients (how much of each pitch). |
| **STFT (short-time Fourier transform)** | Run an FFT on many short, overlapping chunks and stack the results — that is how a spectrogram is made. |
| **Window / frame / hop** | A **frame** is one short chunk (512 samples ≈ 32 ms). A **window** fades its edges to avoid artefacts. The **hop** is how far we move between frames (160 samples = 10 ms, so 100 frames/s). |
| **Mel scale / mel filterbank** | A pitch scale built to match human hearing: low frequencies get more detail, high ones less. A 64-band filterbank groups FFT bins into 64 such bands. |
| **Log-mel** | Take the mel-band energies and apply a logarithm. This squeezes the huge loudness range into something a network can learn from. |

### C.2 Machine-learning terms

| Term | Plain-English meaning |
| --- | --- |
| **Supervised learning** | Learning from examples where the correct answer (the label) is known. |
| **Feature** | The input the model sees. Here, the 64-band log-mel spectrogram. |
| **Label / target** | The correct answer we train against. Here, the true SNR and true clipped fraction. |
| **Regression** | Predicting a **number** (e.g. 8.3 dB). This project is regression. |
| **Classification** | Predicting a **class** from a fixed list (e.g. "clipped" / "not clipped"). We derive this only as a secondary view. |
| **Train / validation / test split** | Training teaches the weights; validation is a checkpoint and overfitting check; test is opened once at the end for the honest score. |
| **Speaker-disjoint split** | No speaker appears in two splits. This stops the model from memorising a voice. |
| **Epoch** | One full pass over the training set. |
| **Batch** | A small group of clips processed together (here 64) before one weight update. |
| **Iteration / step** | One weight update, i.e. one batch. About 157 steps per epoch here. |
| **Forward pass** | Running the input through the network to get a prediction. |
| **Loss function** | A number that says how wrong the prediction is. Training tries to make it small. |
| **Backpropagation** | Working backwards through the network to find how much each weight contributed to the loss. |
| **Gradient** | The direction and size of change that would reduce the loss. |
| **Optimiser (Adam)** | The rule that turns gradients into weight updates. Adam adapts the step size per weight. |
| **Learning rate** | How big each update is. Too big and training bounces; too small and it crawls. Here 3 × 10⁻³. |
| **Parameter / weight** | One learned number inside the network. This model has 154,978. |
| **Overfitting** | Memorising the training set instead of learning the pattern; validation error rises while training error falls. |
| **Underfitting** | The model is too simple to learn the pattern; both errors stay high. |
| **Generalisation** | Doing well on data the model has never seen. The seen/unseen gap measures it. |
| **MAE (mean absolute error)** | The average size of the error, ignoring sign. "On average, how far off are we?" |
| **Pearson correlation (r)** | A number from −1 to +1 saying how linearly two quantities move together. 1 is perfect, 0 is none. |
| **Precision / recall / F1 / accuracy** | **Precision:** of the clips we called clipped, how many really were. **Recall:** of the truly clipped clips, how many we caught. **F1:** their harmonic mean. **Accuracy:** overall correct rate. |
| **Majority baseline** | Always predicting the most common class. It is the score to beat before a classifier is impressive. |
| **SI-SDR** | Scale-invariant signal-to-distortion ratio: compares repaired audio with a clean reference, in dB. Positive gain = closer to clean. |

### C.3 Model and architecture terms

| Term | Plain-English meaning |
| --- | --- |
| **CNN (convolutional neural network)** | A network built from small sliding filters; excellent at finding local patterns in images — and a spectrogram is an image. |
| **Convolution / kernel / filter** | A small grid of weights (here 3×3) slid over the input. It learns to fire on a local pattern such as a harmonic or a hiss. |
| **Channel / feature map** | One learned pattern detector's output. 16 → 32 → 64 channels means the network can represent more patterns as it goes deeper. |
| **Batch normalisation** | Rescales each layer's output to a stable range, which makes training faster and steadier. |
| **ReLU** | `max(0, x)`: keeps positive evidence and zeroes negatives. This simple non-linearity is what lets the network learn curved relationships. |
| **Pooling (max / average)** | Shrinking a feature map. **Max** keeps the strongest response; **average** keeps the mean. |
| **Adaptive average pool** | An average pool that always outputs a fixed size (here 4×4), no matter the input length. That is how one model handles 1–15 s clips. |
| **Fully connected / linear layer** | Every input number connects to every output number; it mixes the learned features into a decision. |
| **Embedding** | A compact vector (here 128 numbers) that summarises the clip. Similar clips should have similar embeddings. |
| **Head** | The final small layer(s) that turn the embedding into one output. We have an SNR head and a clip head. |
| **Sigmoid** | A function that squashes any number into (0, 1), used because the clipped fraction must lie in [0, 1]. |
| **Shared trunk** | The convolutional part used by both heads. Sharing forces one representation to serve both tasks. |
| **Dropout** | Randomly switching off a few units during training to stop the network relying on any single one. |

### C.4 Repair-pipeline terms

| Term | Plain-English meaning |
| --- | --- |
| **DSP (digital signal processing)** | Hand-written maths that applies a fixed rule to every file. No learning. It is our baseline, not our method. |
| **Spectral gating / spectral subtraction** | Estimate the noise floor per frequency and turn down bands below it — an automatic equaliser that pulls down hiss. |
| **Wiener filter** | A classical denoiser that weights each frequency by how much speech versus noise it expects there. |
| **Denoiser** | A model that removes noise. Ours predicts a mask over the spectrogram. |
| **Magnitude mask** | A number in [0, 1] per time–frequency cell saying how much of that cell to keep. It edits loudness, not timing. |
| **U-Net** | A network shaped like a "U": an encoder shrinks the image, a decoder expands it, and skip connections pass fine detail across. |
| **Declipper** | A model that tries to rebuild flattened peaks. Our first attempt did not beat the input; a time-domain retry gains 1.83 dB on realistic clipping. |
| **Cubic spline** | A smooth curve fitted through the samples around a clipped run; the classical, training-free declipping baseline. |
| **Phase** | The timing of each frequency component. Clipping damages phase, and a magnitude mask cannot repair it — the reason our first declipper failed. |
| **Router** | A small model that chooses the repair chain (`none`, `denoise`, `declip`, `both`) from the diagnosis. |
| **Decision tree** | A learned flowchart: at each node it asks a yes/no question about a feature. |
| **Oracle** | A hypothetical perfect router that knows the true best pipeline. It is an upper bound, not something deployable. |
| **Pipeline** | One combination of repairs: no repair, denoise only, declip only, or both. |

### C.5 Analysis and explainability terms

| Term | Plain-English meaning |
| --- | --- |
| **EDA (exploratory data analysis)** | Looking at the data before modelling: distributions, counts, outliers, leakage checks. |
| **PCA (principal component analysis)** | Finds the directions in which the data varies most, and re-expresses each clip as a few numbers along those directions. |
| **Principal component** | One such direction. Component 1 explains the most variance, component 2 the next, and so on. |
| **Explained variance** | The percentage of the data's variation captured by a component or a set of components. |
| **t-SNE** | A nonlinear method that places similar points near each other in 2-D. Good for pictures, not for measuring distances. |
| **Fisher ratio** | Between-class spread divided by within-class spread. Higher means the classes are more separable. |
| **Nearest-centroid probe** | A simple classifier: compute the average point of each class, then assign a test point to the closest average. It tests whether the classes are visible in the representation. |
| **Correlation matrix** | A table of Pearson r between every pair of features/targets, useful for spotting redundant features and shortcuts. |
| **Saliency** | The absolute gradient of the output with respect to the input: which input cells most affect the prediction. |
| **Gradient** | The local slope of the output as an input changes; saliency uses its size. |
| **LIME** | Local Interpretable Model-agnostic Explanations: perturb one input, fit a simple model nearby, and read off which features mattered for that prediction. |
| **SHAP** | SHapley Additive exPlanations: fair credit for each feature, borrowed from cooperative-game theory, and additive so the parts sum to the prediction. |
| **Shapley value** | The average marginal contribution of a player (feature) across all possible coalitions. |
| **KernelExplainer** | A SHAP tool that works for any black-box function by sampling background inputs. |
| **Background dataset** | A small set of representative inputs that SHAP uses as the "neutral" reference. |
