"""Checks on the labels. Needs the official generator: walkie-bench fetch."""

import json
import random

import pandas as pd
import pytest

from walkie_bench.arenas import REPO, load_arenas, location_names
from walkie_bench.generation import recorder
from walkie_bench.generation.phrasing import reword
from walkie_bench.generation.planner import GESTURES, TALK, Planner
from walkie_bench.metric import score_plan
from walkie_bench.tools import PERSON_STATES, TOPICS, validate_call

needs_upstream = pytest.mark.skipif(not recorder.UPSTREAM_DIR.exists(), reason="run: walkie-bench fetch")
ARENAS = load_arenas()


@needs_upstream
@pytest.mark.parametrize("arena", ARENAS)
def test_recording_does_not_change_the_official_sentences(arena):
    official = recorder.official_modules()[0].CommandGenerator(recorder.knowledge(ARENAS[arena]))
    ours = recorder.make_recorder(ARENAS[arena])
    for seed in range(1500):
        random.seed(seed)
        expected = official.generate_command_start()
        random.seed(seed)
        text, clauses = ours.record()
        assert text == expected
        assert clauses
        for clause in clauses:
            for value in clause.slots.values():
                assert value in text


@needs_upstream
def test_every_official_template_has_a_planner_rule_and_phrases():
    official = recorder.make_recorder(ARENAS["template2026"])
    bank = json.loads((REPO / "phrases/train.json").read_text())
    for kind in [*official.templates, *official.followup_templates]:
        assert hasattr(Planner, "on_" + kind)
        assert kind in bank["clauses"]
    assert set(GESTURES) == set(official.gesture_person_list + official.pose_person_list)
    assert set(GESTURES.values()) == set(PERSON_STATES) == set(bank["people"]) == set(bank["doing"])
    assert set(TALK) == set(official.talk_list)
    assert set(TALK.values()) == set(TOPICS) - {"result"} == set(bank["topics"])


@needs_upstream
def test_rewording_keeps_every_place_name_and_object():
    bank = json.loads((REPO / "phrases/train.json").read_text())
    generator, rng = recorder.make_recorder(ARENAS["template2026"]), random.Random(0)
    random.seed(0)
    for _ in range(3000):
        _, clauses = generator.record()
        text = reword(clauses, bank, rng).lower()
        for clause in clauses:
            for slot, value in clause.slots.items():
                if slot in ("name", "room", "room2", "loc", "loc2", "loc_room", "plcmtLoc", "plcmtLoc2",
                            "obj", "singCat", "plurCat", "colorClothe", "colorClothes", "persInfo", "objComp"):
                    assert value.lower() in text, (text, clause)


def labelled_files():
    files = [REPO / "data/v1/train.csv", REPO / "private/test_labelled.csv"]
    return [f for f in files if f.exists()]


@pytest.mark.parametrize("path", labelled_files(), ids=lambda p: p.stem)
def test_labels_are_valid_and_use_arena_words(path):
    for row in pd.read_csv(path).itertuples():
        arena, plan = ARENAS[row.arena], json.loads(row.plan)
        places = {*arena["rooms"], *location_names(arena), arena["instruction_point"]}
        objects = {o for c in arena["categories"] for o in [c["singular"], *c["objects"]]} | {"laundry basket"}
        assert plan and score_plan(row.plan, row.plan)["score"] == 1
        for step in plan:
            assert validate_call(step) == []
            args = step["arguments"]
            assert args.get("location", "kitchen") in places
            assert args.get("to_location", "kitchen") in places
            if "object" in args:
                assert args["object"] in objects


def test_splits_do_not_overlap_and_test_has_no_labels():
    train, test = (pd.read_csv(REPO / f"data/v1/{n}.csv") for n in ("train", "test"))
    keys = [set(zip(df["arena"], df["input"].str.lower())) for df in (train, test)]
    assert not keys[0] & keys[1]
    assert list(test.columns) == ["id", "task", "arena", "input"]
    assert {"incheon2026", "bangkok_home"} <= set(test["arena"]) - set(train["arena"])
