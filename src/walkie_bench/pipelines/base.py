"""What a pipeline must look like to be benchmarked.

Anything that turns a `Sample` into a list of tool calls can be scored: a regex, a local
model, an API, or the robot's real planner behind a small adapter.

    class MyPipeline:
        name = "my-pipeline"
        def predict(self, sample: Sample) -> list[dict]:
            return [{"name": "navigate", "arguments": {"location": "kitchen"}}]

    walkie-bench run --pipeline my_module:MyPipeline

A pipeline may also define `predict_batch(samples) -> list`, which is then used instead.
"""

from __future__ import annotations

import importlib
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Sample:
    id: str
    task: str  # "gpsr", "finals" or "multi"
    input: str
    arena: dict  # one entry of arenas.json


class Pipeline(Protocol):
    name: str

    def predict(self, sample: Sample) -> list[dict] | str:
        """Return the plan, as a list of tool calls or as JSON text."""


def load_pipeline(spec: str, **options) -> Pipeline:
    """'rule_based' | 'llm' | 'some.module:ClassName'."""
    if ":" not in spec:
        spec = f"walkie_bench.pipelines.{spec}:Pipeline"
    module, name = spec.split(":")
    return getattr(importlib.import_module(module), name)(**options)
