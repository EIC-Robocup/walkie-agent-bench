"""The robot's tools: the only functions a plan may call.

Names follow the GPSR primitives of walkie-agent-v2 (navigate, find_object, pick, ...),
so the team's real planner can be scored here with a thin adapter. `count` is split in
two, and the tools after `greet` were added for the trash command and the Finals.
"""

from __future__ import annotations

TOPICS = {
    "about_yourself": "something about the robot itself",
    "time": "the current time",
    "today": "what day is today",
    "tomorrow": "what day is tomorrow",
    "team_name": "the name of the robot's team",
    "team_country": "the country of the robot's team",
    "team_affiliation": "the affiliation of the robot's team",
    "day_of_week": "the day of the week",
    "day_of_month": "the day of the month",
    "result": "the answer just found by count_*, get_person_info or get_object_property",
}
PERSON_INFO = ["name", "pose", "gesture"]
OBJECT_PROPERTIES = ["biggest", "smallest", "heaviest", "lightest", "thinnest"]
PROBLEMS = ["trash", "misplaced_object", "person_request", "laundry_basket", "open_dishwasher"]
PERSON_STATES = [
    "waving", "raising_left_arm", "raising_right_arm", "pointing_left", "pointing_right",
    "sitting", "standing", "lying_down",
]

_PERSON = (
    "Who: a name ('Charlie'), a gesture or pose (" + ", ".join(PERSON_STATES) + "), "
    "clothing as color + singular garment ('blue t shirt'), or 'anyone' if not described."
)
_OBJECT = "An object ('coke') or a singular category ('drink')."


def _tool(name: str, description: str, required: dict | None = None, optional: dict | None = None) -> dict:
    def prop(spec):
        if isinstance(spec, str):
            return {"type": "string", "description": spec}
        text, enum = spec
        return {"type": "string", "description": text, "enum": list(enum)}

    required, optional = required or {}, optional or {}
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": {k: prop(v) for k, v in {**required, **optional}.items()},
                "required": list(required),
                "additionalProperties": False,
            },
        },
    }


TOOLS = [
    _tool("navigate", "Drive to a room, a location, or the 'instruction point' (where the GPSR operator waits).",
          {"location": "Room, location, or 'instruction point'."}),
    _tool("find_object", "Search for an object at the current place.", {"object": _OBJECT}),
    _tool("find_person", "Search for a person at the current place.", {"person": _PERSON}),
    _tool("pick", "Pick up an object at the current place.", {"object": _OBJECT}),
    _tool("place", "Put the held object down on a location. Navigate there first.",
          {"object": _OBJECT, "location": "The location to put it on."}),
    _tool("deliver", "Hand the held object to a person standing in front of the robot.",
          {"object": _OBJECT, "recipient": "'me' for whoever gave the command, otherwise the same value as find_person."}),
    _tool("follow", "Follow a person, optionally until a destination is reached.",
          {"person": _PERSON}, {"to_location": "Destination, only if the command names one."}),
    _tool("guide", "Lead a person to a destination.",
          {"person": _PERSON, "to_location": "Destination room or location."}),
    _tool("count_objects", "Count the objects of a category at the current place.",
          {"category": "Singular category ('drink')."}),
    _tool("count_people", "Count the people matching a description at the current place.", {"person": _PERSON}),
    _tool("get_person_info", "Find out something about the person just found.",
          {"info": ("What to find out.", PERSON_INFO)}),
    _tool("get_object_property", "Find the object that is the biggest, heaviest, ... at the current place.",
          {"property": ("Property to compare. 'largest' is 'biggest'.", OBJECT_PROPERTIES),
           "category": "Singular category to compare within, or 'object' for all objects."}),
    _tool("say", "Say something to the person in front of the robot.",
          {"topic": ("What to say. " + "; ".join(f"{k}: {v}" for k, v in TOPICS.items()), TOPICS)}),
    _tool("greet", "Greet a person that was just found (or 'guest' at the exit door).", {"person": _PERSON}),
    _tool("throw_in_trash", "Throw the held object into a trash bin. Drives to the nearest bin by itself.",
          {"object": _OBJECT}),
    _tool("report_problem", "Finals: state out loud the household problem the robot is looking at.",
          {"problem": ("Problem type.", PROBLEMS)},
          {"object": "The object, only for trash and misplaced_object."}),
    _tool("open_door", "Open a door at the current place.", {"door": "The door, e.g. 'exit'."}),
    _tool("close_appliance", "Close the door of an appliance at the current place.",
          {"appliance": "The appliance, e.g. 'dishwasher'."}),
]

TOOLS_BY_NAME = {t["function"]["name"]: t["function"] for t in TOOLS}


def call(name: str, **arguments: str) -> dict:
    """Build one tool call, checked against the schema."""
    item = {"name": name, "arguments": {k: v for k, v in arguments.items() if v is not None}}
    errors = validate_call(item)
    if errors:
        raise ValueError(f"{item}: {'; '.join(errors)}")
    return item


def validate_call(item: dict) -> list[str]:
    """Schema problems of one tool call; an empty list means it is valid."""
    spec = TOOLS_BY_NAME.get(item.get("name"))
    if spec is None:
        return [f"unknown tool {item.get('name')!r}"]
    arguments, params = item.get("arguments") or {}, spec["parameters"]
    errors = [f"missing argument {k!r}" for k in params["required"] if k not in arguments]
    for key, value in arguments.items():
        prop = params["properties"].get(key)
        if prop is None:
            errors.append(f"unknown argument {key!r}")
        elif "enum" in prop and value not in prop["enum"]:
            errors.append(f"{key}={value!r} is not one of {prop['enum']}")
    return errors
