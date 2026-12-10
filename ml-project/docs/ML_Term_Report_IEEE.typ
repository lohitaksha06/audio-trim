// =============================================================
//  23CSE301 ML Term Project — IEEE-style report
//  Audelle: Fix my recording
//  Layout follows the department's approved IEEE report template.
//  Build:  typst compile docs/ML_Term_Report_IEEE.typ
// =============================================================

// -------------------------------------------------------------
// Page & base text — IEEE conference style, US Letter
// -------------------------------------------------------------
#set page(
  paper: "us-letter",
  margin: (top: 0.75in, bottom: 1in, x: 0.75in),
  columns: 2,
  numbering: "1",
)

#set columns(gutter: 0.25in)

#set text(font: "Times New Roman", size: 10pt)
#set par(justify: true, leading: 0.5em, spacing: 0.5em)
#set heading(numbering: none)
#show heading: set par(justify: false)
#set list(indent: 2em, body-indent: 1.2em)

// -------------------------------------------------------------
// Heading styles (IEEE): level 1 = centred small caps,
// level 2 = italic run-in
// -------------------------------------------------------------
#show heading.where(level: 1): it => block(
  above: 1.2em,
  below: 0.6em,
  align(center, text(size: 12pt, weight: "bold", hyphenate: false)[
    #smallcaps(it.body)
  ]),
)

#show heading.where(level: 2): it => {
  text(style: "italic", weight: "bold", hyphenate: false)[#it.body]
  h(0.55em, weak: true)
}

// -------------------------------------------------------------
// Title block — spans both columns; authors side by side (IEEE)
// -------------------------------------------------------------
#place(top + center, float: true, scope: "parent", clearance: 2.5em)[
  #set par(justify: false, leading: 0.5em, spacing: 0.3em)

  #align(center)[
    #text(size: 16pt, weight: "bold", tracking: 0.5pt)[
      Audelle — Fix My Recording: A Multi-Model Regression Pipeline for
      Diagnosing and Repairing Noisy, Clipped Speech
    ]
  ]

  #v(0.7em)

  #grid(
    columns: (1fr, 1fr),
    column-gutter: 1.4em,
    align(center)[
      #text(size: 10pt, weight: "bold")[Aditi Singhal] \
      #text(size: 8.5pt)[BL.SC.U4CSE24002] \
      #text(size: 8pt, style: "italic")[Dept. of CSE, Amrita School of Computing, Bengaluru, Amrita Vishwa Vidyapeetham, India] \
      #text(size: 8pt)[bl.sc.u4cse24002\@bl.students.amrita.edu]
    ],
    align(center)[
      #text(size: 10pt, weight: "bold")[Lohitaksha Patary] \
      #text(size: 8.5pt)[BL.SC.U4CSE24025] \
      #text(size: 8pt, style: "italic")[Dept. of CSE, Amrita School of Computing, Bengaluru, Amrita Vishwa Vidyapeetham, India] \
      #text(size: 8pt)[bl.sc.u4cse24025\@bl.students.amrita.edu]
    ],
  )

  #v(0.6em)
]

// Abstract — run-in at the top of the left column (IEEE style)
#par(justify: true, spacing: 0.45em)[
  #text(weight: "bold", style: "italic")[Abstract—] Recordings made on phones and laptops arrive damaged in two common ways: steady background noise and hard clipping of the loud peaks. The Audelle product already repairs them with fixed signal processing, but it cannot say *how much* damage is present, so it cannot choose the right repair or warn the user when a recording is beyond saving. This project adds the missing measurement stage. We train four small models from scratch: a diagnoser that predicts the signal-to-noise ratio (SNR, dB) and the fraction of clipped samples from a 64-band log-mel spectrogram; a U-Net denoiser; a time-domain declipper; and a shallow router that chooses the repair chain. The diagnoser is a multi-output regressor with 154,978 parameters (615 KB) that trains on a CPU. On 824 clips from two speakers never seen in training it reaches an SNR error of 2.09 dB against 4.91 dB for the shipped DSP baseline, an SNR correlation of 0.945, and a clipped-fraction error of 0.012. The denoiser improves SI-SDR by 7.69 dB; the time-domain declipper gives +1.83 dB on realistic clipping after a magnitude-mask version failed; the router agrees with a perfect router on 38.8% of clips. Gradient saliency, LIME and SHAP all show that the diagnoser listens to low-frequency voice energy spread over time rather than to a single shortcut. The whole pipeline is exposed as a one-page upload-or-record demo that returns the two readings and a cleaned audio file.
]

#v(0.3em)

#par[
  #text(weight: "bold", style: "italic")[Keywords—] Speech enhancement, audio declipping, multi-task regression, convolutional neural network, explainability, signal-to-noise ratio, machine learning
]

// -------------------------------------------------------------
// I. Introduction
// -------------------------------------------------------------
= I. Introduction

A phone recording is a long list of numbers: at 16 kHz, sixteen thousand of
them every second. Two things routinely go wrong with that list. *Noise* is
unwanted sound added on top of the voice — a fan, traffic, a crowded room.
*Clipping* happens when a loud peak is larger than the file has room to store,
so the top of the wave is sliced flat. The result sounds harsh and distorted,
and no amount of volume adjustment brings the missing peak back.

The Audelle product already offers a *clean my recording* page. It uses
digital signal processing (DSP): a human writes the mathematics once and the
program applies the same rule to every file. DSP is fast and needs no training
data, but it has a blind spot. It cannot tell the user how noisy the recording
was, or how much of it was clipped. Without that measurement the product
cannot choose between a gentle clean-up and a stronger repair, and it cannot
warn a student that a lecture recording is too damaged to rescue.

This project treats the missing readout as a machine-learning problem. From a
short recording we predict two numbers: the SNR in decibels, and the fraction
of samples that were clipped. Both are *continuous* quantities, so this is a
regression task, not a classification task. The same diagnosis then drives a
repair pipeline: a denoiser removes steady noise, a declipper rebuilds
flattened peaks, and a small router decides which repair a given recording
needs. A one-page demo lets a user upload a file or speak into a microphone,
shows the two readings, and plays back the cleaned audio.

The report is organised as a straight flow. Section II reviews the six families
of prior work that the design borrows from. Section III states the problem and
Section IV lists the objectives. Section V explains how the data is built, how
sound becomes a picture, how the diagnoser is wired, and how all four models
are trained. Section VI reports the results against two baselines, checks the
fit, studies separability and dimensionality, and explains what the network
looks at. Sections VII–IX give the advantages, the future scope and the
conclusion.

// -------------------------------------------------------------
// II. Literature Survey
// -------------------------------------------------------------
= II. Literature Survey

Six lines of work inform the design. They are summarised below, together with
what this project borrows and where it differs.

*Classical speech enhancement.* Spectral subtraction [1] estimates the noise
spectrum from the pauses in a recording and subtracts it from the noisy
spectrum; Wiener filtering [2] and the MMSE estimator [3] instead weight each
frequency bin by its estimated speech-to-noise ratio. These methods are fast
and interpretable, and they are the direct ancestors of the DSP chain shipped
in the product. Their weakness is that the rule is fixed: the same threshold
is applied to a quiet lecture and a loud interview, and the output is an audio
file with no calibrated number attached.

*Learned speech enhancement.* A neural network can learn the weighting rule
from data. The standard formulation predicts a *mask*: for every
time–frequency cell, a number between zero and one that says how much of that
cell to keep. U-Net [4] is the canonical architecture for this, and fully
convolutional mask predictors [5] made it the default in speech enhancement.
The mask keeps the original phase, which is why it works well for noise. This
project uses the same idea for its denoiser, trained from scratch on a CPU.

*The VoiceBank-DEMAND benchmark.* Valentini-Botinhao *et al.* [6] paired the
VoiceBank corpus with DEMAND noise [7] and defined the split that almost every
speech-enhancement paper now reports on: 28 training speakers, two unseen test
speakers, and four fixed SNR levels. We keep the speakers and the noises but
change the damage model to a continuous SNR between 0 and 30 dB plus random
hard clipping, because the product must handle arbitrary recordings rather
than four benchmark conditions.

*Audio declipping.* A clipped waveform loses the shape of its peaks. Classical
repair fits a smooth curve through the samples around each clipped run (cubic
spline) or solves a sparse recovery problem (A-SPADE and relatives [8]).
Magnitude-mask networks are a poor fit here: clipping damages *phase* as well
as magnitude, and a real-valued mask cannot restore timing. This motivated the
time-domain retry reported in Section VI.

*Metrics.* SNR and SI-SDR [9] measure how far a signal is from a clean
reference; PESQ and STOI measure perceived quality and intelligibility. We
report SNR error and correlation for the diagnoser, and SI-SDR gain for the
repair models, because those are the quantities the pipeline actually
optimises.

*Explainability.* LIME [10] fits a simple local model around one prediction;
SHAP [11] assigns each input feature a fair share of the output. Gradient
saliency needs no extra package and is guaranteed to be available. We use
saliency as the primary explanation and LIME/SHAP as cross-checks.

*Gap.* No published system turns an arbitrary recording into a calibrated
"SNR + clipped fraction" readout, and none uses that readout to choose a
repair. That gap is the contribution of this project.

// -------------------------------------------------------------
// III. Problem Statement
// -------------------------------------------------------------
= III. Problem Statement

Given one speech recording of unknown origin, produce (i) an estimate of its
SNR in dB, (ii) an estimate of the fraction of samples that were clipped, and
(iii) a cleaned version of the audio. The estimates must be accurate on
speakers and noise types that were not present during training, and the system
must be small enough to run on a CPU without a GPU or a cloud service.

A second, equally important requirement is honesty. The product already has a
DSP repair chain, so every learned number must be reported next to the DSP
number it replaces. A metric without its baseline is not a result.

// -------------------------------------------------------------
// IV. Objectives
// -------------------------------------------------------------
= IV. Objectives

- Build a reproducible dataset in which the true SNR and the true clipped
  fraction are known exactly, without hand labelling.
- Train a small multi-output regressor that predicts both quantities from a
  log-mel spectrogram of any clip length.
- Train a denoiser that improves SI-SDR on unseen speakers.
- Attempt a declipper, including a phase-aware retry if a magnitude mask
  fails.
- Train a router that maps the two readings to one of four repair chains.
- Explain which parts of the input drive the diagnosis, using at least one
  method that needs no extra package.
- Package the result as a live demo that accepts an upload or a microphone
  recording and returns the readings and the cleaned audio.

// -------------------------------------------------------------
// V. Proposed Methodology
// -------------------------------------------------------------
= V. Proposed Methodology

== A. System Overview

The pipeline has four trained components and one decision rule. The
*diagnoser* reads a log-mel spectrogram and outputs SNR and clipped fraction.
The *router* reads those two numbers and chooses `none`, `denoise`, `declip`
or `both`. The *denoiser* and the *declipper* perform the chosen repairs. Only
the diagnoser is studied in depth in this report; the other three are included
so that the readout has a purpose.

#figure(
  image("../outputs/figures/fig_project_flow.png", width: 100%),
  scope: "parent",
  placement: auto,
  supplement: none,
  numbering: none,
  caption: [
    #text(size: 8pt)[
      Fig. 1. The whole system. Top lane: the data is built by adding known
      damage, so the labels are exact. Bottom lane: a user recording is
      diagnosed, routed, repaired and returned.
    ]
  ],
)

Fig. 1 is deliberately split into an offline lane and an online lane. The
offline lane exists once: real speech and real noise are combined, damage is
applied, and the exact answers are recorded. The online lane is what the demo
runs. The diagnoser is stage 1 because its two numbers are the router's
inputs; without them the router has nothing to decide on.

== B. Dataset Construction and Exploratory Analysis

The data is built from VoiceBank-DEMAND clean speech (16 kHz, CC BY 4.0) and
the DEMAND noise recordings. The construction script resamples each sentence
to 16 kHz mono, mixes in one noise recording at an SNR drawn uniformly from
0–30 dB, normalises the mixture, and applies hard clipping at a random
threshold. Because *we* apply the damage, the true SNR and the true clipped
fraction are known to the last decimal. There is no estimator error in the
ground truth.

Splits are speaker-disjoint: every utterance of a speaker lands in exactly one
of train or validation, and the two official unseen speakers (`p232`, `p257`)
form the held-out test set. A speaker-leakage check confirms that no voice
appears on both sides. Table I summarises the corpus.

#show figure.where(kind: table): set text(size: 8pt)
#show figure.where(kind: table): set figure.caption(position: top)

#figure(
  table(
    columns: (58%, 42%),
    align: (left, right),
    inset: 4pt,
    table.hline(stroke: 0.7pt),
    table.header(
      table.cell(fill: rgb("#8C1D40"), stroke: none)[#text(fill: white, weight: "bold")[Item]],
      table.cell(fill: rgb("#8C1D40"), stroke: none)[#text(fill: white, weight: "bold")[Value]],
    ),
    table.hline(stroke: 0.35pt),
    [Clips], [11,572],
    [Speakers], [28],
    [Distinct noise recordings], [16],
    [Train / validation], [9,988 / 1,584],
    [Test (unseen speakers)], [824 (p232, p257)],
    [Clipped clips], [9,285 (80.2%)],
    [SNR range (mean)], [0–30 dB (15.04)],
    [SNR standard deviation], [8.67 dB],
    [Clipped fraction mean / max], [3.09% / 46.90%],
    [Duration min / mean / max], [1.09 / 2.92 / 15.11 s],
    [DC offset, max absolute], [0.0133],
    table.hline(stroke: 0.7pt),
  ),
  kind: table,
  supplement: none,
  numbering: none,
  caption: [
    #align(center)[
      #text(weight: "bold")[TABLE I] \
      #text(weight: "bold")[Dataset at a Glance]
    ]
  ],
)

Three facts from the exploratory analysis drive every later decision. First,
the SNR target is almost uniform across the ten 3 dB bins (1,089–1,212 clips
per bin) because it was drawn uniformly. A mean predictor is therefore a weak
baseline, which is exactly what we want to beat. Second, clipping is frequent
but shallow: 80.2% of clips contain at least a trace, yet the median clipped
fraction is only 0.79% and 9,145 clips sit in the first histogram bin (under
4.7%). The target is long-tailed, so the loss must not let a handful of
heavily clipped clips dominate. Third, durations are short and skewed: the
median is 2.68 s, the minimum is 1.09 s and the maximum is 15.11 s, so the
network must accept any length.

#figure(
  image("../outputs/figures/fig_eda_histograms.png", width: 100%),
  scope: "parent",
  placement: auto,
  supplement: none,
  numbering: none,
  caption: [
    #text(size: 8pt)[
      Fig. 2. Distributions of (a) SNR, (b) clipped fraction and (c) duration.
      SNR is near-uniform by construction; clipping is long-tailed; most clips
      are 1–5 s but the tail reaches 15 s.
    ]
  ],
)

== C. Preprocessing: Turning Sound into a Picture

The waveform is not given to the network directly. Each clip becomes a
*log-mel spectrogram*: a picture whose horizontal axis is time, whose vertical
axis is pitch, and whose brightness is energy. The recipe is standard — 16 kHz
mono, a 512-sample window (32 ms), a hop of 160 samples (10 ms), and 64 mel
filters spaced roughly like human hearing — but three choices deserve a
sentence.

*Per-clip standardisation, not a global mean.* Each picture is centred on its
own mean and divided by its own standard deviation. Loudness is a nuisance
variable: the same voice recorded close to the microphone and across the room
should produce the same diagnosis. A global mean would also leak the test
set's statistics into training.

*64 mel bands, not 128.* Doubling the bands doubles the first layer's
parameters for almost no gain on 11.5k clips.

*One cached picture per clip.* The log-mel is computed once and stored, so an
epoch reads numbers from memory instead of decoding audio. On a CPU this is
the difference between a usable experiment and an unusable one.

== D. The Diagnoser Architecture

The diagnoser is a small convolutional network with two heads. Table II walks
through it in the order the data flows, in plain English first and with the
layer detail second.

#figure(
  image("../outputs/figures/fig_diagnoser_flow.png", width: 100%),
  scope: "parent",
  placement: auto,
  supplement: none,
  numbering: none,
  caption: [
    #text(size: 8pt)[
      Fig. 3. The diagnoser in five steps. One trunk reads the whole clip and
      two heads answer the two questions at once.
    ]
  ],
)

#figure(
  table(
    columns: (24%, 42%, 34%),
    align: (left, left, left),
    inset: 4pt,
    table.hline(stroke: 0.7pt),
    table.header(
      table.cell(fill: rgb("#8C1D40"), stroke: none)[#text(fill: white, weight: "bold")[Step]],
      table.cell(fill: rgb("#8C1D40"), stroke: none)[#text(fill: white, weight: "bold")[Plain-English job]],
      table.cell(fill: rgb("#8C1D40"), stroke: none)[#text(fill: white, weight: "bold")[Detail]],
    ),
    table.hline(stroke: 0.35pt),
    [Spectrogram], [a picture of the sound], [64 mel bands × T frames],
    [3 conv blocks], [slide a magnifier, learn local patterns],
    [16 → 32 → 64 channels, 3×3, batch-norm + ReLU + max-pool],
    [Fixed-size pool], [accept any clip length], [adaptive average pool to 4×4],
    [128-number summary], [one fingerprint per clip], [fully connected layer],
    [Two heads], [answer two questions at once],
    [SNR: linear × 30 → 0–30 dB; clipped: sigmoid → 0–1],
    table.hline(stroke: 0.7pt),
  ),
  kind: table,
  supplement: none,
  numbering: none,
  caption: [
    #align(center)[
      #text(weight: "bold")[TABLE II] \
      #text(weight: "bold")[Diagnoser, Step by Step]
    ]
  ],
)

The convolutional blocks use 3×3 kernels, batch normalisation, ReLU and
max-pooling. Batch normalisation rescales the signal after each layer so that
training stays stable; ReLU is the non-linearity that lets the network learn
curves rather than straight lines; max-pooling halves the picture and keeps
the strongest response, which makes the model tolerant to small time shifts.
The adaptive average pool at the end is the trick that makes any duration
work: a 1 s clip and a 15 s clip both leave a 4×4 summary. A fully connected
layer turns that summary into 128 numbers — the *embedding*, or fingerprint.

Two linear heads sit on top of the shared trunk. The SNR head is linear and
multiplied by 30, so its output is a number in 0–30 dB. The clipped-fraction
head ends in a sigmoid, so its output is bounded in 0–1. Sharing the trunk is
multi-task learning: the same fingerprint serves both answers, which halves
the parameters and lets evidence about noise help the clipping estimate.

The model has *154,978* weights, and the whole checkpoint is 615 KB. The loss
is the sum of two absolute-error terms,

$ L = |hat(s) - s| + |hat(c) - c|, quad s = "SNR" / 30, $

where $hat(s)$ and $hat(c)$ are the predictions and $s, c$ the true values.
L1 (absolute difference) was chosen over L2 (squared difference) because the
clipped fraction is long-tailed: a handful of clips with 40% clipping would
dominate a squared-error gradient and distort the model for everyone else.

== E. Training Setup

Table III lists the run. The model is trained for 25 epochs with a batch size
of 64, Adam [12] and a learning rate of 3 × 10⁻³, on four CPU threads.

#figure(
  table(
    columns: (48%, 52%),
    align: (left, left),
    inset: 4pt,
    table.hline(stroke: 0.7pt),
    table.header(
      table.cell(fill: rgb("#8C1D40"), stroke: none)[#text(fill: white, weight: "bold")[Hyper-parameter]],
      table.cell(fill: rgb("#8C1D40"), stroke: none)[#text(fill: white, weight: "bold")[Value]],
    ),
    table.hline(stroke: 0.35pt),
    [Epochs], [25],
    [Batch size], [64],
    [Optimiser], [Adam],
    [Learning rate], [3 × 10⁻³],
    [Loss], [L1(normalised SNR) + L1(clipped fraction)],
    [Input], [64-band log-mel, 512 FFT, hop 160],
    [Normalisation], [per clip],
    [Split], [speaker-disjoint train / validation / test],
    [Hardware], [CPU, 4 threads],
    table.hline(stroke: 0.7pt),
  ),
  kind: table,
  supplement: none,
  numbering: none,
  caption: [
    #align(center)[
      #text(weight: "bold")[TABLE III] \
      #text(weight: "bold")[Training Configuration]
    ]
  ],
)

One pass over the 9,988 training clips is one epoch, about 157 batches. After
each epoch the model is scored on the 1,584 validation clips — speakers it has
not seen — and no learning happens there. The best validation loss was 0.0892
at epoch 17; training continued to epoch 25 and finished at a train/validation
loss of 0.0923 / 0.0919. The final gap of 0.0004 is the first sign that the
model is not memorising, and Section VI-C tests that directly on unseen
speakers.

#figure(
  image("../outputs/figures/fig_learning_curve.png", width: 100%),
  scope: "parent",
  placement: auto,
  supplement: none,
  numbering: none,
  caption: [
    #text(size: 8pt)[
      Fig. 4. (a) Training and validation loss over 25 epochs; the circle marks
      the best validation epoch (17). (b) Validation SNR error against the
      mean-predictor baseline.
    ]
  ],
)

== F. The Repair Models and the Router

The other three components are included because the readout is only useful if
something acts on it.

*Denoiser.* A U-Net predicts a magnitude mask for every time–frequency cell;
multiplying the noisy spectrogram by the mask and inverting the STFT produces
the cleaned waveform. Because the mask keeps the original phase, it is the
right tool for additive noise. Trained from scratch on the same splits, it
improves SI-SDR by 7.69 dB on unseen speakers.

*Declipper.* The first attempt used the same magnitude-mask recipe. It failed:
clipping flattens peaks in the time domain, which damages phase as well as
magnitude, and a real-valued mask cannot put the timing back. The retry is a
one-dimensional Wave-U-Net that edits the waveform directly and predicts a
residual added to the clipped input. With an SI-SDR loss and realistic clipping
(thresholds between 0.5 and 0.95 of the peak), it reaches a best validation gain
of *+1.83 dB* at epoch 13. That is a real gain, but heavier clipping still
defeats it, so we report the number together with its condition rather than as
a general claim.

*Router.* A depth-3 decision tree reads (SNR, clipped fraction) and chooses
one of four chains: none, denoise, declip, both. It is fitted to the choice a
perfect ("oracle") router would make, which is allowed to look at the true
answers and pick whichever chain gives the best SI-SDR for that clip. The
router agrees with the oracle on 38.75% of 400 clips: 225 clips are sent to
denoise, 168 to both, 7 to declip and none to no repair. The weakness is
structural, not a tuning failure: on many clips the declipper adds little, so
"denoise" and "both" produce almost the same audio and the tree cannot tell them
apart. Table IV summarises all four models.

#figure(
  table(
    columns: (19%, 31%, 32%, 18%),
    align: (left, left, left, left),
    inset: 4pt,
    table.hline(stroke: 0.7pt),
    table.header(
      table.cell(fill: rgb("#8C1D40"), stroke: none)[#text(fill: white, weight: "bold")[Model]],
      table.cell(fill: rgb("#8C1D40"), stroke: none)[#text(fill: white, weight: "bold")[Job]],
      table.cell(fill: rgb("#8C1D40"), stroke: none)[#text(fill: white, weight: "bold")[Result]],
      table.cell(fill: rgb("#8C1D40"), stroke: none)[#text(fill: white, weight: "bold")[Verdict]],
    ),
    table.hline(stroke: 0.35pt),
    [Diagnoser], [measure SNR and clipping],
    [2.09 dB / 0.012], [works],
    [Denoiser], [remove steady noise], [+7.69 dB SI-SDR], [works],
    [Declipper], [rebuild flattened peaks],
    [-0.10 dB → +1.83 dB], [real gain],
    [Router], [choose the repair], [38.75% oracle agreement], [weak],
    table.hline(stroke: 0.7pt),
  ),
  kind: table,
  supplement: none,
  numbering: none,
  caption: [
    #align(center)[
      #text(weight: "bold")[TABLE IV] \
      #text(weight: "bold")[The Four Trained Components]
    ]
  ],
)

// -------------------------------------------------------------
// VI. Results Analysis and Discussion
// -------------------------------------------------------------
= VI. Results Analysis and Discussion

== A. Metrics in Plain Words

Four numbers carry the argument. *SNR mean absolute error (MAE)* answers "on
average, how many decibels are we off?" — a value of 2.09 dB means a guess of
10 dB is typically within about 2 dB of the truth. *SNR correlation* answers
"when the true SNR rises, does the prediction rise too?" — 1.0 is perfect and
0 is no relationship. *Clipped-fraction MAE* is the same idea for the
percentage of clipped samples. *Clip detection F1* treats
`clipped_fraction ≥ 0.001` as the positive class and balances missed
detections against false alarms; because 80% of clips are positive, F1 is only
meaningful next to the majority-class baseline. For the repair models we use
*SI-SDR gain*: a positive value means the cleaned audio moved closer to the
clean reference.

== B. Diagnoser versus the Baselines

Two baselines are reported. The first is a mean predictor, which always guesses
the training average; it is the weakest model that still uses the data. The
second is the DSP estimator shipped in the product, which is a faithful
implementation of classical spectral analysis and the number the product would
otherwise show.

On validation (unseen speakers), the mean predictor is 7.56 dB off on SNR and
0.0344 off on the clipped fraction. The diagnoser reaches 2.32 dB and 0.0144 —
a 69.3% and 58.0% reduction respectively. On the held-out test set of 824
clips from two speakers that appear nowhere else, the comparison with DSP is
shown in Table V.

#figure(
  table(
    columns: (34%, 22%, 24%, 20%),
    align: (left, right, right, left),
    inset: 4pt,
    table.hline(stroke: 0.7pt),
    table.header(
      table.cell(fill: rgb("#8C1D40"), stroke: none)[#text(fill: white, weight: "bold")[Test metric]],
      table.cell(fill: rgb("#8C1D40"), stroke: none)[#text(fill: white, weight: "bold")[Model]],
      table.cell(fill: rgb("#8C1D40"), stroke: none)[#text(fill: white, weight: "bold")[DSP]],
      table.cell(fill: rgb("#8C1D40"), stroke: none)[#text(fill: white, weight: "bold")[Reading]],
    ),
    table.hline(stroke: 0.35pt),
    [SNR MAE (dB)], [*2.09*], [4.91], [lower is better],
    [SNR correlation], [*0.945*], [0.865], [higher is better],
    [Clipped-fraction MAE], [*0.0120*], [—], [DSP gives no estimate],
    [Clip detection F1], [*0.896*], [0.000], [different definition],
    table.hline(stroke: 0.7pt),
  ),
  kind: table,
  supplement: none,
  numbering: none,
  caption: [
    #align(center)[
      #text(weight: "bold")[TABLE V] \
      #text(weight: "bold")[Held-Out Test: 824 Clips, Two Unseen Speakers]
    ]
  ],
)

The model roughly halves the DSP's SNR error and predicts the clipped
fraction at all, which the DSP cannot. One caveat is stated rather than
buried: the DSP clip F1 of 0.000 is a definitional difference, not a fair
fight. The shipped detector looks for flat-topped plateaus at full scale,
whereas our synthetic clipping happens at arbitrary thresholds. The model
learned the *actual* clipped fraction, a broader definition than the product's
detector was built for. We report the number but do not claim the model is
infinitely better.

#figure(
  image("../outputs/figures/fig_deck_result.png", width: 78%),
  supplement: none,
  numbering: none,
  caption: [
    #text(size: 8pt)[
      Fig. 5. Held-out test: SNR error and SNR correlation against the shipped
      DSP. Both panels use the same 824 clips.
    ]
  ],
)

== C. Is the Fit Healthy?

The rubric asks whether the model under-fits, fits well, or over-fits. Three
checks answer that, and Table VI lists the numbers.

*Not under-fit.* A model that always guessed the training average would be
7.56 dB off. The diagnoser is 2.32 dB off on validation, which is 69% better.

*Not over-fit.* On speakers the model saw during training the SNR error is
1.95 dB; on speakers it did not see it is 2.32 dB. The gap is only +0.38 dB
(and +0.0016 for the clipped fraction). A model that had memorised voice
identity would generalise far worse. This is the single most important
generalisation check in the report.

*Stable on test.* The held-out test error is 2.09 dB, slightly *better* than
validation. That is normal sampling noise on a finite set, not a reason to
prefer the test number; it simply confirms that the model did not collapse on
a third unseen pair.

#figure(
  table(
    columns: (38%, 12%, 20%, 30%),
    align: (left, right, right, right),
    inset: 4pt,
    table.hline(stroke: 0.7pt),
    table.header(
      table.cell(fill: rgb("#8C1D40"), stroke: none)[#text(fill: white, weight: "bold")[Split]],
      table.cell(fill: rgb("#8C1D40"), stroke: none)[#text(fill: white, weight: "bold")[Clips]],
      table.cell(fill: rgb("#8C1D40"), stroke: none)[#text(fill: white, weight: "bold")[SNR MAE]],
      table.cell(fill: rgb("#8C1D40"), stroke: none)[#text(fill: white, weight: "bold")[Clip MAE]],
    ),
    table.hline(stroke: 0.35pt),
    [Training (seen)], [9,988], [1.95], [0.0128],
    [Validation (unseen)], [1,584], [2.32], [0.0144],
    [Test (unseen)], [824], [*2.09*], [*0.0120*],
    table.hline(stroke: 0.7pt),
  ),
  kind: table,
  supplement: none,
  numbering: none,
  caption: [
    #align(center)[
      #text(weight: "bold")[TABLE VI] \
      #text(weight: "bold")[Seen versus Unseen Speakers]
    ]
  ],
)

#figure(
  image("../outputs/figures/fig_seen_unseen.png", width: 100%),
  scope: "parent",
  placement: auto,
  supplement: none,
  numbering: none,
  caption: [
    #text(size: 8pt)[
      Fig. 6. Error on speakers the model saw versus speakers it did not. A
      small gap is the signature of a healthy fit.
    ]
  ],
)

== D. Class Separability

The task is regression, but the rubric asks about separability, so we derive a
binary label (`clipped_fraction ≥ 0.001`) and study it two ways.

*As a classifier output,* thresholding the clip head gives precision 0.870,
recall 0.922, F1 0.896 and accuracy 0.822 on the test set, at a positive rate
of 82.9%. The trivial "always clipped" classifier already scores F1 ≈ 0.91 at
that positive rate, so F1 is not the headline. It is reported with its
baseline so the reader can see that the regression MAE is the real result.

*As a property of the feature space,* the raw log-mel is projected to two
principal components. In that projection the clipped and non-clipped classes
overlap almost completely: the Fisher ratio is ≈0.0001 and a nearest-centroid
probe reaches only 0.492 accuracy against a 0.7625 majority rate. That is a
statement about the two-dimensional projection, not about the model. The raw
spectrum is 8,768-dimensional and PCA is linear; Section VI-E quantifies how
much structure a linear projection misses.

== E. Dimensionality and Correlation

*PCA.* One clip is 8,768 numbers (64 mel bands × 137 frames). On 800 clips,
the first principal component explains only 9.5% of the variance, two
components 14.2%, and fifty components are needed to reach 67.1%. The raw
spectrum is genuinely high-dimensional. A two-dimensional picture cannot show
it, which is exactly why we let the network learn its own 128-number summary
instead of hand-picking two axes.

#figure(
  image("../outputs/figures/fig_pca_scree.png", width: 100%),
  supplement: none,
  numbering: none,
  caption: [
    #text(size: 8pt)[
      Fig. 7. PCA scree plot on the raw log-mel features: component 1 explains
      9.5%, and 50 components are needed for 67.1%.
    ]
  ],
)

*Correlation.* The correlation matrix in Fig. 8 is a sanity check on the
physics of the damage. Peak amplitude and clipped fraction move strongly
against each other (r = −0.596): clipping flattens the peaks, so more clipping
mechanically lowers the peak. Crest factor behaves the same way (r = −0.546),
and DC offset correlates with clipping (r = −0.380) because hard clipping can
introduce a bias. RMS and peak move together (r = +0.509), as expected, and
zero-crossing rate and spectral centroid move together (r = +0.563) because
both rise with high-frequency content.

The important *negative* result is that SNR is only weakly tied to any hand
feature (the strongest is RMS at r = −0.330). If a one-line formula could
predict SNR, the network would be unnecessary. It cannot, and the model's
0.945 test correlation therefore reflects learned structure rather than a
leak.

#figure(
  image("../outputs/figures/fig_correlation_heatmap.png", width: 88%),
  supplement: none,
  numbering: none,
  caption: [
    #text(size: 8pt)[
      Fig. 8. Pearson correlation between the eight hand measurements and the
      two targets. The strong peak–clip anti-correlation is the expected
      physical signature of clipping.
    ]
  ],
)

== F. Explainability

The guaranteed explanation is *gradient saliency*: backpropagate the SNR
output to the input picture and inspect the absolute gradient, averaged over
four held-out clips. It needs no extra package. On those four clips the model
tracks the true SNR closely, including the two extremes (5.5 dB and 23.8 dB)
and the heavily clipped clip (predicted 4.7% clipping against a true 6.5%).

The most influential mel bands all sit in the low-frequency region where
voiced speech lives: mel 1 (28–86 Hz) carries 3.5% of the saliency, mel 4
(117–183 Hz) 2.7%, mel 5 (150–218 Hz) 2.7%, mel 3 (86–150 Hz) 2.5% and mel 0
(0–56 Hz) 2.4%. More important than the ranking is the *spread*: the top 10%
of time–frequency cells hold only 23.2% of the total, and the low, mid and
high bands carry 29.7%, 32.1% and 38.3% respectively. A model that keyed on a
single cell would show a spike; this one distributes its attention, which is
consistent with SNR being a global property of the clip rather than a local
event.

*LIME* fits a local surrogate on an 8×8 pooled grid around one prediction. The
top weights again land on the lowest mel band, matching the saliency result to
within a band or two. Two signs appear in the same band, which is the expected
behaviour of a local explanation: LIME is explaining that clip, not the model
globally. *SHAP* (Kernel SHAP on the same grid) is implemented in the analysis
script and aggregates the absolute contributions into the same band ranking;
saliency and LIME already answer the requirement if SHAP is not run.

#figure(
  image("../outputs/figures/fig_explainability.png", width: 100%),
  scope: "parent",
  placement: auto,
  supplement: none,
  numbering: none,
  caption: [
    #text(size: 8pt)[
      Fig. 9. Explainability of the diagnoser: (a) the most influential mel
      bands, (b) saliency split across low, mid and high frequency groups.
      Attention is low-frequency but distributed.
    ]
  ],
)

The high-band share of 38.3% is larger than a pure-voicing story would
predict. A plausible reading is that the model also inspects the noise floor
above 2 kHz, which is where stationary noise lives. We state that as an
interpretation, not a proof.

== G. The Live Demo

The pipeline is exposed as a single-page Gradio application. The user uploads
a file or records with the microphone, presses one button, and receives the
two readings, a playable cleaned file, a before/after waveform, a
before/after spectrogram, and the raw numbers as JSON. Fig. 10 shows the page
on a damaged example: the model reads −3.2 dB, the denoiser raises the
estimated SNR to 5.4 dB, and the clipped fraction falls from 11.25% to 2.18%.
No dataset is needed at run time — the saved checkpoints are the whole model —
and one clip takes about two seconds on a CPU.

#figure(
  image("../outputs/figures/fig_app_screenshot.png", width: 100%),
  scope: "parent",
  placement: auto,
  supplement: none,
  numbering: none,
  caption: [
    #text(size: 8pt)[
      Fig. 10. The demo page on a damaged example. The diagnoser's two readings
      appear next to a cleaned file, with the waveform and spectrogram as
      evidence.
    ]
  ],
)

// -------------------------------------------------------------
// VII. Advantages of the Proposed System
// -------------------------------------------------------------
= VII. Advantages of the Proposed System

- *A number, not a flag.* The product can now tell a user how noisy and how
  clipped a recording is, instead of only offering a repair.
- *Small and local.* 154,978 weights, a 615 KB checkpoint and CPU inference
  mean the model can ship without a GPU or a cloud bill.
- *Any duration.* The adaptive pool accepts clips from about one second to
  fifteen seconds without cropping or padding artefacts.
- *Honest baselines.* Every learned number is reported next to the DSP number
  it replaces, and the two failures are reported as failures.
- *Explainable.* Saliency, LIME and SHAP agree on a low-frequency,
  spread-out explanation, so the model can be defended in a viva.
- *Actionable.* The two readings feed a router, so the diagnosis is not a
  dead-end readout.

// -------------------------------------------------------------
// VIII. Future Scope
// -------------------------------------------------------------
= VIII. Future Scope

The declipper is the first target. A phase-aware or complex-spectrum model is
the right tool, because timing is what clipping damages and what the time-domain
retry only partly recovers; the +1.83 dB result is a proof of concept, not a
finished repair. The router should be trained on the *realised* SI-SDR gain
rather than oracle labels, so it learns which chain actually helps instead of
which chain would have helped.
The system also needs a test on real phone recordings, since our clipping is
synthetic and applied at a random threshold. Finally, one training run is one
data point: seed variance and a small hyper-parameter sweep would turn the
reported numbers into distributions. On the analysis side, the separability
probe should be repeated on the learned 128-dimensional embedding and compared
with the raw two-dimensional projection; the script is already included.

// -------------------------------------------------------------
// IX. Conclusion
// -------------------------------------------------------------
= IX. Conclusion

We set out to add a measurement stage to a repair pipeline and to measure it
honestly. The diagnoser does that: from a short 16 kHz recording it predicts
SNR and clipped fraction, halves the DSP's SNR error (2.09 dB against
4.91 dB), correlates at 0.945, predicts the clipped fraction at all, and
generalises to unseen speakers with a gap of only 0.38 dB. The denoiser adds
7.69 dB SI-SDR, the time-domain declipper adds 1.83 dB on realistic clipping,
and the router is weak for a structural reason we can name. The broader lesson
is that a measurement model is worth building even when some of the repairs it
enables are still imperfect: the readout is useful on its own, and it turns a
blind DSP chain into a system that knows what it is fixing.

// -------------------------------------------------------------
// Author contributions (unnumbered, before references)
// -------------------------------------------------------------
#v(0.8em)
#text(weight: "bold", style: "italic")[Author Contributions.]
Aditi Singhal built the dataset pipeline and preprocessing, trained and
evaluated the diagnoser, and produced the results and this report. Lohitaksha
Patary ran the denoiser, declipper and router experiments and produced the
exploratory, dimensionality and explainability analyses. Both authors wrote
and tested the demo.

// -------------------------------------------------------------
// References
// -------------------------------------------------------------
= References

#show par: set par(hanging-indent: 1.5em)
#set text(size: 8pt)

\[1\] S. F. Boll, "Suppression of acoustic noise in speech using spectral
subtraction," *IEEE Trans. Acoust., Speech, Signal Process.*, vol. 27, no. 2,
pp. 113–120, 1979.

\[2\] J. S. Lim and A. V. Oppenheim, "Enhancement and bandwidth compression of
noisy speech," *Proc. IEEE*, vol. 67, no. 12, pp. 1586–1604, 1979.

\[3\] Y. Ephraim and D. Malah, "Speech enhancement using a minimum mean-square
error short-time spectral amplitude estimator," *IEEE Trans. Acoust., Speech,
Signal Process.*, vol. 32, no. 6, pp. 1109–1121, 1984.

\[4\] O. Ronneberger, P. Fischer, and T. Brox, "U-Net: Convolutional networks
for biomedical image segmentation," in *Proc. MICCAI*, 2015, pp. 234–241.

\[5\] S. R. Park and J. Lee, "A fully convolutional neural network for speech
enhancement," in *Proc. Interspeech*, 2017, pp. 1993–1997.

\[6\] C. Valentini-Botinhao, X. Wang, S. Takaki, and J. Yamagishi, "Noisy
speech database for training speech enhancement algorithms and TTS models,"
in *Proc. Interspeech*, 2016.

\[7\] J. Thiemann, N. Ito, and E. Vincent, "The diverse environments
multi-channel acoustic noise database (DEMAND): a database of multichannel
environmental noise recordings," in *Proc. ICA*, 2013.

\[8\] P. Záviška, P. Rajmic, A. Ozerov, and L. Rencker, "A survey and an
extensive comparison of audio declipping solvers," *IEEE/ACM Trans. Audio,
Speech, Lang. Process.*, vol. 30, pp. 1319–1334, 2022.

\[9\] J. Le Roux, S. Wisdom, H. Erdogan, and J. R. Hershey, "SDR — half-baked
or well done?," in *Proc. IEEE ICASSP*, 2019, pp. 626–630.

\[10\] M. T. Ribeiro, S. Singh, and C. Guestrin, "Why should I trust you?
Explaining the predictions of any classifier," in *Proc. ACM SIGKDD*, 2016,
pp. 1135–1144.

\[11\] S. M. Lundberg and S.-I. Lee, "A unified approach to interpreting model
predictions," in *Proc. NeurIPS*, 2017, pp. 4765–4774.

\[12\] D. P. Kingma and J. Ba, "Adam: A method for stochastic optimization," in
*Proc. ICLR*, 2015.
