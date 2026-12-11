import json

import pandas as pd
import pytest

from walkie_bench.metric import ParticipantVisibleError, score, score_plan


def plan(*steps):
    return json.dumps([{"name": n, "arguments": a} for n, a in steps])


GOLD = plan(
    ("navigate", {"location": "cabinet"}),
    ("find_object", {"object": "coke"}),
    ("pick", {"object": "coke"}),
    ("navigate", {"location": "instruction point"}),
    ("deliver", {"object": "coke", "recipient": "me"}),
)


def test_perfect_plan():
    assert score_plan(GOLD, GOLD) == {"valid": 1.0, "step_f1": 1.0, "exact": 1.0, "score": 1.0}


@pytest.mark.parametrize("bad", [None, float("nan"), "", "[]", "not json", "{}", "[1]", '[{"name": 3}]',
                                 '[{"name": "pick", "arguments": [1]}]', "[" * 5000, "[]" * 2, 7])
def test_garbage_scores_zero(bad):
    assert score_plan(bad, GOLD)["score"] == 0


def test_spelling_variants_and_redundant_navigation_are_free():
    steps = json.loads(GOLD.replace("instruction point", "The Instruction_Point"))
    steps.insert(1, steps[0])
    steps[2]["arguments"] = json.dumps(steps[2]["arguments"])  # OpenAI style
    assert score_plan(json.dumps(steps), GOLD)["score"] == 1


def test_mistakes_cost_points_in_a_sensible_order():
    steps = json.loads(GOLD)
    wrong_argument = json.loads(GOLD)
    wrong_argument[1]["arguments"]["object"] = "pepsi"
    cases = {
        "one wrong argument": wrong_argument,
        "one extra step": steps + [{"name": "greet", "arguments": {"person": "Ana"}}],
        "missing pick": steps[:2] + steps[3:],
        "reversed": steps[::-1],
        "spam": steps * 8,
    }
    got = {k: score_plan(json.dumps(v), GOLD)["score"] for k, v in cases.items()}
    assert all(0 < v < 0.5 for v in got.values()), got
    assert min(got["one wrong argument"], got["missing pick"]) > got["reversed"], got
    assert got["one extra step"] > got["spam"]


def test_kaggle_entry_point():
    solution = pd.DataFrame({"id": ["a", "b"], "plan": [GOLD, GOLD], "Usage": ["Public", "Private"]})
    shuffled = pd.DataFrame({"id": ["b", "a"], "plan": ["[]", GOLD]})
    assert score(solution, shuffled, "id") == 0.5
    for broken in (shuffled.drop(columns="plan"), shuffled.iloc[:1], pd.concat([shuffled, shuffled]),
                   shuffled.assign(plan=1.0)):
        with pytest.raises(ParticipantVisibleError):
            score(solution, broken, "id")
