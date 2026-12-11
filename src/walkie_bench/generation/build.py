"""Build the dataset: train (public) and test (needs private/)."""

from __future__ import annotations

import json
import random
from collections import Counter
from pathlib import Path

import pandas as pd

from ..arenas import REPO, home_of, load_arenas, location_names
from ..tools import TOOLS
from .phrasing import as_transcript, reword, with_article
from .planner import Planner, place_of
from .recorder import Clause, make_recorder

TRAIN_SEED = 2027
TRAIN_ARENAS = {"template2026": 0.34, "salvador2025": 0.33, "germanopen2026": 0.33}
# Half of the test rows are in arenas that have no labelled example, as on competition day.
TEST_ARENAS = {"template2026": 0.17, "salvador2025": 0.17, "germanopen2026": 0.16,
               "incheon2026": 0.25, "bangkok_home": 0.25}
TRAIN_STYLES = {"official": 0.35, "reworded": 0.45, "transcript": 0.20}
TEST_STYLES = {"official": 0.20, "reworded": 0.55, "transcript": 0.25}


def pick(weights: dict, rng: random.Random):
    return rng.choices(list(weights), weights=list(weights.values()))[0]


def goes_nowhere(clauses: list[Clause]) -> bool:
    """The generator may ask to guide someone to where they already are."""
    return any("loc_room" in c.slots and c.slots["loc_room"] == c.slots.get("loc") for c in clauses)


class Builder:
    def __init__(self, seed: int, bank: dict, arenas: dict, styles: dict):
        self.rng = random.Random(seed)
        random.seed(seed)  # the official generator draws from the global generator
        self.bank, self.arenas, self.styles = bank, arenas, styles
        self.recorders = {name: make_recorder(a) for name, a in arenas.items()}

    def command(self, arena: str, style: str, category: str = "") -> tuple[str, list[Clause]]:
        while True:
            text, clauses = self.recorders[arena].record(category)
            if not goes_nowhere(clauses):
                break
        if style != "official":
            text = reword(clauses, self.bank, self.rng)
        if style == "transcript":
            text = as_transcript(text, self.rng)
        return text, clauses

    # --- GPSR ----------------------------------------------------------------------
    def gpsr(self, arena: str, style: str) -> dict:
        text, clauses = self.command(arena, style)
        return {
            "task": "gpsr", "arena": arena, "input": text,
            "plan": Planner(self.arenas[arena]).run(clauses),
            "kind": clauses[0].kind, "style": style,
        }

    # --- Finals --------------------------------------------------------------------
    def problem(self, arena: str, kind: str, style: str) -> tuple[str, list[Clause]]:
        """One household problem: (what the robot notices, clauses)."""
        recorder, world = self.recorders[arena], self.arenas[arena]
        request, clauses, fields = "", [], {}
        # The loose templates are the ones in the official EgpsrCommandGenerator.
        if kind in ("person_request", "guest"):
            request, clauses = self.command(arena, style)
        if kind == "trash":
            _, slots = recorder.record_placeholders("Put an object on the floor {inRoom}")
            slots["obj"] = self.rng.choice([o for c in world["categories"] for o in c["objects"]])
            fields["at_place"] = slots["inRoom"]
        elif kind == "misplaced":
            while True:
                _, slots = recorder.record_placeholders("The {obj} is at the {plcmtLoc}")
                if home_of(world, slots["obj"]) != slots["plcmtLoc"]:
                    break
        elif kind == "laundry":
            while True:
                _, slots = recorder.record_placeholders("The laundry basket is at the {plcmtLoc}")
                if slots["plcmtLoc"] != "washing machine":
                    break
        elif kind == "person_request":
            _, slots = recorder.record_placeholders("There is a person at the {loc}")
        else:
            slots = {}
        fields |= {"spot": slots.get("plcmtLoc"), "loc": slots.get("loc"), "request": request}
        if "obj" in slots:
            fields |= {"obj": slots["obj"], "a_obj": with_article(slots["obj"])}
        fields |= {k[0].upper() + k[1:]: v[0].upper() + v[1:] for k, v in fields.items() if v}
        text = self.rng.choice(self.bank["finals"][kind]).format(**fields)
        return text, [Clause(kind, slots), *clauses]

    def finals(self, arena: str, style: str) -> dict:
        world, places = self.arenas[arena], location_names(self.arenas[arena])
        weights = {"trash": 2, "misplaced": 3, "person_request": 3, "dishwasher": 1}
        if "washing machine" in places:
            weights["laundry"] = 1
        if "exit" in places:
            weights["guest"] = 1.5
        planner, lines, kinds = Planner(world), [], []
        for number in range(1, pick({1: 0.35, 2: 0.4, 3: 0.25}, self.rng) + 1):
            kind = pick(weights, self.rng)
            del weights[kind]  # the rulebook penalizes repeating a problem category
            text, clauses = self.problem(arena, kind, style)
            lines.append(f"{number}. {text}")
            kinds.append(kind)
            planner.run(clauses)
        if style == "transcript" and not {"person_request", "guest"} & set(kinds):
            style = "reworded"  # only spoken requests go through speech-to-text
        return {
            "task": "finals", "arena": arena, "input": "\n".join(lines), "plan": planner.plan,
            "kind": "+".join(kinds), "style": style,
        }

    # --- split ---------------------------------------------------------------------
    def split(self, n_gpsr: int, n_finals: int, arena_weights: dict, seen: set) -> pd.DataFrame:
        rows: list[dict] = []
        # The official weights make a third of all commands start with "go to". Cap every
        # template so that rare ones are measured too.
        kinds = {k for r in self.recorders.values() for k, _ in r.person_cmd_list + r.object_cmd_list}
        cap = {k: round(2.0 * n_gpsr / len(kinds)) for k in kinds} | {"goToLoc": round(0.2 * n_gpsr)}
        count: Counter = Counter()
        while sum(count.values()) < n_gpsr:
            arena, style = pick(arena_weights, self.rng), pick(self.styles, self.rng)
            row = self.gpsr(arena, style)
            key = (arena, row["input"].lower())
            if key in seen or count[row["kind"]] >= cap[row["kind"]]:
                continue
            seen.add(key)
            rows.append(row)
            count[row["kind"]] += 1
        while len(rows) < n_gpsr + n_finals:
            arena, style = pick(arena_weights, self.rng), pick(self.styles, self.rng)
            row = self.finals(arena, style)
            key = (arena, row["input"].lower())
            if key not in seen:
                seen.add(key)
                rows.append(row)
        self.rng.shuffle(rows)
        return pd.DataFrame(rows)


def _finish(df: pd.DataFrame, prefix: str) -> pd.DataFrame:
    df.insert(0, "id", [f"{prefix}_{i:05d}" for i in range(len(df))])
    df["plan"] = [json.dumps(p, ensure_ascii=False) for p in df["plan"]]
    return df


def build_train(out: Path, n_gpsr: int = 1700, n_finals: int = 700) -> pd.DataFrame:
    arenas = load_arenas()
    bank = json.loads((REPO / "phrases" / "train.json").read_text(encoding="utf-8"))
    builder = Builder(TRAIN_SEED, bank, {a: arenas[a] for a in TRAIN_ARENAS}, TRAIN_STYLES)
    df = _finish(builder.split(n_gpsr, n_finals, TRAIN_ARENAS, set()), "train")
    out.mkdir(parents=True, exist_ok=True)
    df.to_csv(out / "train.csv", index=False)
    (out / "arenas.json").write_text(json.dumps(arenas, indent=1, ensure_ascii=False), encoding="utf-8")
    (out / "tools.json").write_text(json.dumps(TOOLS, indent=1, ensure_ascii=False), encoding="utf-8")
    return df


def build_test(out: Path, private: Path, n_gpsr: int = 420, n_finals: int = 180) -> pd.DataFrame:
    """Write test.csv and sample_submission.csv to `out`, and solution.csv to `private`."""
    config = json.loads((private / "test_config.json").read_text())
    bank = json.loads((REPO / config["phrases"]).read_text(encoding="utf-8"))
    train = pd.read_csv(out / "train.csv")
    seen = set(zip(train["arena"], train["input"].str.lower()))
    builder = Builder(config["seed"], bank, load_arenas(), TEST_STYLES)
    df = _finish(builder.split(n_gpsr, n_finals, TEST_ARENAS, seen), "test")

    # 40% public / 60% private leaderboard, balanced over task and arena.
    df["Usage"] = "Private"
    for _, group in df.groupby(["task", "arena"]):
        df.loc[group.sample(frac=0.4, random_state=config["seed"] % 2**32).index, "Usage"] = "Public"

    df[["id", "task", "arena", "input"]].to_csv(out / "test.csv", index=False)
    df[["id"]].assign(plan="[]").to_csv(out / "sample_submission.csv", index=False)
    df[["id", "plan", "Usage"]].to_csv(private / "solution.csv", index=False)
    df.drop(columns="input").to_csv(private / "test_labelled.csv", index=False)
    return df
