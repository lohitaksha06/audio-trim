# Demo Script — Audelle "Fix my recording"

**Format:** 20 minutes talk + 10 minutes interaction. The demo runs on **saved
models** — nothing is trained on stage.

---

## Before you walk in (10-minute checklist)

1. **No internet needed** (unless you use `--share`). Everything runs from the
   `ml-project` folder.
2. Install once, if the demo laptop does not have it:
   ```bash
   pip install torch numpy scipy matplotlib soundfile gradio
   ```
3. Prove the page works **before** the presentation:
   ```bash
   python app.py --autodemo
   ```
   The browser opens with a damaged example already processed: two readings, a
   cleaned file, and before/after plots. This is also the safest way to present.
4. Keep a **backup**: `outputs/figures/fig_app_screenshot.png` shows the same
   page filled in, and `outputs/metrics/test_eval_manifest.test.json` holds the
   test numbers. If the live page fails, show the screenshot and read the
   numbers.
5. Have one short clip ready: 5–15 s of your own voice recorded on a phone with
   something running in the background, saved as WAV or MP3.

### Commands

| Command | What it does |
| --- | --- |
| `python app.py` | normal page, upload or microphone |
| `python app.py --autodemo` | opens with an example already processed |
| `python app.py --share` | public Gradio link (needs internet) |
| `python app.py --port 7861` | use another port if 7860 is busy |

The page loads `outputs/models/diagnoser.pt`, `denoiser.pt` and (optionally)
`declipper_td.pt`. One clip takes about **2 s** on a CPU; the experimental
declipper adds about 3 s.

---

## The one-sentence story

> "A phone recording has two kinds of damage — noise and clipping. Our model
> looks at the spectrogram and predicts **how much of each** in one pass; the
> product uses that number to decide whether to denoise, declip, or leave the
> file alone."

Say this on slide 1 and again before the demo.

---

## Deck map (18 slides, ≈14 minutes of talking)

| # | Slide | What to say | Time |
| --- | --- | --- | --- |
| 1 | Title | "Fix my recording: measure the damage before repairing it." | 1 min |
| 2 | Problem: noise + clipping | One clean, one noisy, one clipped waveform. Name SNR and clipped fraction. | 2 min |
| 3 | Literature | Classical DSP → learned masking → declipping → metrics → explainability. | 2 min |
| 4 | Dataset | 11,572 clips, 28 speakers, 16 noises; labels exact by construction; speaker-disjoint split. | 2 min |
| 5 | Preprocessing | 16 kHz → 64-band log-mel, 512 FFT, hop 160; per-clip standardisation; why each choice. | 1 min |
| 6 | Whole system | The flow figure: diagnoser → router → denoiser / declipper. | 1 min |
| 7 | Diagnoser | 3 conv blocks → 4×4 pool → 128-D → two heads. 154,978 params, 615 KB. | 2 min |
| 8 | The other models | Denoiser +7.69 dB; declipper −0.10 dB mask → +1.83 dB time domain; router 38.75%. | 2 min |
| 9 | Training | 25 epochs, batch 64, Adam, CPU; L1 + L1; best val epoch 17. | 1 min |
| 10 | Metrics in plain words | MAE = typical mistake; correlation = do they move together; F1 needs its baseline. | 1 min |
| 11 | Results | **2.09 vs 4.91 dB** SNR MAE; corr **0.945 vs 0.865**; clip MAE **0.0120**. | 2 min |
| 12 | Is the fit healthy? | Seen 1.95 vs unseen 2.32 dB → gap **+0.38 dB**. Not under-fit, not over-fit. | 1 min |
| 13 | Dimensionality + correlation | PCA: 2 comps 14.2%, 50 comps 67.1%; peak–clip −0.60; no hand feature predicts SNR. | 2 min |
| 14 | Explainability | Low mel bands dominate; top 10% of cells only 23.2% → distributed, not one shortcut. | 2 min |
| 15 | Live demo | See below. | 4 min |
| 16 | Deliverables | Report, deck, code, demo — all regenerate from saved results. | 1 min |
| 17 | Conclusion + future scope | Phase-aware declipper, router on realised gain, real phone data, seed variance. | 1 min |
| 18 | References / thank you | Stop talking; invite questions. | — |

If you run short, cut slides 3 and 13 in half — never the demo or the
limitations.

---

## Live demo (4 minutes)

### The 3-step flow

1. **Give a recording** — drag a WAV/MP3 onto "1 · Your recording", or press the
   microphone and speak with noise in the room for ~8 s.
   *Or press "Try a damaged example" if you want a guaranteed input.*
2. **Press "Fix my recording"** — one forward pass. The page shows the verdict
   ("Very noisy — the speech is almost buried." or similar), the two readings,
   the old DSP estimate, and the duration.
3. **Play "2 · Cleaned audio"** — then point at the before/after waveform and
   spectrogram, and open "Raw numbers (JSON)" if someone wants exact values.

On the saved example the page reads **−3.2 dB → 5.4 dB** after cleaning and
**11.25% → 2.18%** clipped. The exact numbers change slightly on each run
because the example is regenerated, so quote the direction, not the decimals:
"it moves the estimate up by roughly 8 dB and cuts clipping several-fold."

### If someone asks about clipping repair

Open **Advanced** and tick *"Also try to repair clipping (experimental, about
+2 dB in testing)"*, then run again. Say: *"This is the honest part — the
magnitude-mask version made things worse; the time-domain retry gains 1.83 dB
when the clipping is realistic. It is off by default because on the demo's
heavy clip it can only do so much, and it adds a few seconds."*

### What to say while it runs

- "No labels are needed — it is a regressor, so any new file gets a number
  immediately."
- "The 'after' rows are the model's own estimate on the cleaned file, not a
  second ground truth."
- "The DSP number is there on purpose: 2.09 dB error versus 4.91 dB is the
  claim, and it is measured on speakers the model never saw."

### If the page dies

Do not debug in front of the class. Show
`outputs/figures/fig_app_screenshot.png`, then read:

1. **2.09 dB** error vs **4.91 dB** for DSP.
2. **0.38 dB** seen-vs-unseen gap.
3. **+7.69 dB** denoiser, **+1.83 dB** declipper (realistic clipping), **38.75%** router.
4. Saliency sits on low-frequency speech energy, spread over time.

---

## Where is the demo shown — on Audelle?

**No.** The Audelle product page still runs the existing **DSP** repair. The ML
pipeline is demonstrated through `app.py` on the project's saved checkpoints.
Audelle is the **motivation and the baseline**, not the deployment target. Say
that explicitly — pretending the live product runs the model is the one thing
that will cost marks.

If asked "could it be integrated?", the answer is: yes, the diagnoser is 615 KB
and runs in about two seconds on CPU; it would sit in front of the clean page as
a readout and router input. That is future work, not a claim.

---

## Numbers to have ready

- Test: **2.09 dB** vs **4.91 dB** SNR MAE; **0.945** vs **0.865** correlation.
- Clip MAE **0.0120**; F1 **0.896** (majority F1 ≈ 0.906, stated).
- Seen/unseen: **1.95 / 2.32 dB**, gap **+0.376**; clip gap **+0.0016**.
- Denoiser **+7.69 dB** SI-SDR; declipper **-0.10 dB** mask, **+1.83 dB** time
  domain; router **38.75%** oracle agreement.
- PCA: comp1 **9.5%**, top-2 **14.2%**, top-50 **67.1%**.
- Correlation: peak–clip **−0.596**, crest–clip **−0.546**, rms–SNR **−0.330**.
- Saliency: mel 1 **3.5%**, top-10% cells **23.2%**, high band **38.3%**.
- Model: **154,978** parameters, **615 KB**, 25 epochs on CPU.
