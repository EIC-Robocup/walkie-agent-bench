"""Prompt building and answer parsing, shared by the model pipelines and notebooks."""

from __future__ import annotations

import json
import re

RULES = """\
- Perception tools work only at the current place, so navigate first. Never navigate to the place you are already at.
- "meet X" means find_person. "greet X" means find_person, then greet.
- GPSR: use find_object before pick. Use find_person before greet, follow, guide, say or deliver to a person.
- "me" is whoever gave the command. In GPSR they wait at the 'instruction point'. In Finals they wait where you met them.
- To answer a question ("tell me how many ..."), get the answer, navigate back to "me", then say(topic="result").
- To tell a fact to a person you found, use say with that topic.
- throw_in_trash needs no navigate. place needs a navigate to the location first.
- Finals: solve the problems in the listed order. At each one: navigate, report_problem, then solve it (no find_object).
  trash: pick, throw_in_trash. Misplaced object: pick, navigate to its default location, place.
  Open dishwasher: close_appliance. Laundry basket: pick, navigate to the washing machine, place.
  Guest: navigate to the exit, open_door, greet 'guest' (no report_problem), then do the request.
- Copy names of people, places and objects exactly as they are in the arena lists, even if the input misspells them."""


def describe_tools(tools: list[dict]) -> str:
    lines = []
    for tool in tools:
        f = tool["function"]
        params, required = f["parameters"]["properties"], f["parameters"]["required"]
        signature = ", ".join(k if k in required else f"{k}?" for k in params)
        lines.append(f"- {f['name']}({signature}): {f['description']}")
        for key, spec in params.items():
            lines.append(f"    {key}: {spec['description']}" + (f" One of: {', '.join(spec['enum'])}." if "enum" in spec else ""))
    return "\n".join(lines)


def describe_arena(arena: dict) -> str:
    lines = [f"Rooms: {', '.join(arena['rooms'])}",
             "Locations: " + ", ".join(loc["name"] for loc in arena["locations"]),
             f"People: {', '.join(arena['names'])}",
             "Objects by category (singular / plural -> default location):"]
    lines += [f"- {c['singular']} / {c['plural']} -> {c['default_location']}: {', '.join(c['objects'])}"
              for c in arena["categories"]]
    return "\n".join(lines)


def build_messages(task: str, text: str, arena: dict, tools: list[dict], examples: list[dict] = ()) -> list[dict]:
    """Chat messages for one sample. `examples` are rows with `input` and `plan`."""
    system = (
        "You plan for a home service robot in RoboCup@Home. Turn the input into the ordered tool calls that carry it out.\n"
        'Answer with only a JSON list: [{"name": "<tool>", "arguments": {...}}, ...]\n\n'
        f"# Tools\n{describe_tools(tools)}\n\n# Rules\n{RULES}\n\n# Arena\n{describe_arena(arena)}"
    )
    messages = [{"role": "system", "content": system}]
    for example in examples:
        messages += [{"role": "user", "content": f"[{example['task']}] {example['input']}"},
                     {"role": "assistant", "content": example["plan"]}]
    return messages + [{"role": "user", "content": f"[{task}] {text}"}]


def pick_examples(train: list[dict], task: str, text: str, k: int = 4) -> list[dict]:
    """The k training rows of the same task that share the most words with the input."""
    words = set(re.findall(r"\w+", text.lower()))

    def similarity(row):
        other = set(re.findall(r"\w+", row["input"].lower()))
        return len(words & other) / len(words | other)

    rows = sorted((r for r in train if r["task"] == task), key=similarity, reverse=True)
    return rows[:k][::-1]  # the closest example last, next to the question


def extract_plan(answer: str) -> str:
    """Pull the JSON list out of a model's answer. '[]' if there is none."""
    answer = re.sub(r"<think>.*?</think>", "", answer, flags=re.S)
    decoder = json.JSONDecoder()
    for match in re.finditer(r"\[", answer):
        try:
            plan, _ = decoder.raw_decode(answer[match.start():])
        except ValueError:
            continue
        if isinstance(plan, list) and all(isinstance(s, dict) for s in plan):
            return json.dumps(plan, ensure_ascii=False)
    return "[]"
