# Participant guide (PDF)

The handbook for people entering the Kaggle competition, in two editions with
the same content: `walkie-kaggle-guide.pdf` (Thai) and
`walkie-kaggle-guide-en.pdf` (English). It is safe to share: no test answers and no host-only material.
The figures are drawn by `figures/chN.py` from `data/v1` and the real scorer.

| | Thai | English |
| --- | --- | --- |
| Settings | `guide.toml` | `guide.en.toml` |
| Text | `chapters/` | `chapters_en/` |
| Figure labels | in `figures/chN.py` | translated by `figures/english.py` |

Change both editions together.

| Chapter | Content |
| --- | --- |
| 0 | before you start |
| 1 | the task and the data |
| 2 | how to write a plan |
| 3 | scoring, with a worked example |
| 4 | first submission (notebook 01) |
| 5 | language models on a GPU or OpenRouter (notebook 02) |
| 6 | LoRA fine-tuning (notebook 03), optional |
| 7 | designing your own tools (notebook 04) |
| 8 | improving, troubleshooting, rules |

## Build

```bash
npm install                                          # KaTeX, once
uv run --group guide python build.py --figures       # figures, then the Thai PDF
uv run --group guide python build.py --figures --lang en   # the English PDF
uv run --group guide python build.py --only 1        # one chapter, to _build/ch1.pdf
```

Needs Node.js, Google Chrome or Chromium, and the IBM Plex Sans, IBM Plex Sans
Thai and IBM Plex Mono fonts.

The prompt token counts in `figures/ch5.py` and the OpenRouter limits and prices
in chapter 5 are typed in, not computed. Check them again before each event.

The cover logo is `assets/robocup2027.png`, enlarged from the original by
`assets/make_logo.py`. It belongs to RoboCup. `cover_image` in `guide.toml` sets it.
