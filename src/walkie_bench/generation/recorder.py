"""The official CommandGenerator, instrumented to remember what it generated.

The official code stays untouched and is fetched at a pinned commit (it has no license
file, so it is not copied into this repo). `RecordingGenerator` consumes random numbers
in the same order as the original, so the same seed gives the same sentence
(tests/test_generation.py checks this), but it also returns which template was used and
which value went into which slot. Labels are built from that record, never from the text.
"""

from __future__ import annotations

import random
import re
import subprocess
import sys
from dataclasses import dataclass, field
from types import SimpleNamespace

from ..arenas import REPO, location_names

UPSTREAM_URL = "https://github.com/RoboCupAtHome/CommandGenerator.git"
UPSTREAM_COMMIT = "fa8b9ad"
UPSTREAM_DIR = REPO / "third_party" / "CommandGenerator"

_MARK = re.compile(r"⟦(\d+)\|(\w+)\|([^⟧]*)⟧")


@dataclass
class Clause:
    """One generator template and the values drawn for its slots."""

    kind: str
    slots: dict[str, str] = field(default_factory=dict)


def fetch_upstream() -> None:
    if not UPSTREAM_DIR.exists():
        subprocess.run(["git", "clone", "-q", UPSTREAM_URL, str(UPSTREAM_DIR)], check=True)
    subprocess.run(["git", "-C", str(UPSTREAM_DIR), "checkout", "-q", UPSTREAM_COMMIT], check=True)


def official_modules():
    if not UPSTREAM_DIR.exists():
        raise FileNotFoundError("Official generator not found. Run: walkie-bench fetch")
    src = str(UPSTREAM_DIR / "src")
    if src not in sys.path:
        sys.path.insert(0, src)
    from robocupathome_generator import egpsr_commands, gpsr_commands

    return gpsr_commands, egpsr_commands


def knowledge(arena: dict) -> SimpleNamespace:
    """Our arena JSON in the shape the official generator reads."""
    return SimpleNamespace(
        names=arena["names"],
        rooms=arena["rooms"],
        locations=location_names(arena),
        placement_locations=[loc["name"] for loc in arena["locations"] if loc["placement"]],
        objects=[o for c in arena["categories"] for o in c["objects"]],
        object_categories_singular=[c["singular"] for c in arena["categories"]],
        object_categories_plural=[c["plural"] for c in arena["categories"]],
    )


def strip_marks(text: str) -> str:
    return _MARK.sub(lambda m: m.group(3), text)


def make_recorder(arena: dict):
    """Build a RecordingGenerator over one arena."""
    official = official_modules()[0].CommandGenerator

    class RecordingGenerator(official):
        def record(self, category: str = "") -> tuple[str, list[Clause]]:
            """Generate one command: (official text, clauses in spoken order)."""
            self._clauses, self._stack, self._pending = [], [], {}
            text = self.generate_command_start(category)
            return text, self._clauses

        def record_placeholders(self, template: str) -> tuple[str, dict[str, str]]:
            """Fill a loose template, as the Finals (EGPSR) generator does."""
            self._clauses, self._stack, self._pending = [Clause("loose")], [0], {}
            text = self._collect(self.insert_all_placeholders(template))
            return text, self._clauses[0].slots

        def _collect(self, text: str) -> str:
            for index, slot, value in _MARK.findall(text):
                self._clauses[int(index)].slots[slot] = value
            return strip_marks(text)

        # --- hooks on the official methods -------------------------------------
        def _weighted_choice(self, weighted_list):
            kind = super()._weighted_choice(weighted_list)
            self._clauses.append(Clause(kind))
            self._stack.append(0)
            return kind

        def _generate_followup(self, command, cmd_category=""):
            self._clauses.append(Clause(command))
            self._stack.append(len(self._clauses) - 1)
            text = super()._generate_followup(command, cmd_category)
            self._stack.pop()
            return text

        def insert_placeholders(self, ph):
            name = ph.strip("{}")
            slot = random.choice(name.split("_")) if "_" in name else name
            value = super().insert_placeholders(slot)
            if name == "loc_room":  # keep the destination apart from a {loc} origin
                slot = name
            if value.startswith("{"):  # {art}, {loc2}, ...: the official code fills these later
                # The enclosing template sees the hole again, so the first owner counts.
                self._pending.setdefault(slot, self._stack[-1])
                return value
            if slot.endswith(("Verb", "Prep")):
                return value
            return f"⟦{self._stack[-1]}|{slot}|{value}⟧"

        def _resolve_duplicates(self, text):
            before = text
            text = super()._resolve_duplicates(text)
            for slot in ("loc2", "room2", "plcmtLoc2"):
                hole = "{" + slot + "}"
                if hole in before:
                    head, tail = before.split(hole)
                    # The other holes never co-occur in one command, so the rest is unchanged.
                    value = text[len(head): len(text) - len(tail)]
                    text = f"{head}⟦{self._pending[slot]}|{slot}|{value}⟧{tail}"
            return text

        def _fix_articles(self, text):
            return super()._fix_articles(self._collect(text))

    return RecordingGenerator(knowledge(arena))
