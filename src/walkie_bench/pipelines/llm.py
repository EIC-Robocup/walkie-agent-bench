"""Few-shot prompting with a language model, on a GPU or through an API.

    walkie-bench run --pipeline llm -o backend=gpu -o model=Qwen/Qwen3-4B
    walkie-bench run --pipeline llm -o backend=openrouter -o model=google/gemma-4-26b-a4b-it
    walkie-bench run --pipeline llm -o backend=api -o model=qwen3:4b -o base_url=http://localhost:11434/v1
"""

from __future__ import annotations

import pandas as pd

from ..arenas import REPO
from ..backends import make_backend
from ..prompting import build_messages, extract_plan, pick_examples
from ..tools import TOOLS


class Pipeline:
    def __init__(self, backend: str = "gpu", model: str | None = None, shots: int = 4,
                 train: str = str(REPO / "data/v1/train.csv"), **options):
        if backend != "gpu":
            options.setdefault("cache", str(REPO / "results" / "llm_cache.jsonl"))
        self.backend = make_backend(backend, model, **options)
        self.name = f"llm-{backend}-{model or 'default'}"
        self.shots = int(shots)
        # The dev split (every 5th row) is scored, so it may not serve as examples.
        rows = pd.read_csv(train)
        self.examples = rows[rows.index % 5 != 0].to_dict("records")

    def messages(self, sample) -> list[dict]:
        pool = [r for r in self.examples if r["id"] != sample.id]
        examples = pick_examples(pool, sample.task, sample.input, self.shots) if self.shots else []
        return build_messages(sample.task, sample.input, sample.arena, TOOLS, examples)

    def predict_batch(self, samples: list) -> list[str | None]:
        answers = self.backend.generate([self.messages(s) for s in samples])
        return [None if a is None else extract_plan(a) for a in answers]

    def predict(self, sample) -> str | None:
        return self.predict_batch([sample])[0]
