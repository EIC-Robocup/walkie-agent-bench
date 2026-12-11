"""Load arena files (arenas/*.json or the bundled arenas.json)."""

from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def load_arenas(path: str | Path | None = None) -> dict[str, dict]:
    path = Path(path or REPO / "arenas")
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    arenas = (json.loads(p.read_text(encoding="utf-8")) for p in sorted(path.glob("*.json")))
    return {a["arena"]: a for a in arenas}


def location_names(arena: dict) -> list[str]:
    return [loc["name"] for loc in arena["locations"]]


def home_of(arena: dict, obj: str) -> str:
    """The default location of an object or a category (singular)."""
    for category in arena["categories"]:
        if obj in category["objects"] or obj == category["singular"]:
            return category["default_location"]
    raise KeyError(obj)
