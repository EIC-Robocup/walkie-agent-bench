"""Reword a generated command without changing its meaning.

The rulebook passes every generated command through an LLM before it is read to the
robot. Here the rewording comes from phrase banks (JSON), so names, objects and places
are always preserved and the label stays right. phrases/train.json is public. The test
set uses a second bank that stays in private/, so its wording is new to participants.

A bank has `clauses` (one generator template each), `whole` (several templates merged
into one sentence, keyed "kindA+kindB"), `wrap`, `join`, and descriptions of people,
topics and Finals problems.
"""

from __future__ import annotations

import random
import re

from .planner import TALK, object_of, person_of, place_of
from .recorder import Clause

FILLERS = ["uh", "um", "er", "okay so", "like"]
# Speech-to-text slips. Each is recoverable from the arena's word lists.
MISHEARD = {
    "t shirt": "tee shirt", "cheezit": "cheese it", "rubiks cube": "rubik's cube",
    "iced tea": "ice tea", "red bull": "redbull", "tv stand": "t v stand",
    "tv cabinet": "t v cabinet", "bookshelf": "book shelf", "nightstand": "night stand",
    "dishwasher": "dish washer", "cornflakes": "corn flakes", "toothpaste": "tooth paste",
    "jules": "jewels", "axel": "axle", "adel": "adele", "seaweed": "sea weed",
    "their left": "there left", "their right": "there right", "trashbin": "trash bin",
    "mangostane": "mangosteen", "grey": "gray", "fridge": "frige", "krit": "crit",
}


def with_article(noun: str) -> str:
    return ("an " if noun[0].lower() in "aeiou" else "a ") + noun


def clause_fields(clause: Clause, bank: dict, rng: random.Random) -> dict[str, str]:
    """The words a phrase template may use for this clause."""
    s, f = clause.slots, {}
    for slot, name in {"loc": "loc", "loc2": "loc2", "room": "room", "plcmtLoc": "spot",
                       "plcmtLoc2": "spot2", "objComp": "prop", "persInfo": "info",
                       "singCat": "cat", "plurCat": "cats"}.items():
        if slot in s:
            f[name] = s[slot]
    if "obj" in s or "singCat" in s:
        f["obj"] = object_of(s)
        f["a_obj"] = with_article(f["obj"])
    if "talk" in s:
        f["topic"] = rng.choice(bank["topics"][TALK[s["talk"]]])
    if s.keys() & {"loc_room", "inRoom", "atLoc", "room2", "loc2"}:
        place = place_of(s)
        f["to" if s.keys() & {"loc_room", "room2", "loc2"} else "place"] = place
        f["at_place"] = s.get("inRoom") or s.get("atLoc") or ""
    if s.keys() & {"name", "gestPers", "posePers", "colorClothe"}:
        person = person_of(s)
        if "name" in s:
            f["person"] = person
        elif "colorClothe" in s:
            f["person"] = rng.choice(bank["clothing"]).format(cloth=with_article(person))
        else:
            f["person"] = rng.choice(bank["people"][person])
    if "colorClothes" in s:
        f["doing"] = "wearing " + s["colorClothes"]
    elif s.keys() & {"gestPersPlur", "posePersPlur"}:
        f["doing"] = bank["doing"][person_of(s)]
    return f


def reword(clauses: list[Clause], bank: dict, rng: random.Random) -> str:
    """One rewording of a command, as a sentence."""
    fields = [clause_fields(c, bank, rng) for c in clauses]
    parts, i = [], 0
    while i < len(clauses):
        for size in range(len(clauses) - i, 0, -1):
            key = "+".join(c.kind for c in clauses[i:i + size])
            options = bank["whole"].get(key, []) if size > 1 else bank["clauses"][key]
            # Merged forms are preferred but not always used.
            if options and (size == 1 or rng.random() < 0.7):
                merged = {k: v for f in fields[i:i + size] for k, v in f.items()}
                parts.append(rng.choice(options).format(**merged))
                i += size
                break
    # A phrase ending in '?' or '.' is a full sentence and takes no wrapper.
    if any(p[-1] in "?." for p in parts):
        sentences = [p if p[-1] in "?." else p + "." for p in parts]
        return " ".join(s[0].upper() + s[1:] for s in sentences)
    text = parts[0]
    for part in parts[1:]:
        text += rng.choice(bank["join"]) + part
    text = rng.choice(bank["wrap"]).format(text)
    return text[0].upper() + text[1:]


def as_transcript(text: str, rng: random.Random) -> str:
    """Make a sentence look like raw speech-to-text output."""
    text = re.sub(r"[^\w\s']", "", text.lower())
    for word, heard in MISHEARD.items():
        if rng.random() < 0.5:
            text = re.sub(rf"\b{word}\b", heard, text)
    words = text.split()
    for _ in range(rng.randint(1, 2)):
        words.insert(rng.randrange(len(words) + 1) if rng.random() < 0.5 else 0, rng.choice(FILLERS))
    if rng.random() < 0.4:  # a repeated function word
        spots = [i for i, w in enumerate(words) if w in ("the", "to", "and", "me", "in", "from")]
        if spots:
            i = rng.choice(spots)
            words.insert(i, words[i])
    return " ".join(words)
