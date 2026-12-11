"""Numbers shared by the figures, read from the dataset and the scorer, never typed in."""
import json
import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "src"))
from walkie_bench.arenas import load_arenas  # noqa: E402
from walkie_bench.metric import score_plan  # noqa: E402
from walkie_bench.pipelines.base import Sample  # noqa: E402
from walkie_bench.pipelines.rule_based import Pipeline  # noqa: E402

TRAIN = pd.read_csv(REPO / "data/v1/train.csv")
TEST = pd.read_csv(REPO / "data/v1/test.csv")
ARENAS = load_arenas()


def step(name, **arguments):
    return {"name": name, "arguments": arguments}


COKE = [step("navigate", location="cabinet"), step("find_object", object="coke"), step("pick", object="coke"),
        step("navigate", location="instruction point"), step("deliver", object="coke", recipient="me")]


def rule_baseline_on_dev():
    dev = TRAIN[TRAIN.index % 5 == 0].copy()
    rules = Pipeline()
    dev["score"] = [score_plan(json.dumps(rules.predict(Sample(r.id, r.task, r.input, ARENAS[r.arena]))), r.plan)["score"]
                    for r in dev.itertuples()]
    return dev
