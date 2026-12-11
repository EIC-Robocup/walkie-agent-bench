"""Try the best planner first and fall back when it fails: API, then a local server, then rules.

    walkie-bench run --pipeline fallback -o timeout=5 \\
        -o stages="openrouter:google/gemma-4-26b-a4b-it,api:qwen3.5-9b@http://HOST:8000/v1,rules"

A stage is skipped when it gives no answer (no network, timeout) or a plan that fails
`check_plan`. If no plan passes, the first answer is kept for the score; on the robot, that is
the moment to ask the person to say it again. `last_resort` counts those rows.

`timeout` is how long the connection may stay silent, so it is close to, but not exactly, a
limit on the whole request. Other options (split, toolbox, shots) go to the model stages.
"""

from __future__ import annotations

import json
from collections import Counter

from ..checks import check_plan
from ..tools import TOOLS
from . import llm, rule_based


def make_stage(spec: str, **options):
    kind, _, rest = spec.partition(":")
    if kind == "rules":
        return rule_based.Pipeline()
    model, _, url = rest.partition("@")
    if url:
        options["base_url"] = url
    # One try per stage: a retry is time the next stage could have used.
    return llm.Pipeline(backend=kind, model=model or None, retries=1, **options)


class Pipeline:
    name = "fallback"

    def __init__(self, stages="rules", timeout: float = 5, **options):
        if isinstance(stages, str):
            stages = [(s.strip(), make_stage(s.strip(), timeout=timeout, **options)) for s in stages.split(",")]
        self.stages = stages  # (label, pipeline) pairs
        self.used, self.last_resort = Counter(), 0

    def predict(self, sample) -> str | None:
        first = None
        for label, pipeline in self.stages:
            try:
                answer = pipeline.predict(sample)
                plan = json.loads(answer) if isinstance(answer, str) else answer
            except Exception as error:
                print(f"{sample.id}: {label} failed: {type(error).__name__}: {error}")
                continue
            if plan is None:
                continue
            if not check_plan(plan, sample.arena, TOOLS):
                self.used[label] += 1
                return json.dumps(plan, ensure_ascii=False)
            first = first or plan
        self.last_resort += 1
        return None if first is None else json.dumps(first, ensure_ascii=False)
