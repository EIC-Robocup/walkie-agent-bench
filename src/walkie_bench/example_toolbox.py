"""Two example shortcuts, to try the idea: `-o toolbox=walkie_bench.example_toolbox:box`.

They are a starting point: on dev they lower the score by about 0.02 (docs/PIPELINES.md),
because a model also uses them where they do not fit."""

from .toolbox import Toolbox, step
from .tools import TOOLS

box = Toolbox(TOOLS)


@box.tool("Go and get an object, then bring it to the person who gave the command.",
          object="what to fetch", source="the room or location where it is now")
def bring_to_me(ctx, object, source):
    return [step("navigate", location=source), step("find_object", object=object), step("pick", object=object),
            step("navigate", location=ctx.me), step("deliver", object=object, recipient="me")]


@box.tool("Finals: an object is in the wrong place. Report it and put it where the arena keeps it.",
          object="the misplaced object", found_at="where it is now")
def tidy_up(ctx, object, found_at):
    home = ctx.default_location(object)
    return [step("navigate", location=found_at), step("report_problem", problem="misplaced_object", object=object),
            step("pick", object=object), step("navigate", location=home), step("place", object=object, location=home)]
