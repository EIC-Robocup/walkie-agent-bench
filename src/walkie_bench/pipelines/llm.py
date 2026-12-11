"""Few-shot prompting with a language model, on a GPU or through an API.

    walkie-bench run --pipeline llm -o backend=gpu -o model=Qwen/Qwen3-4B
    walkie-bench run --pipeline llm -o backend=openrouter -o model=google/gemma-4-26b-a4b-it
    walkie-bench run --pipeline llm -o backend=api -o model=qwen3:4b -o base_url=http://localhost:11434/v1

Two techniques to switch on and compare:

    -o split=1                                        solve each problem of a finals row on its own
    -o toolbox=walkie_bench.example_toolbox:box       let the model call your own tools
"""

from __future__ import annotations

import importlib
import json

import pandas as pd

from ..arenas import REPO, load_arenas
from ..backends import make_backend
from ..prompting import build_messages, extract_plan, pick_examples, split_finals
from ..toolbox import Toolbox
from ..tools import TOOLS


def load_toolbox(spec: str | Toolbox | None) -> Toolbox:
    if not spec:
        return Toolbox(TOOLS)
    if isinstance(spec, Toolbox):
        return spec
    module, name = spec.split(":")
    return getattr(importlib.import_module(module), name)


class Pipeline:
    def __init__(self, backend: str = "gpu", model: str | None = None, shots: int = 4, split: int = 0,
                 toolbox: str | Toolbox | None = None, train: str = str(REPO / "data/v1/train.csv"), **options):
        if backend != "gpu":
            options.setdefault("cache", str(REPO / "results" / "llm_cache.jsonl"))
        self.backend = make_backend(backend, model, **options)
        self.shots, self.split, self.box = int(shots), bool(int(split)), load_toolbox(toolbox)
        self.name = f"llm-{backend}-{model or 'default'}" + "-split" * self.split + "-tools" * bool(self.box.mine)
        # The dev split (every 5th row) is scored, so it may not serve as examples.
        rows, arenas = pd.read_csv(train), load_arenas()
        self.examples = []
        for row in rows[rows.index % 5 != 0].to_dict("records"):
            plan, arena = json.loads(row["plan"]), arenas[row["arena"]]
            whole = [(row["input"], plan)]
            parts = split_finals(row["input"], plan) if self.split and row["task"] == "finals" else whole
            for text, part in parts:
                if self.box.mine:
                    part = self.box.compress(part, row["task"], arena)
                self.examples.append({"id": row["id"], "task": row["task"], "input": text,
                                      "plan": json.dumps(part, ensure_ascii=False)})

    def questions(self, sample) -> list[str]:
        return split_finals(sample.input) if self.split and sample.task == "finals" else [sample.input]

    def messages(self, sample, text: str | None = None) -> list[dict]:
        text = text or sample.input
        pool = [r for r in self.examples if r["id"] != sample.id]
        examples = pick_examples(pool, sample.task, text, self.shots) if self.shots else []
        return build_messages(sample.task, text, sample.arena, self.box.tools, examples, self.box.notes)

    def predict_batch(self, samples: list) -> list[str | None]:
        asked = [(i, self.messages(s, text)) for i, s in enumerate(samples) for text in self.questions(s)]
        plans: list = [[] for _ in samples]
        for (i, _), answer in zip(asked, self.backend.generate([m for _, m in asked])):
            if answer is None or plans[i] is None:
                plans[i] = None  # one part is missing: report no answer rather than half a plan
                continue
            calls = json.loads(extract_plan(answer))
            plans[i] += self.box.expand(calls, samples[i].task, samples[i].arena, strict=False) if self.box.mine else calls
        return [None if p is None else json.dumps(p, ensure_ascii=False) for p in plans]

    def predict(self, sample) -> str | None:
        return self.predict_batch([sample])[0]
