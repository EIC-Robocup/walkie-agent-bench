"""Design your own tools: shortcuts made of the 18 basic tools.

A model that calls one big tool makes fewer decisions than one that spells out five small
steps. The submitted plan must still use the basic tools, so `expand` turns every shortcut
back into its steps. The answers and the scoring stay the same.

    box = Toolbox(tools)                       # tools = the content of tools.json

    @box.tool("Fetch an object and bring it to the person who asked.",
              object="what to fetch", source="where it is now")
    def bring_to_me(ctx, object, source):
        return [step("navigate", location=source), step("find_object", object=object),
                step("pick", object=object), step("navigate", location=ctx.me),
                step("deliver", object=object, recipient="me")]

    box.expand([step("bring_to_me", object="coke", source="cabinet")], "gpsr", arena)

`compress` goes the other way: it rewrites a correct plan with your tools. That gives prompt
examples that show them in use, and tells you how often they apply, without running a model.
"""

from __future__ import annotations

import copy
import inspect
import itertools

MAX_STEPS = 60  # the same limit as the scorer
MAX_DEPTH = 5


class ToolError(ValueError):
    """A call that cannot be expanded: unknown tool, wrong arguments, or endless nesting."""


def step(name: str, /, **arguments: str) -> dict:
    return {"name": name, "arguments": arguments}


class Context:
    """What a tool may use besides its arguments. It never sees the input text."""

    def __init__(self, task: str, arena: dict):
        self.task, self.arena = task, arena
        self.here: str | None = None  # where the robot is now
        # where the person who asked is waiting; in finals, known once the robot has met them
        self.me: str | None = None if task == "finals" else arena["instruction_point"]

    def default_location(self, obj: str) -> str:
        """Where the arena keeps an object (or a category). '' if the arena does not know it."""
        for c in self.arena["categories"]:
            if obj in c["objects"] or obj == c["singular"]:
                return c["default_location"]
        return ""

    def after(self, call: dict) -> None:
        """Update `here` and `me` for one basic step."""
        name, arguments = call["name"], call["arguments"]
        if name == "navigate":
            self.here = arguments.get("location")
        elif name in ("follow", "guide"):
            self.here = arguments.get("to_location")
        elif name == "throw_in_trash":
            self.here = None
        elif self.task == "finals" and (
            name == "open_door" or (name == "report_problem" and arguments.get("problem") == "person_request")
        ):
            self.me = self.here


class Toolbox:
    def __init__(self, basic_tools: list[dict]):
        self.basic = list(basic_tools)
        self.basic_names = {t["function"]["name"] for t in self.basic}
        self.mine: dict = {}  # name -> (function, schema)
        self.skipped: list[str] = []  # why `expand(strict=False)` left calls out

    # ---- defining ----------------------------------------------------------------

    def tool(self, description: str, **arguments: str):
        """Decorator. Describe the tool, then each argument. A default value makes one optional."""

        def add(function):
            name, parameters = function.__name__, list(inspect.signature(function).parameters.values())[1:]
            if name in self.basic_names:
                raise ToolError(f"{name} is already a basic tool: choose another name")
            if {p.name for p in parameters} != set(arguments):
                raise ToolError(f"{name}: describe exactly these arguments: {[p.name for p in parameters]}")
            self.mine[name] = (function, {"type": "function", "function": {
                "name": name, "description": description, "parameters": {
                    "type": "object",
                    "properties": {k: {"type": "string", "description": v} for k, v in arguments.items()},
                    "required": [p.name for p in parameters if p.default is p.empty],
                    "additionalProperties": False}}})
            return function

        return add

    @property
    def tools(self) -> list[dict]:
        """Your tools, then the basic ones, in the format of tools.json."""
        return [schema for _, schema in self.mine.values()] + self.basic

    @property
    def notes(self) -> str:
        """A line for the prompt."""
        if not self.mine:
            return ""
        return (f"- {', '.join(self.mine)}: each of these does several steps in one call, navigation included. "
                "Use one whenever it fits, and do not repeat its steps. Use the other tools for the rest.")

    # ---- shortcuts -> basic steps ---------------------------------------------------

    def expand(self, calls: list[dict], task: str, arena: dict, strict: bool = True) -> list[dict]:
        """Replace your tools by their basic steps. With strict=False (for a model's answer),
        calls that cannot be expanded are left out and explained in `skipped`."""
        ctx, plan, self.skipped = Context(task, arena), [], []
        for call in calls:
            before = copy.copy(ctx)
            try:
                plan += self._steps(call, ctx)
            except ToolError as error:
                if strict:
                    raise
                ctx = before
                self.skipped.append(str(error))
        return plan

    def _steps(self, call: dict, ctx: Context, depth: int = 0) -> list[dict]:
        name = call.get("name") if isinstance(call, dict) else None
        arguments = (call.get("arguments") or {}) if isinstance(call, dict) else None
        if not isinstance(name, str) or not isinstance(arguments, dict):
            raise ToolError(f"not a tool call: {call!r}")
        if name in self.basic_names:
            ctx.after({"name": name, "arguments": arguments})
            return [{"name": name, "arguments": arguments}]
        if name not in self.mine:
            raise ToolError(f"unknown tool: {name}")
        if depth >= MAX_DEPTH:
            raise ToolError(f"{name}: tools nested more than {MAX_DEPTH} deep")
        function = self.mine[name][0]
        try:
            inspect.signature(function).bind(ctx, **arguments)
        except TypeError as error:
            raise ToolError(f"{name}: {error}") from None
        try:
            parts = list(function(copy.copy(ctx), **arguments))
        except Exception as error:  # a bug in the tool, or a value it does not expect
            raise ToolError(f"{name}: {type(error).__name__}: {error}") from error
        out = []
        for part in parts:
            out += self._steps(part, ctx, depth + 1)
            if len(out) > MAX_STEPS:
                raise ToolError(f"{name}: more than {MAX_STEPS} steps")
        return out

    # ---- basic steps -> shortcuts ---------------------------------------------------

    def compress(self, plan: list[dict], task: str, arena: dict) -> list[dict]:
        """The shortest way to write a basic plan with your tools. `expand` gives the plan back."""
        ctx, at = Context(task, arena), []
        for call in plan:
            at.append(copy.copy(ctx))
            ctx.after(call)
        best: list = [None] * len(plan) + [(0, [])]
        for i in range(len(plan) - 1, -1, -1):
            calls, rest = best[i + 1]
            best[i] = (calls + 1, [plan[i], *rest])
            for name in self.mine:
                for call, length in self._matches(name, plan[i:], at[i]):
                    calls, rest = best[i + length]
                    if calls + 1 < best[i][0]:
                        best[i] = (calls + 1, [call, *rest])
        return best[0][1]

    def _matches(self, name: str, plan: list[dict], ctx: Context):
        """Calls of one tool whose steps are exactly the start of `plan`."""
        options = []
        for p in list(inspect.signature(self.mine[name][0]).parameters.values())[1:]:
            mark = f"\0{p.name}"  # stands for a value not known yet
            options.append([(p.name, v) for v in ([mark, "me"] if p.default is p.empty else [None, mark, "me"])])
        for choice in itertools.product(*options):
            arguments = {k: v for k, v in choice if v is not None}
            found = self._fill(name, arguments, plan, ctx)
            if found:
                yield found

    def _fill(self, name, arguments, plan, ctx):
        def run(values):
            try:
                return self._steps(step(name, **values), copy.copy(ctx))
            except ToolError:
                return None

        steps = run(arguments)
        if not steps or len(steps) > len(plan) or [s["name"] for s in steps] != [
            s["name"] for s in plan[: len(steps)]]:
            return None
        values = dict(arguments)
        for mine, gold in zip(steps, plan):
            for key, value in mine["arguments"].items():
                if isinstance(value, str) and value.startswith("\0") and value[1:] in values:
                    values[value[1:]] = gold["arguments"].get(key, value)
        if any(isinstance(v, str) and v.startswith("\0") for v in values.values()):
            return None
        return (step(name, **values), len(steps)) if run(values) == plan[: len(steps)] else None

    # ---- how useful are they? -------------------------------------------------------

    def report(self, rows: list[dict], arenas: dict) -> dict:
        """Rewrite correct plans with your tools and count. `rows` need task, arena and plan (a list).

        This says how often the tools could be used, not how well a model will use them."""
        before = after = helped = 0
        uses = dict.fromkeys(self.mine, 0)
        for row in rows:
            short = self.compress(row["plan"], row["task"], arenas[row["arena"]])
            names = {c["name"] for c in short} & set(self.mine)
            before, after, helped = before + len(row["plan"]), after + len(short), helped + bool(names)
            for name in names:
                uses[name] += 1
        n = max(len(rows), 1)
        return {"rows": len(rows), "rows_helped": round(helped / n, 3),
                "calls_before": round(before / n, 2), "calls_after": round(after / n, 2),
                "calls_saved": round(1 - after / max(before, 1), 3),
                "rows_per_tool": {k: round(v / n, 3) for k, v in uses.items()}}
