# Fix my recording — ML term-project demo (standalone)

This folder is a **self-contained copy** of the ML term-project demo. It has **no
dependency on the Audelle product** — Audelle is a separate, unrelated product that runs
its own DSP editor on its own site. Nothing here uses Audelle's UI or code.

## What it does

Upload (or record) a voice recording. The page predicts **how noisy** (SNR, dB) and
**how clipped** (% of samples) it is, then writes a **cleaned** audio file you can play.

## Models (loaded from `outputs/models/`)

| File | Model | Role |
| --- | --- | --- |
| `diagnoser.pt` | small CNN (154,978 params) | predicts SNR (dB) + clipped fraction |
| `denoiser.pt` | U-Net magnitude mask (~96k params) | removes stationary noise |
| `declipper_td.pt` | time-domain Wave-U-Net (~297k params) | restores clipped peaks |

## Run

```bash
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
python app.py            # http://127.0.0.1:7860
python app.py --share    # public gradio link
```

## Scores (speakers never seen in training)

- Diagnoser: SNR MAE **2.09 dB** (DSP baseline 4.91 dB), correlation **0.945**.
- Denoiser: **+7.69 dB** SI-SDR improvement.
- Declipper: **+1.83 dB** SI-SDR improvement.

## Notes

- This is a term-project research demo, not a product.
- The full training / evaluation / analysis code lives one level up, in `../scripts`.
