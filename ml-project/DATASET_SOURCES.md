# Dataset sources and how the data was built

## What this package contains

| Item | Where |
| --- | --- |
| Labels for every clip (SNR, clipped %, speaker, split, checksum) | `data/manifest.json`, `data/manifest.test.json` |
| The built mixtures the models trained / were evaluated on (16 kHz WAV) | `data/processed/` |
| Code | `scripts/`, `project/`, `app.py` |
| Final report (PDF) | `docs/Final_Report.pdf` |
| Final presentation (PDF) | `docs/Final_Presentation.pdf` |
| Demo recording | the `.mp4` in the package root |

## Source datasets (public, CC BY 4.0)

**1. VoiceBank-DEMAND — clean speech**
- University of Edinburgh DataShare, record **10283/2791**
- <https://datashare.ed.ac.uk/handle/10283/2791> (DOI 10.7488/ds/2117)
- 16 kHz mirror used here: <https://huggingface.co/datasets/JacobLinCool/VoiceBank-DEMAND-16k>
- Valentini-Botinhao et al., 2016
- License: **CC BY 4.0**

**2. DEMAND — environmental noise**
- Zenodo record **1227121**
- <https://zenodo.org/records/1227121>
- Thiemann, Ito, Vincent, 2013
- License: **CC BY 4.0**

## Why the raw audio is not zipped

The full 48 kHz VoiceBank archive (~2.5 GB) plus the extracted audio and the
DEMAND zips are large. They are **not** included; fetch them with:

```bash
python scripts/download_data.py
```

The **processed mixtures** (`data/processed/`, the 16 kHz WAVs the models
actually trained on) **are** included, together with the exact label manifests.

## How the dataset was built

For every clean VoiceBank utterance:

1. add one DEMAND noise recording at a random **SNR 0–30 dB**,
2. normalise the peak to 0.6–1.0,
3. hard-clip at **15–90% of the peak**,
4. store the **true SNR** and **true clipped fraction** (exact labels — we applied the damage ourselves).

**Counts**

| Part | Clips | Speakers |
| --- | ---: | --- |
| VoiceBank training utterances → mixtures | 11,572 | 28 |
| VoiceBank test utterances → mixtures | 824 | 2 (p232, p257) |
| **Total** | **12,396** | 30 |

**Split (by speaker, never by utterance):** 9,988 train (24 speakers) /
1,584 validation (4 speakers) / 824 test (p232, p257).
Verified: no speaker appears in more than one split.
