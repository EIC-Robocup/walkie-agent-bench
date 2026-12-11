"""Build the dataset: train (public) and test (needs private/)."""

from __future__ import annotations

import json
import random
import re
from collections import Counter
from pathlib import Path

import pandas as pd

from ..arenas import REPO, home_of, load_arenas, location_names
from ..tools import TOOLS
from .phrasing import as_transcript, reword, with_article
from .planner import Planner, object_of
from .recorder import Clause, make_recorder

TRAIN_SEED = 2027
TRAIN_ARENAS = {"template2026": 0.34, "salvador2025": 0.33, "germanopen2026": 0.33}
# Half of the test rows are in arenas that have no labelled example, as on competition day.
TEST_ARENAS = {"template2026": 0.17, "salvador2025": 0.17, "germanopen2026": 0.16,
               "incheon2026": 0.25, "bangkok_home": 0.25}
TRAIN_STYLES = {"official": 0.35, "reworded": 0.45, "transcript": 0.20}
TEST_STYLES = {"official": 0.20, "reworded": 0.55, "transcript": 0.25}


# Three commands in one message, as GPSR allows, with the turns that spoken requests take.
TWISTS = ["reorder", "cancel", "correct", "again", "same_place", "put_away"]
HOW_MANY = {1: 0.15, 2: 0.55, 3: 0.30}  # twists per message
COMMANDS_TAKEN = {"reorder": 0, "cancel": 1, "correct": 1, "again": 1, "same_place": 2, "put_away": 1}
ORDINALS = ["first", "second", "third"]
SWAPPABLE = ("obj", "name", "room", "loc", "plcmtLoc", "plcmtLoc2")
# Commands whose person or object is simply at one place, so "where the coke was at first" is clear.
STAYS_PUT = {"takeObjFromPlcmt": ("obj", "plcmtLoc"), "bringMeObjFromPlcmt": ("obj", "plcmtLoc"),
             "findObjInRoom": ("obj", "room"), "findPrsInRoom": ("name", "room"),
             "meetPrsAtBeac": ("name", "room"), "greetNameInRm": ("name", "room")}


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

    # --- several commands at once --------------------------------------------------
    def values(self, arena: str, slot: str) -> list[str]:
        world = self.arenas[arena]
        if slot in ("obj", "name"):
            return world["names"] if slot == "name" else [o for c in world["categories"] for o in c["objects"]]
        if slot == "room":
            return world["rooms"]
        return [p["name"] for p in world["locations"] if p["placement"] or slot == "loc"]

    def swap(self, arena: str, texts: list[str], clauses: list[Clause]) -> tuple[str, str, list[Clause]] | None:
        """(old value, new value, the command with the new value). The old value was said
        exactly once and the new one never, so nobody has to guess what changes."""
        said = " ".join(texts).lower()
        spots = [(i, slot) for i, c in enumerate(clauses) for slot in c.slots
                 if slot in SWAPPABLE and said.count(c.slots[slot].lower()) == 1]
        if not spots:
            return None
        i, slot = self.rng.choice(spots)
        unsaid = [v for v in self.values(arena, slot) if v.lower() not in said]
        if not unsaid:
            return None
        changed = [Clause(c.kind, dict(c.slots)) for c in clauses]
        old, new = changed[i].slots[slot], self.rng.choice(unsaid)
        changed[i].slots[slot] = new
        return old, new, changed

    def refer(self, arena: str, texts: list[str], commands: list[list[Clause]], a: int, b: int) -> bool:
        """Say a place of command `b` as "the same place where the coke was at first", the coke being
        in `a`. "At first", because by then the robot may have moved it."""
        first = commands[a][0]
        what, where = STAYS_PUT.get(first.kind, (None, None))
        if what not in first.slots or any("follow" in c.kind or "guide" in c.kind for c in commands[a]):
            return False
        said, place = " ".join(texts).lower(), first.slots[where]
        if said.count(first.slots[what].lower()) != 1:
            return False
        for clause in commands[b]:
            for slot in ("loc", "room", "plcmtLoc", "plcmtLoc2"):
                old = clause.slots.get(slot)
                if (old and said.count(old.lower()) == 1 and f"the {old}".lower() in texts[b].lower()
                        and said.count(place.lower()) == 1 and place in self.values(arena, slot)):
                    thing = first.slots[what] if what == "name" else "the " + first.slots[what]
                    phrase = self.rng.choice(self.bank["multi"]["same_place"]).format(thing=thing)
                    texts[b] = re.sub(re.escape(old), phrase, texts[b], flags=re.I)
                    clause.slots[slot] = place
                    return True
        return False

    def put_away(self, arena: str, texts: list[str], clauses: list[Clause], index: int) -> bool:
        """Say where an object goes as "the place where it belongs"."""
        source, target = clauses[0].slots, clauses[-1].slots
        if clauses[-1].kind != "placeObjOnPlcmt":
            return False
        thing = next((object_of(c.slots) for c in clauses if {"obj", "singCat"} & set(c.slots)), None)
        old = target["plcmtLoc2"]
        home = home_of(self.arenas[arena], thing)
        if (home in source.values() or texts[index].lower().count(old.lower()) != 1
                or f"the {old}".lower() not in texts[index].lower()):
            return False
        phrase = self.rng.choice(self.bank["multi"]["put_away"])
        texts[index] = re.sub(re.escape(old), phrase, texts[index], flags=re.I)
        target["plcmtLoc2"] = home
        return True

    def try_multi(self, arena: str, style: str, twists: set[str]) -> tuple[str, list[list[Clause]]] | None:
        words, texts, commands = self.bank["multi"], [], []
        while len(commands) < 3:
            # Spoken as one message, so the transcript noise is added to the whole, later.
            category = "objects" if "put_away" in twists and not commands else ""
            text, clauses = self.command(arena, "official" if style == "official" else "reworded", category)
            if clauses[0].kind not in {c[0].kind for c in commands}:
                texts.append(text if text[-1] in ".?!" else text + ".")
                commands.append(clauses)
        pairs = list(zip(texts, commands))
        self.rng.shuffle(pairs)
        texts, commands = [t for t, _ in pairs], [c for _, c in pairs]

        # Every twist gets commands of its own, so two of them never change the same thing.
        free = [0, 1, 2]
        if "put_away" in twists:
            index = next((i for i in free if self.put_away(arena, texts, commands[i], i)), None)
            if index is None:
                return None
            free.remove(index)
        if "same_place" in twists:
            pair = next(((a, b) for a in free for b in free if a < b and self.refer(arena, texts, commands, a, b)), None)
            if pair is None:
                return None
            free = [i for i in free if i not in pair]
        target, edits, order = {}, [], list(commands)
        for twist in ("correct", "again", "cancel"):
            if twist in twists:
                target[twist] = self.rng.choice(free)
                free.remove(target[twist])
        said = " ".join(texts).lower()

        def which(index: int) -> str | None:
            """'second task', or by content: ordinals are unclear once the order has changed."""
            if "reorder" not in twists:
                return ORDINALS[index] + " task"
            marks = [c.slots[s] for c in commands[index] for s in ("name", "obj") if s in c.slots]
            marks = [m for m in marks if said.count(m.lower()) == 1]
            return f"task with {self.rng.choice(marks)}" if marks else None

        repeat = None
        for twist, index in target.items():
            if twist == "cancel":
                old = new = changed = None
            else:
                swap = self.swap(arena, texts, commands[index])
                if swap is None:
                    return None
                old, new, changed = swap
            task = which(index) if twist != "correct" else ""
            if task is None or task and old and old in task and twist == "again" and "reorder" not in twists:
                return None
            edits.append((twist, self.rng.choice(words[twist]).format(old=old, new=new, task=task)))
            if twist == "correct":
                order[index] = changed
            elif twist == "again":
                repeat = changed
            else:
                order[index] = None
        if "reorder" in twists:
            order = [order[-1], *order[:-1]]
        order = [c for c in order if c is not None] + ([repeat] if repeat else [])

        parts, names = [], self.arenas[arena]["names"]
        for i, text in enumerate(texts):
            lead = self.rng.choice(words["first" if i == 0 else "reorder" if i == 2 and "reorder" in twists else "next"])
            own_sentence = not lead or lead[-2] == "."
            if not own_sentence and not text.startswith(("I ", "I'", *names)):
                text = text[0].lower() + text[1:]
            parts.append(lead + (text[0].upper() + text[1:] if own_sentence else text))
        parts += [text for twist in ("correct", "cancel", "again") for t, text in edits if t == twist]
        return " ".join(parts), order

    def multi(self, arena: str, style: str) -> dict:
        """Three commands in one message. The plan follows what the speaker finally wants,
        one command after the other."""
        while True:  # each twist takes commands of its own, and there are only three
            twists = set(self.rng.sample(TWISTS, pick(HOW_MANY, self.rng)))
            if sum(COMMANDS_TAKEN[t] for t in twists) <= 3:
                break
        while (made := self.try_multi(arena, style, twists)) is None:
            pass
        text, order = made
        planner = Planner(self.arenas[arena])
        for clauses in order:
            planner.run(clauses)
        return {"task": "multi", "arena": arena, "input": as_transcript(text, self.rng) if style == "transcript" else text,
                "plan": planner.plan, "kind": "+".join(t for t in TWISTS if t in twists), "style": style}

    def multi_split(self, n: int, arena_weights: dict) -> pd.DataFrame:
        rows, seen = [], set()
        while len(rows) < n:
            row = self.multi(pick(arena_weights, self.rng), pick(self.styles, self.rng))
            if row["input"].lower() not in seen:
                seen.add(row["input"].lower())
                rows.append(row)
        return pd.DataFrame(rows)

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


def build_train(out: Path, n_gpsr: int = 1700, n_finals: int = 700, n_multi: int = 800) -> pd.DataFrame:
    arenas = load_arenas()
    bank = json.loads((REPO / "phrases" / "train.json").read_text(encoding="utf-8"))
    builder = Builder(TRAIN_SEED, bank, {a: arenas[a] for a in TRAIN_ARENAS}, TRAIN_STYLES)
    df = builder.split(n_gpsr, n_finals, TRAIN_ARENAS, set())
    # A separate builder, so the rows above do not depend on how many of these there are.
    builder = Builder(TRAIN_SEED + 1, bank, builder.arenas, TRAIN_STYLES)
    df = _finish(pd.concat([df, builder.multi_split(n_multi, TRAIN_ARENAS)], ignore_index=True), "train")
    out.mkdir(parents=True, exist_ok=True)
    df.to_csv(out / "train.csv", index=False)
    (out / "arenas.json").write_text(json.dumps(arenas, indent=1, ensure_ascii=False), encoding="utf-8")
    (out / "tools.json").write_text(json.dumps(TOOLS, indent=1, ensure_ascii=False), encoding="utf-8")
    return df


def build_test(out: Path, private: Path, n_gpsr: int = 200, n_finals: int = 100,
               n_multi: int = 300) -> pd.DataFrame:
    """Write test.csv and sample_submission.csv to `out`, and solution.csv to `private`."""
    config = json.loads((private / "test_config.json").read_text())
    bank = json.loads((REPO / config["phrases"]).read_text(encoding="utf-8"))
    train = pd.read_csv(out / "train.csv")
    seen = set(zip(train["arena"], train["input"].str.lower()))
    builder = Builder(config["seed"], bank, load_arenas(), TEST_STYLES)
    df = builder.split(n_gpsr, n_finals, TEST_ARENAS, seen)
    builder = Builder(config["seed"] + 1, bank, builder.arenas, TEST_STYLES)
    df = _finish(pd.concat([df, builder.multi_split(n_multi, TEST_ARENAS)], ignore_index=True), "test")

    # 40% public / 60% private leaderboard, balanced over task and arena.
    df["Usage"] = "Private"
    for _, group in df.groupby(["task", "arena"]):
        df.loc[group.sample(frac=0.4, random_state=config["seed"] % 2**32).index, "Usage"] = "Public"

    df[["id", "task", "arena", "input"]].to_csv(out / "test.csv", index=False)
    df[["id"]].assign(plan="[]").to_csv(out / "sample_submission.csv", index=False)
    df[["id", "plan", "Usage"]].to_csv(private / "solution.csv", index=False)
    df.drop(columns="input").to_csv(private / "test_labelled.csv", index=False)
    return df
