"""Baseline without a model: keyword rules plus the arena's word lists.

It handles the official wording of the simple commands and little else. It shows what a
pipeline looks like and sets the score that a language model has to beat.
"""

from __future__ import annotations

import re

VERBS = [  # the first match wins
    ("count", r"\bhow many\b|\bcount\b"),
    ("trash", r"\b(throw|toss|trash)\b"),
    ("greet", r"\b(greet|salute|say h(ello|i) to|introduce yourself to)\b"),
    ("follow", r"\bfollow\b"),
    ("guide", r"\b(guide|escort|lead)\b"),
    ("say", r"\b(tell|say) (them )?(something about yourself|the time|what day|your team|the day)"),
    ("place", r"\b(put|place) it\b"),
    ("deliver", r"\b(bring|give|deliver) (it|me)\b"),
    ("take", r"\b(take|get|grasp|fetch|pick)\b"),
    ("find", r"\b(find|locate|look for|meet)\b"),
    ("go", r"\b(go|navigate)\b"),
]
PEOPLE = {
    "waving": r"waving", "raising_left_arm": r"raising their left", "raising_right_arm": r"raising their right",
    "pointing_left": r"pointing to the left", "pointing_right": r"pointing to the right",
    "sitting": r"sitting", "standing": r"standing", "lying_down": r"lying",
}
TOPICS = {
    "about_yourself": "yourself", "time": "the time", "today": "today", "tomorrow": "tomorrow",
    "team_name": "name", "team_country": "country", "team_affiliation": "affiliation",
    "day_of_week": "day of the week", "day_of_month": "day of the month",
}


def step(name: str, **arguments: str) -> dict:
    return {"name": name, "arguments": arguments}


def mentioned(text: str, words: list[str]) -> list[str]:
    """Known words found in the text, in order, longest match first."""
    pattern = "|".join(re.escape(w) for w in sorted(words, key=len, reverse=True))
    lookup = {w.lower(): w for w in words}
    return [lookup[m.lower()] for m in re.findall(rf"\b(?:{pattern})\b", text, flags=re.I)]


class Pipeline:
    name = "rule-based"

    def predict(self, sample) -> list[dict]:
        arena = sample.arena
        self.places = arena["rooms"] + [loc["name"] for loc in arena["locations"]]
        self.objects = [o for c in arena["categories"] for o in c["objects"]]
        self.homes = {o: c["default_location"] for c in arena["categories"] for o in c["objects"]}
        self.plurals = {c["plural"]: c["singular"] for c in arena["categories"]}
        self.names = arena["names"]
        if sample.task == "gpsr":
            return self.command(sample.input, arena["instruction_point"])
        if sample.task == "multi":  # ignores corrections, cancelled tasks and changes of order
            return [s for text in re.split(r"(?<=[.?])\s+", sample.input)
                    for s in self.command(text, arena["instruction_point"])]
        return [s for line in sample.input.splitlines() for s in self.problem(line)]

    def person(self, text: str) -> str | None:
        names = mentioned(text, self.names)
        if names:
            return names[0]
        clothes = re.search(r"wearing (?:an? )?(\w+ (?:t shirt|\w+?))s?\b(?= |$|\.)", text)
        if clothes:
            return clothes[1]
        return next((p for p, pattern in PEOPLE.items() if re.search(pattern, text)), None)

    def command(self, text: str, requester_at: str) -> list[dict]:
        plan, person, obj = [], None, None
        for clause in re.split(r"\b(?:and|then)\b|,", text.strip(" .?")):
            verb = next((v for v, pattern in VERBS if re.search(pattern, clause, re.I)), None)
            if verb is None:
                continue
            places = mentioned(clause, self.places)
            person = self.person(clause) or person
            obj = next(iter(mentioned(clause, self.objects + list(self.plurals.values()))), obj)
            to = places[-1] if places else None
            if places and verb not in ("follow", "guide") or len(places) == 2:
                plan.append(step("navigate", location=places[0]))
            if verb == "count":
                category = next(iter(mentioned(clause, list(self.plurals))), None)
                plan.append(step("count_objects", category=self.plurals[category]) if category
                            else step("count_people", person=person or "anyone"))
                plan += [step("navigate", location=requester_at), step("say", topic="result")]
            elif verb == "trash":
                plan.append(step("throw_in_trash", object=obj or ""))
            elif verb == "greet":
                plan += [step("find_person", person=person or "anyone"), step("greet", person=person or "anyone")]
            elif verb in ("follow", "guide"):
                if len(places) == 2:
                    plan.append(step("find_person", person=person or "anyone"))
                plan.append(step(verb, person=person or "anyone", **({"to_location": to} if to else {})))
            elif verb == "say":
                if places:
                    plan.append(step("find_person", person=person or "anyone"))
                plan.append(step("say", topic=next((t for t, w in TOPICS.items() if w in clause), "time")))
            elif verb == "place":
                plan.append(step("place", object=obj or "", location=to or ""))
            elif verb == "deliver":
                if re.search(r"\bme\b", clause):
                    if places:  # "bring me a coke from the cabinet"
                        plan += [step("find_object", object=obj or ""), step("pick", object=obj or "")]
                    plan += [step("navigate", location=requester_at), step("deliver", object=obj or "", recipient="me")]
                else:
                    plan += [step("find_person", person=person or "anyone"),
                             step("deliver", object=obj or "", recipient=person or "anyone")]
            elif verb == "take":
                if places:
                    plan.append(step("find_object", object=obj or ""))
                plan.append(step("pick", object=obj or ""))
            elif verb == "find":
                has_object = mentioned(clause, self.objects + list(self.plurals.values()))
                plan.append(step("find_object", object=obj) if has_object and not self.person(clause)
                            else step("find_person", person=person or "anyone"))
        return plan

    def problem(self, line: str) -> list[dict]:
        request = re.search(r'"(.+)"', line)
        seen = line[: request.start()] if request else line
        place = next(iter(mentioned(seen, self.places)), "")
        obj = next(iter(mentioned(seen, self.objects)), "")
        if "laundry basket" in seen:
            basket = "laundry basket"
            return [step("navigate", location=place), step("report_problem", problem="laundry_basket"),
                    step("pick", object=basket), step("navigate", location="washing machine"),
                    step("place", object=basket, location="washing machine")]
        if request and "exit" in seen:
            return [step("navigate", location="exit"), step("open_door", door="exit"),
                    step("greet", person="guest"), *self.command(request[1], "exit")]
        if request:
            return [step("navigate", location=place), step("report_problem", problem="person_request"),
                    *self.command(request[1], place)]
        if not obj:
            return [step("navigate", location="dishwasher"), step("report_problem", problem="open_dishwasher"),
                    step("close_appliance", appliance="dishwasher")]
        if re.search(r"floor|ground", seen):
            return [step("navigate", location=place), step("report_problem", problem="trash", object=obj),
                    step("pick", object=obj), step("throw_in_trash", object=obj)]
        return [step("navigate", location=place), step("report_problem", problem="misplaced_object", object=obj),
                step("pick", object=obj), step("navigate", location=self.homes[obj]),
                step("place", object=obj, location=self.homes[obj])]
