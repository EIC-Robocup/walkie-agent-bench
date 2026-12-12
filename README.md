# walkie-agent-bench

A planning benchmark for RoboCup@Home robots. It covers **GPSR**, **Finals** and **Multi** (three commands in one message):
an English command comes in → the answer is an ordered list of tool calls → the answer is scored against a reference plan.

```
"bring me a coke from the cabinet"
  → navigate(cabinet) → find_object(coke) → pick(coke) → navigate(instruction point) → deliver(coke, me)
```

The repo serves two purposes, with the same data and the same scorer. Most of the documents it links to are in Thai.

| You want to | Start at |
|---|---|
| Host the Kaggle competition / run the workshop for new members | [kaggle/HOST_GUIDE.md](kaggle/HOST_GUIDE.md), [docs/WORKSHOP.md](docs/WORKSHOP.md) |
| Measure the team's pipeline | [docs/PIPELINES.md](docs/PIPELINES.md) |

## Quick start

```bash
uv sync
uv run walkie-bench run --pipeline rule_based          # the baseline on dev (no GPU needed)

# with a language model, choose where it runs
uv run walkie-bench run --pipeline llm -o backend=openrouter --limit 30   # needs OPENROUTER_API_KEY
uv run walkie-bench run --pipeline llm -o backend=gpu                     # needs torch and transformers
```

Participants can design bigger tools made of the 18 basic tools. The answers and the scoring stay the same. See
[notebook 04](notebooks/04_design_tools.ipynb) and [docs/PIPELINES.md](docs/PIPELINES.md).

## Data (v1)

| Split | Rows | Arenas | Answers |
|---|---|---|---|
| train | 3,200 (GPSR 1,700 · Finals 700 · Multi 800) | 3 arenas | included |
| test | 600 (GPSR 200 · Finals 100 · Multi 300) | 5 arenas; half of the rows are in arenas that are not in train | kept by the organisers, not in the repo |

The commands come from the [official CommandGenerator](https://github.com/RoboCupAtHome/CommandGenerator) (commit `fa8b9ad`).
The answers are built from the values the generator actually drew. No LLM or regex guesses them from the text.
Details are in [data/README.md](data/README.md).

## Reference scores

| Pipeline | dev | test |
|---|---|---|
| The same plan for every row (the best of 150 plans tried) | – | 0.11 |
| `rule_based` | 0.558 | 0.239 |
| **Baseline 1** `Qwen/Qwen3.5-9B`, 4 examples | 0.882 | 0.694 |
| **Baseline 2** `Qwen/Qwen4-35B-A3B`, 4 examples | 0.943 | 0.878 |
| `google/gemma-4-26B-A4B-it`, 4 examples | 0.949 | 0.821 |

dev is every fifth row of train (640 rows). The language models were run through OpenRouter on 11 Dec 2026, once each.
All of them are open-weight (Apache-2.0). Scores by task and the effect of each technique are in
[docs/PIPELINES.md](docs/PIPELINES.md#ผลที่วัดแล้ว). Notebooks 02 and 03 have not been scored on a T4 GPU yet.

## Layout

| Where | What it is |
|---|---|
| `src/walkie_bench/` | the scorer (`metric.py`), the tools (`tools.py`), backends (`backends.py`), custom tools (`toolbox.py`), pipelines and the data generator |
| `data/v1/` | train, and test without answers |
| `arenas/` `phrases/` | the vocabulary of each arena, and the phrase bank of the train split |
| `notebooks/` | workshop notebooks 01–04 (03, LoRA fine-tuning, is optional); edit them in `notebooks/src/*.py` |
| `kaggle/` | the texts of the competition pages and the host guide |
| `docs/` | [plan rules](docs/PLAN_RULES.md) · [pipelines](docs/PIPELINES.md) · [workshop](docs/WORKSHOP.md) · participant guide as a PDF: [English](docs/guide/walkie-kaggle-guide-en.pdf), [Thai](docs/guide/walkie-kaggle-guide.pdf) |
| `private/` | the **answers**: on the organisers' machine only, never committed |

How to work with the branches is in [CONTRIBUTING.md](CONTRIBUTING.md).

The code is licensed under Apache-2.0. The official CommandGenerator has no license file, so it is not copied into this repo.
`walkie-bench fetch` downloads it when the data is built.
