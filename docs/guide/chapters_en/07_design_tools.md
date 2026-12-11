# Designing your own tools

The 18 tools are small pieces. A simple command such as "bring me a coke" already takes five calls. In this chapter you build a bigger tool
that bundles those steps. Follow along in notebook 04; the first part needs only a CPU.

## How a bigger tool works

![The model calls your tool once and code expands it into basic steps, so the plan you submit looks the same as before](fig/ch7_expand.svg)

The model fills in just two values. The order of the steps and the way back to the speaker are handled by code, which never forgets them.

**The answers and the scoring do not change.** The plan you submit must still use the same 18 tools.

### Your first tool

A tool is a function that returns a list of basic steps.

```python
from walkie_toolbox import Toolbox, step
box = Toolbox(tools)

@box.tool("Go and get an object, then bring it to the person who gave the command.",
          object="what to fetch", source="the room or location where it is now")
def bring_to_me(ctx, object, source):
    return [step("navigate", location=source),
            step("find_object", object=object),
            step("pick", object=object),
            step("navigate", location=ctx.me),
            step("deliver", object=object, recipient="me")]
```

The text inside `@box.tool(...)` is what **the model reads**, so it matters as much as the code. `ctx` is passed in for you, and the model never sees it.

| In `ctx` | What it is |
| --- | --- |
| `ctx.me` | where the speaker is waiting |
| `ctx.default_location(object)` | where this arena keeps that object |
| `ctx.here`, `ctx.arena`, `ctx.task` | where the robot is, the arena data, and the kind of task |

Before you submit, turn the calls into basic steps with `box.expand(calls, task, arena)`.

> **Watch out** If you forget to expand, the name of your tool matches nothing in the answer and that step scores 0.

## Measure whether it pays off

There are two levels, and the first needs no model.

1. **Could it be used often?** `box.report(rows, arenas)` rewrites the train answers with your tools, then says how many rows could use them
   and how many calls that saves. Drop a tool that is hardly ever used
2. **Does the model call it correctly?** Part 4 of notebook 04 compares the same model on the same dev rows, with and without your tools

### What we have tried

Scores on the 640 dev rows, with the same prompt and only the set of tools changed.

| Set of tools | Qwen3.5-9B | Qwen4-35B-A3B |
| --- | --- | --- |
| the 18 basic tools | 0.882 | 0.943 |
| plus the 2 examples in notebook 04 | 0.858 | 0.921 |
| plus 9 tools that cover whole jobs | 0.868 | 0.924 |
| plus 3 small helpers, such as going back with the answer | 0.886 | 0.923 |

Bigger tools **do not raise the score by themselves**. The two examples in the notebook lower it: they cover only some cases, so the model
also used `tidy_up` for trash on the floor. A better design helped the small model (0.858 to 0.886), but it is still not clearly ahead of using no extra
tools. There is room for you to do better.

### Design advice

- **Let code do what code knows**, such as where an object is kept or where the speaker is waiting
- **Ask for few values.** Fewer blanks leave the model fewer chances to slip
- **Do not let tools overlap.** If two of them fit, the model has to guess
- **Never write a place name into a tool**, because test has new arenas

> **Try it** Build a tool for the trash problem in finals. How far does `calls_after` drop?

> **Summary** A bigger tool moves work from the model to code, but only a measurement tells you if it helps. There is a separate prize for tool design; see the Overview tab.
