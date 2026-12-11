"""Walkie plan score: the Kaggle metric and the local scorer (one file, same code).

Upload this file unchanged as the Kaggle metric notebook. It needs only the standard
library and pandas, and must not import the rest of walkie_bench.

A row is scored in three steps:

1. Parse the predicted plan. Anything that is not a JSON list of tool calls scores 0.
2. Align predicted and expected steps in order (weighted longest common subsequence).
   A matched step earns 0.4 for the right tool and up to 0.6 for the right arguments.
   step_f1 = 2 * credit / (expected weight + predicted weight), so missing steps, extra
   steps and wrong order all cost points. `navigate` weighs 0.5, every other tool 1.0.
3. row score = 0.5 * step_f1 + 0.5 * (1 if the whole plan is exactly right, else 0)

The competition score is the mean row score, from 0 to 1.
"""

from __future__ import annotations

import json
import re
import unicodedata

import pandas as pd
import pandas.api.types

PLAN_COLUMN = "plan"
MAX_STEPS = 60
TOOL_CREDIT = 0.4
EXACT_WEIGHT = 0.5
STEP_WEIGHTS = {"navigate": 0.5}


class ParticipantVisibleError(Exception):
    """Raised for submission problems the participant should see."""


def normalize(value) -> str:
    """'The Kitchen_Table ' -> 'kitchen table'."""
    text = unicodedata.normalize("NFKC", str(value)).lower()
    text = re.sub(r"[\s_\-]+", " ", text).strip(" .")
    return re.sub(r"^(the|a|an) ", "", text)


def _parse_call(item) -> tuple[str, dict]:
    if not isinstance(item, dict):
        raise ValueError("every step must be an object")
    if isinstance(item.get("function"), dict):  # OpenAI tool_call wrapper
        item = item["function"]
    name, arguments = item.get("name"), item.get("arguments")
    if isinstance(arguments, str):  # OpenAI sends arguments as a JSON string
        arguments = json.loads(arguments or "{}")
    if arguments is None:
        arguments = {}
    if not isinstance(name, str) or not isinstance(arguments, dict):
        raise ValueError("every step needs a string name and an arguments object")
    return name.strip().lower(), {
        str(k).strip().lower(): normalize(v)
        for k, v in arguments.items()
        if v is not None and v != ""
    }


def parse_plan(raw) -> list[tuple[str, dict]] | None:
    """JSON text (or an already parsed list) -> [(tool, arguments)]. None if invalid."""
    try:
        plan = json.loads(raw) if isinstance(raw, str) else raw
        if not isinstance(plan, list) or len(plan) > MAX_STEPS:
            return None
        return drop_redundant_navigation([_parse_call(item) for item in plan])
    except (ValueError, TypeError, RecursionError):
        return None


def drop_redundant_navigation(plan: list[tuple[str, dict]]) -> list[tuple[str, dict]]:
    """Remove `navigate` steps to the place the robot is already at."""
    kept, here = [], None
    for name, args in plan:
        if name == "navigate":
            if here is not None and args == {"location": here}:
                continue
            here = args.get("location")
        elif name in ("follow", "guide"):
            here = args.get("to_location")
        elif name == "throw_in_trash":  # drives to a bin by itself
            here = None
        kept.append((name, args))
    return kept


def _step_credit(pred: tuple[str, dict], gold: tuple[str, dict]) -> float:
    if pred[0] != gold[0]:
        return 0.0
    keys = set(pred[1]) | set(gold[1])
    if not keys:
        return 1.0
    right = sum(k in pred[1] and k in gold[1] and pred[1][k] == gold[1][k] for k in keys)
    return TOOL_CREDIT + (1 - TOOL_CREDIT) * right / len(keys)


def _weight(step: tuple[str, dict]) -> float:
    return STEP_WEIGHTS.get(step[0], 1.0)


def score_plan(predicted, expected) -> dict:
    """Score one plan. Returns valid, step_f1, exact and score (all 0..1)."""
    gold = parse_plan(expected)
    if gold is None:
        raise ValueError("the expected plan is not a valid plan")
    pred = parse_plan(predicted)
    if pred is None:
        return {"valid": 0.0, "step_f1": 0.0, "exact": 0.0, "score": 0.0}

    best = [[0.0] * (len(gold) + 1) for _ in range(len(pred) + 1)]
    for i, p in enumerate(pred, 1):
        for j, g in enumerate(gold, 1):
            best[i][j] = max(
                best[i - 1][j],
                best[i][j - 1],
                best[i - 1][j - 1] + _weight(g) * _step_credit(p, g),
            )
    total = sum(map(_weight, pred)) + sum(map(_weight, gold))
    step_f1 = 2 * best[-1][-1] / total if total else 1.0
    exact = float(pred == gold)
    return {
        "valid": 1.0,
        "step_f1": step_f1,
        "exact": exact,
        "score": (1 - EXACT_WEIGHT) * step_f1 + EXACT_WEIGHT * exact,
    }


def score(solution: pd.DataFrame, submission: pd.DataFrame, row_id_column_name: str) -> float:
    """Kaggle entry point: mean row score over the rows in `solution`."""
    if PLAN_COLUMN not in submission.columns:
        raise ParticipantVisibleError(f"Submission must have a '{PLAN_COLUMN}' column.")
    if row_id_column_name in submission.columns:
        if submission[row_id_column_name].duplicated().any():
            raise ParticipantVisibleError(f"Duplicate values in '{row_id_column_name}'.")
        plans = submission.set_index(row_id_column_name)[PLAN_COLUMN]
        missing = ~solution[row_id_column_name].isin(plans.index)
        if missing.any():
            raise ParticipantVisibleError(f"{int(missing.sum())} rows are missing from the submission.")
        predicted = plans.loc[solution[row_id_column_name]]
    else:
        if len(submission) != len(solution):
            raise ParticipantVisibleError("Submission has the wrong number of rows.")
        predicted = submission[PLAN_COLUMN]
    if pandas.api.types.is_numeric_dtype(predicted):
        raise ParticipantVisibleError(f"'{PLAN_COLUMN}' must contain JSON text.")
    rows = [score_plan(p, g)["score"] for p, g in zip(predicted, solution[PLAN_COLUMN])]
    return float(sum(rows) / len(rows))
