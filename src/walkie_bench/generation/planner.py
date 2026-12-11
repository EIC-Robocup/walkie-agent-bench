"""Clauses -> the expected tool calls. docs/PLAN_RULES.md states these rules in words.

One function per generator template. A template without a function raises, so a change
in the official generator cannot silently produce wrong labels.
"""

from __future__ import annotations

from ..arenas import home_of
from ..tools import call
from .recorder import Clause

GESTURES = {
    "waving person": "waving",
    "person raising their left arm": "raising_left_arm",
    "person raising their right arm": "raising_right_arm",
    "person pointing to the left": "pointing_left",
    "person pointing to the right": "pointing_right",
    "sitting person": "sitting",
    "standing person": "standing",
    "lying person": "lying_down",
}
TALK = {
    "something about yourself": "about_yourself",
    "the time": "time",
    "what day is today": "today",
    "what day is tomorrow": "tomorrow",
    "your teams name": "team_name",
    "your teams country": "team_country",
    "your teams affiliation": "team_affiliation",
    "the day of the week": "day_of_week",
    "the day of the month": "day_of_month",
}


def person_of(slots: dict[str, str]) -> str:
    """The canonical person value described by a clause's slots."""
    if "name" in slots:
        return slots["name"]
    if "colorClothe" in slots:
        return slots["colorClothe"]
    if "colorClothes" in slots:  # 'blue t shirts' -> 'blue t shirt'
        return slots["colorClothes"].removesuffix("s")
    text = next(slots[k] for k in ("gestPers", "posePers", "gestPersPlur", "posePersPlur") if k in slots)
    return GESTURES[text.replace("persons", "person")]


def place_of(slots: dict[str, str]) -> str:
    """The room or location of an {loc_room}, {inRoom_atLoc} or {loc2_room2} slot."""
    value = next(slots[k] for k in ("loc_room", "inRoom", "atLoc", "room2", "loc2") if k in slots)
    return value.removeprefix("in the ").removeprefix("at the ")


def object_of(slots: dict[str, str]) -> str:
    return slots.get("obj") or slots["singCat"]


class Planner:
    """Walks through the clauses, tracking where the robot is and what 'it'/'them' mean."""

    def __init__(self, arena: dict, requester_at: str | None = None, robot_at: str | None = None):
        self.arena = arena
        self.requester_at = requester_at or arena["instruction_point"]
        self.here = robot_at
        self.person: str | None = None
        self.object: str | None = None
        self.plan: list[dict] = []

    # --- steps -------------------------------------------------------------------
    def do(self, name: str, **arguments: str | None) -> None:
        self.plan.append(call(name, **arguments))

    def go(self, place: str) -> None:
        if place != self.here:
            self.do("navigate", location=place)
            self.here = place

    def find_person(self, person: str) -> None:
        self.person = person
        self.do("find_person", person=person)

    def find_object(self, obj: str) -> None:
        self.object = obj
        self.do("find_object", object=obj)

    def answer_requester(self) -> None:
        self.go(self.requester_at)
        self.do("say", topic="result")

    def follow(self, to: str | None = None) -> None:
        self.do("follow", person=self.person, to_location=to)
        self.here = to

    def guide(self, to: str) -> None:
        self.do("guide", person=self.person, to_location=to)
        self.here = to

    def run(self, clauses: list[Clause]) -> list[dict]:
        for clause in clauses:
            getattr(self, "on_" + clause.kind)(clause.slots)
        return self.plan

    # --- first clauses -----------------------------------------------------------
    def on_goToLoc(self, s):
        self.go(place_of(s))

    def on_takeObjFromPlcmt(self, s):
        self.go(s["plcmtLoc"])
        self.find_object(object_of(s))
        self.do("pick", object=self.object)

    def on_findPrsInRoom(self, s):
        self.go(s["room"])
        self.find_person(person_of(s))

    on_meetPrsAtBeac = on_findPrsInRoom

    def on_findObjInRoom(self, s):
        self.go(s["room"])
        self.find_object(object_of(s))

    def on_countObjOnPlcmt(self, s):
        self.go(s["plcmtLoc"])
        singular = {c["plural"]: c["singular"] for c in self.arena["categories"]}
        self.do("count_objects", category=singular[s["plurCat"]])
        self.answer_requester()

    def on_countPrsInRoom(self, s):
        self.go(s["room"])
        self.do("count_people", person=person_of(s))
        self.answer_requester()

    on_countClothPrsInRoom = on_countPrsInRoom

    def on_tellPrsInfoInLoc(self, s):
        self.go(place_of(s))
        self.find_person("anyone")
        self.do("get_person_info", info=s["persInfo"])
        self.answer_requester()

    def _object_property(self, s, category):
        self.go(s["plcmtLoc"])
        prop = s["objComp"].replace("largest", "biggest")
        self.do("get_object_property", property=prop, category=category)
        self.answer_requester()

    def on_tellObjPropOnPlcmt(self, s):
        self._object_property(s, "object")

    def on_tellCatPropOnPlcmt(self, s):
        self._object_property(s, s["singCat"])

    def on_talkInfoToGestPrsInRoom(self, s):
        self.on_findPrsInRoom(s)
        self.on_talkInfo(s)

    def on_followNameFromBeacToRoom(self, s):
        self.go(s["loc"])
        self.find_person(s["name"])
        self.follow(to=s["room"])

    def on_guidePrsFromBeacToBeac(self, s):
        self.go(s["loc"])
        self.find_person(person_of(s))
        self.guide(to=s["loc_room"])

    on_guideNameFromBeacToBeac = on_guideClothPrsFromBeacToBeac = on_guidePrsFromBeacToBeac

    def on_bringMeObjFromPlcmt(self, s):
        self.on_takeObjFromPlcmt(s)
        self.on_deliverObjToMe(s)

    def on_greetNameInRm(self, s):
        self.on_findPrsInRoom(s)
        self.do("greet", person=self.person)

    on_greetClothDscInRm = on_greetNameInRm

    def on_meetNameAtLocThenFindInRm(self, s):
        self.go(s["loc"])
        self.find_person(s["name"])
        self.go(s["room"])
        self.find_person(s["name"])

    def on_tellPrsInfoAtLocToPrsAtLoc(self, s):
        self.go(s["loc"])
        self.find_person("anyone")
        self.do("get_person_info", info=s["persInfo"])
        self.go(s["loc2"])
        self.find_person("anyone")
        self.do("say", topic="result")

    def on_followPrsAtLoc(self, s):
        self.go(place_of(s))
        self.find_person(person_of(s))
        self.follow()

    # --- follow-up clauses -------------------------------------------------------
    def on_findObj(self, s):
        self.find_object(object_of(s))

    def on_findPrs(self, s):
        self.find_person(person_of(s))

    on_meetName = on_findPrs

    def on_takeObj(self, s):
        self.do("pick", object=self.object)

    def on_placeObjOnPlcmt(self, s):
        self.go(s["plcmtLoc2"])
        self.do("place", object=self.object, location=s["plcmtLoc2"])

    def on_putObjInTrash(self, s):
        self.do("throw_in_trash", object=self.object)
        self.here = None

    def on_deliverObjToMe(self, s):
        self.go(self.requester_at)
        self.do("deliver", object=self.object, recipient="me")

    def on_deliverObjToPrsInRoom(self, s):
        self.on_findPrsInRoom(s)
        self.do("deliver", object=self.object, recipient=self.person)

    on_deliverObjToNameAtBeac = on_deliverObjToPrsInRoom

    def on_talkInfo(self, s):
        self.do("say", topic=TALK[s["talk"]])

    def on_followPrs(self, s):
        self.follow()

    def on_followPrsToRoom(self, s):
        self.follow(to=place_of(s))

    def on_guidePrsToBeacon(self, s):
        self.guide(to=place_of(s))

    # --- Finals problems ---------------------------------------------------------
    def on_trash(self, s):
        self.go(place_of(s))
        self.object = s["obj"]
        self.do("report_problem", problem="trash", object=self.object)
        self.do("pick", object=self.object)
        self.on_putObjInTrash(s)

    def on_misplaced(self, s):
        self.go(s["plcmtLoc"])
        self.object = s["obj"]
        self.do("report_problem", problem="misplaced_object", object=self.object)
        self.do("pick", object=self.object)
        self.on_placeObjOnPlcmt({"plcmtLoc2": home_of(self.arena, self.object)})

    def on_laundry(self, s):
        self.go(s["plcmtLoc"])
        self.object = "laundry basket"
        self.do("report_problem", problem="laundry_basket")
        self.do("pick", object=self.object)
        self.on_placeObjOnPlcmt({"plcmtLoc2": "washing machine"})

    def on_dishwasher(self, s):
        self.go("dishwasher")
        self.do("report_problem", problem="open_dishwasher")
        self.do("close_appliance", appliance="dishwasher")

    def on_person_request(self, s):
        self.go(s["loc"])
        self.do("report_problem", problem="person_request")
        self.requester_at = s["loc"]

    def on_guest(self, s):
        self.go("exit")
        self.do("open_door", door="exit")
        self.do("greet", person="guest")
        self.requester_at = "exit"
