"""Cheap checks on a plan before it is trusted: no model, no answer key.

`check_plan` returns the problems it finds. An empty list means the plan makes sense, not
that it does what the command asked."""

from __future__ import annotations

EXTRA_PLACES = {"exit", "washing machine", "dishwasher"}  # named by the rules, not by every arena


def check_plan(plan, arena: dict, tools: list[dict]) -> list[str]:
    if not isinstance(plan, list) or not plan:
        return ["no plan"]
    schemas = {t["function"]["name"]: t["function"]["parameters"] for t in tools}
    places = {p["name"] for p in arena["locations"]} | set(arena["rooms"]) | EXTRA_PLACES | {arena["instruction_point"]}
    objects = {o for c in arena["categories"] for o in [*c["objects"], c["singular"]]} | {"laundry basket"}
    problems, holding = [], None
    for number, call in enumerate(plan, 1):
        name, arguments = (call.get("name"), call.get("arguments") or {}) if isinstance(call, dict) else (None, {})
        if name not in schemas:
            problems.append(f"step {number}: unknown tool {name!r}")
            continue
        where, schema = f"step {number} {name}", schemas[name]
        if not isinstance(arguments, dict):
            problems.append(f"{where}: arguments are not an object")
            continue
        missing = [k for k in schema["required"] if not arguments.get(k)]
        if missing:
            problems.append(f"{where}: missing {', '.join(missing)}")
        for key, value in arguments.items():
            spec = schema["properties"].get(key)
            if spec is None:
                problems.append(f"{where}: unknown argument {key!r}")
            elif "enum" in spec and value not in spec["enum"]:
                problems.append(f"{where}: {key} cannot be {value!r}")
            elif key in ("location", "to_location") and value not in places:
                problems.append(f"{where}: {value!r} is not a place in this arena")
            elif key == "object" and value not in objects:
                problems.append(f"{where}: {value!r} is not an object in this arena")
        if name == "pick":
            holding = arguments.get("object")
        elif name in ("place", "deliver", "throw_in_trash"):
            if holding != arguments.get("object"):
                problems.append(f"{where}: the robot is not holding {arguments.get('object')!r}")
            holding = None
    first = plan[0].get("name") if isinstance(plan[0], dict) else None
    if first != "navigate":
        problems.append("step 1: navigate first")
    return problems
