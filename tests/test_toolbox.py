"""Custom tools, plan checks, finals splitting and the fallback pipeline."""

import json

import pandas as pd
import pytest

from walkie_bench.arenas import load_arenas
from walkie_bench.checks import check_plan
from walkie_bench.cli import DATA
from walkie_bench.example_toolbox import box as example
from walkie_bench.metric import score_plan
from walkie_bench.pipelines import fallback, llm, rule_based
from walkie_bench.pipelines.base import Sample
from walkie_bench.prompting import extract_plan, split_finals
from walkie_bench.toolbox import Toolbox, ToolError, step
from walkie_bench.tools import TOOLS

ARENAS = load_arenas()
TRAIN = pd.read_csv(DATA / "train.csv")
ROWS = [{**r, "plan": json.loads(r["plan"])} for r in TRAIN.to_dict("records")]
BRING = [step("navigate", location="bed"), step("find_object", object="dish"), step("pick", object="dish")]


def test_me_follows_the_task():
    call = step("bring_to_me", object="dish", source="bed")
    arena = ARENAS["template2026"]
    gpsr = example.expand([call], "gpsr", arena)
    assert gpsr == [*BRING, step("navigate", location="instruction point"), step("deliver", object="dish", recipient="me")]
    meet = [step("navigate", location="armchair"), step("report_problem", problem="person_request")]
    assert example.expand([*meet, call], "finals", arena)[-2] == step("navigate", location="armchair")


def test_compressed_answers_expand_to_the_same_plan():
    shorter = 0
    for row in ROWS:
        arena = ARENAS[row["arena"]]
        short = example.compress(row["plan"], row["task"], arena)
        assert example.expand(short, row["task"], arena) == row["plan"], row["id"]
        shorter += len(short) < len(row["plan"])
    assert shorter > 100
    report = example.report(ROWS, ARENAS)
    assert report["rows"] == len(ROWS) and report["calls_after"] < report["calls_before"]
    assert all(report["rows_per_tool"].values())


def test_optional_arguments_and_nested_tools():
    box, arena = Toolbox(TOOLS), ARENAS["template2026"]

    @box.tool("Get an object.", object="what", source="where")
    def fetch(ctx, object, source):
        return [step("navigate", location=source), step("find_object", object=object), step("pick", object=object)]

    @box.tool("Get an object and hand it over.", object="what", source="where", person="who", room="where they are")
    def serve(ctx, object, source, person="me", room=None):
        if person == "me":
            return [step("fetch", object=object, source=source), step("navigate", location=ctx.me),
                    step("deliver", object=object, recipient="me")]
        return [step("fetch", object=object, source=source), step("navigate", location=room),
                step("find_person", person=person), step("deliver", object=object, recipient=person)]

    to_me = box.expand([step("serve", object="dish", source="bed")], "gpsr", arena)
    to_ana = box.expand([step("serve", object="dish", source="bed", person="Ana", room="office")], "gpsr", arena)
    for plan in (to_me, to_ana):
        assert [c["name"] for c in box.compress(plan, "gpsr", arena)] == ["serve"]
        assert box.expand(box.compress(plan, "gpsr", arena), "gpsr", arena) == plan


def test_bad_calls_are_refused_or_skipped():
    arena = ARENAS["template2026"]
    good = step("bring_to_me", object="dish", source="bed")
    for bad in (step("fly"), step("bring_to_me", object="dish"), step("bring_to_me", object="a", source="b", x="c"), "hi"):
        with pytest.raises(ToolError):
            example.expand([bad], "gpsr", arena)
        assert len(example.expand([bad, good], "gpsr", arena, strict=False)) == 5
        assert len(example.skipped) == 1

    box = Toolbox(TOOLS)
    with pytest.raises(ToolError, match="describe"):
        box.tool("Forgets to describe an argument.")(lambda ctx, place: [])

    def navigate(ctx):
        return []

    with pytest.raises(ToolError, match="already a basic tool"):
        box.tool("Clashes.")(navigate)

    @box.tool("Calls itself.")
    def loop(ctx):
        return [step("loop")]

    with pytest.raises(ToolError, match="nested"):
        box.expand([step("loop")], "gpsr", arena)


def test_every_answer_passes_the_checks_and_broken_plans_do_not():
    for row in ROWS:
        assert check_plan(row["plan"], ARENAS[row["arena"]], TOOLS) == [], row["id"]
    arena = ARENAS["template2026"]
    good = example.expand([step("bring_to_me", object="dish", source="bed")], "gpsr", arena)
    for broken in ([], None, good[1:], good[:2] + good[3:], [step("navigate", location="moon"), *good[1:]],
                   [*good, step("say", topic="jokes")], [*good, step("bring_to_me")], [*good, "stop"]):
        assert check_plan(broken, arena, TOOLS), broken


def test_openai_style_calls_reach_custom_tools():
    answer = '[{"type": "function", "function": {"name": "bring_to_me", "arguments": "{\\"object\\": \\"dish\\", \\"source\\": \\"bed\\"}"}}]'
    assert json.loads(extract_plan(answer)) == [step("bring_to_me", object="dish", source="bed")]
    assert json.loads(extract_plan('[{"name": "pick", "arguments": "oops"}]'))[0]["arguments"] == "oops"


def test_finals_split_and_join():
    for row in ROWS:
        if row["task"] == "finals":
            parts = split_finals(row["input"], row["plan"])
            assert score_plan([s for _, p in parts for s in p], row["plan"])["exact"] == 1, row["id"]
            for _, part in parts:  # every part makes sense without the others
                assert check_plan(part, ARENAS[row["arena"]], TOOLS) == [], row["id"]
                assert sum(s["name"] in ("report_problem", "open_door") for s in part) == 1
            assert [t for t, _ in parts] == split_finals(row["input"])


class Oracle:
    """Stands in for a perfect model: finds the question in train and answers with its tools."""

    def __init__(self, box, split):
        self.seen, self.answers = [], {}
        for row in ROWS:
            parts = split_finals(row["input"], row["plan"]) if split and row["task"] == "finals" else [(row["input"], row["plan"])]
            for text, plan in parts:
                short = box.compress(plan, row["task"], ARENAS[row["arena"]])
                self.answers[row["arena"], f"[{row['task']}] {text}"] = json.dumps(short)

    def generate(self, chats):
        self.seen += chats
        arena = lambda chat: next(a for a in ARENAS if llm.build_messages("gpsr", "", ARENAS[a], [], ())[0]["content"]
                                  .split("# Arena\n")[1] == chat[0]["content"].split("# Arena\n")[1])
        return [f"Sure: {self.answers[arena(c), c[-1]['content']]}" for c in chats]


@pytest.mark.parametrize("split", [0, 1])
def test_llm_pipeline_with_custom_tools_scores_like_the_basic_one(monkeypatch, split):
    oracle = Oracle(example, split)
    monkeypatch.setattr(llm, "make_backend", lambda *a, **k: oracle)
    pipeline = llm.Pipeline(backend="api", model="x", split=split, toolbox="walkie_bench.example_toolbox:box")
    rows = TRAIN[TRAIN.index % 5 == 0].groupby("task").head(20)
    plans = pipeline.predict_batch([Sample(r.id, r.task, r.input, ARENAS[r.arena]) for r in rows.itertuples()])
    assert [score_plan(p, g)["score"] for p, g in zip(plans, rows.plan)] == [1.0] * len(rows)
    prompt = oracle.seen[0][0]["content"]
    assert "bring_to_me(object, source)" in prompt and "do not repeat its steps" in prompt
    assert any("tidy_up" in m["content"] for c in oracle.seen for m in c if m["role"] == "assistant")


def test_fallback_moves_on_when_a_stage_fails_or_makes_no_sense():
    row = next(r for r in TRAIN.itertuples() if r.style == "official" and r.task == "gpsr")
    sample = Sample(row.id, row.task, row.input, ARENAS[row.arena])
    stage = lambda answer: type("Stage", (), {"predict": lambda self, s: answer() if callable(answer) else answer})()

    def offline():
        raise TimeoutError("no network")

    bad = '[{"name": "navigate", "arguments": {"location": "moon"}}]'
    pipeline = fallback.Pipeline([("api", stage(offline)), ("none", stage(None)), ("local", stage(bad)),
                                  ("rules", rule_based.Pipeline())])
    assert score_plan(pipeline.predict(sample), row.plan)["exact"] == 1 and pipeline.used == {"rules": 1}
    only_bad = fallback.Pipeline([("local", stage(bad))])
    assert json.loads(only_bad.predict(sample)) == json.loads(bad) and only_bad.last_resort == 1


def test_fallback_gives_up_on_a_dead_server_quickly(tmp_path):
    pipeline = fallback.Pipeline("api:m@http://127.0.0.1:9/v1,rules", timeout=1, cache=str(tmp_path / "c.jsonl"))
    row = next(r for r in TRAIN.itertuples() if r.style == "official" and r.task == "gpsr")
    assert pipeline.predict(Sample(row.id, row.task, row.input, ARENAS[row.arena]))
    assert pipeline.used == {"rules": 1}
