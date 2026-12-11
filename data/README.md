# Data v1

| File | Columns |
|---|---|
| `train.csv` | `id, task, arena, input, plan, kind, style` |
| `test.csv` | `id, task, arena, input` |
| `sample_submission.csv` | `id, plan` |
| `arenas.json` | per arena: rooms, locations (`placement` = things can be put there), person names, object categories and where each is kept |
| `tools.json` | the 18 tools, in the OpenAI function-calling format |

- `task`: `gpsr` = one command, `finals` = 1–3 problems around the house, some of them a request from a person, `multi` = three commands in one message
- `plan`: a JSON list of `{"name": ..., "arguments": {...}}`
- `kind`: the generator's template (GPSR), the types of problem (Finals) or the twists used (Multi), joined by `+`
- `style`: how the text reads
  - `official`: the generator's sentence as it is. In Finals this applies only to the person's request
  - `reworded`: different wording, same meaning
  - `transcript`: like the output of speech-to-text: no punctuation, filler words, misheard words

## How it is built

1. **GPSR** calls the official `CommandGenerator` and records which word each slot drew (`generation/recorder.py`).
   A test confirms that the same seed gives the same sentence as the official generator.
2. **Finals** uses the problem templates of `EgpsrCommandGenerator` and adds the laundry basket, the dishwasher door and the guest at the door,
   following the [Finals rules](https://github.com/RoboCupAtHome/RuleBook/blob/master/tasks/Finals.tex).
3. **Multi** draws three GPSR commands with different templates, joins them into one message, then adds 1–3 twists (`TWISTS` in `generation/build.py`).
   A value that is corrected or referred to is said exactly once in the message, so there is one answer. This task was added because models solved the first two almost completely.
4. **Answers** are converted from the recorded values with the rules in [docs/PLAN_RULES.md](../docs/PLAN_RULES.md) (in Thai).
5. **Rewording** comes from phrase banks (`phrases/`), not from an LLM as the referees use on competition day.
   The upside is that the answers stay right. The downside is less variety than the real thing. Test uses a different bank from train.

## How it differs from the real competition

- The official generator produces commands that start with "go to" very often. We cap every template so that the rare ones are measured too.
- Commands that guide a person to where they already are, and objects that are already in the right place, are left out.
- In Multi each command is finished before the next one starts. In the real competition the robot may interleave them to save time, and scores more for it.
- In Finals the problems are given as text. A real robot has to find them itself.
- Odd grammar such as "a peanuts" comes from the official generator.
