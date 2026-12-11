# The task and the data

This chapter covers what is in each file, the three kinds of task, and why the test set is harder than the training set.

## The files

| File | Contents |
| --- | --- |
| `train.csv` | 3,200 rows with answers |
| `test.csv` | 600 rows without answers |
| `sample_submission.csv` | the format of the file you submit |
| `arenas.json` | rooms, locations, people and objects of each arena |
| `tools.json` | the 18 tools you may call |

There are also six Python files, ready to import.

| File | What it is for |
| --- | --- |
| `walkie_metric.py` | the scoring code, the same code Kaggle uses |
| `walkie_rules.py` | the rule-based baseline, no model |
| `walkie_prompting.py` | builds prompts and extracts the plan from an answer |
| `walkie_backends.py` | chooses between a model on the GPU and one behind an API |
| `walkie_toolbox.py` | builds your own tools (chapter 7) |
| `walkie_checks.py` | finds impossible plans |

### Columns

| Column | Meaning | In test |
| --- | --- | --- |
| `id` | row id, such as `test_00000` | yes |
| `task` | `gpsr`, `finals` or `multi` | yes |
| `arena` | arena name, to look up in `arenas.json` | yes |
| `input` | the text you are given | yes |
| `plan` | the answer, as JSON text | no |
| `kind`, `style` | type of command, and style of wording | no |

Use `kind` and `style` to find out where your pipeline fails. They cannot be inputs when predicting, because the test set does not have them.

## Three kinds of task

**gpsr** (General Purpose Service Robot) is a single command from a person who stands waiting. There are 1,700 rows in train.

```text
train_00005   Please bring Charlie a dish from the pantry, they are in the office.
```

**finals** is a list of 1 to 3 problems around the house. Some are requests from a person, which look like gpsr commands.
There are 700 rows in train.

```text
train_00019   1. There is a tangerine on the floor in the office.
              2. There is a mayo on the bedside table, but it does not belong there.
```

**multi** is three commands in one message, and the speaker may change their mind on the way. There are 800 rows in train,
and it makes up **half of test** (300 rows).

```text
train_02968   First, greet Adel in the bedroom and say your teams affiliation. After that,
              tell me what is the heaviest object on the pantry. Actually, do this one first:
              find a red wine in the living room then take it and place it on the storage rack.
              Never mind the task with Adel.
```

The third command has to be done first, and the first one not at all. Chapter 2 lists every twist you may meet.

![Plan length in train. A gpsr plan has 3 to 6 steps; finals and multi plans can reach about 20](fig/ch1_plan_lengths.svg)

A gpsr plan has 4.0 steps on average, a finals plan 9.4 and a multi plan 12.5. The longer the plan, the more chances to get a step wrong.

## The arena is the vocabulary of the row

Each arena has its own rooms, locations, people and objects, all listed in `arenas.json`. Part of `salvador2025`:

```json
{"arena": "salvador2025",
 "instruction_point": "instruction point",
 "rooms": ["bedroom", "kitchen", "office", "living room"],
 "locations": [{"name": "bedside table", "placement": true}, ...],
 "names": ["Maria", "Ana", ...],
 "categories": [..., {"plural": "foods", "singular": "food",
                      "default_location": "cabinet",
                      "objects": ["corn flour", "ketchup", "broth", "oats", "mayo", "tuna"]}, ...]}
```

The most important field is `default_location`, the place where a category is kept. In `train_00019` above, mayo is a food,
so it has to be put away in the `cabinet`. The command never says so. You have to look it up in the arena.

![Rows per arena. The bottom two arenas never appear in train, yet they make up more than half of test](fig/ch1_arenas.svg)

Of the 600 test rows, 320 (53.3%) are in `incheon2026` and `bangkok_home`, for which there are no examples.
It is like the real event, where teams learn the names of objects and places only shortly before they compete.

> **Watch out** A pipeline that memorises names from train will break in a new arena. Always read `arenas.json`
> using the value in the `arena` column.

## Three styles of wording

The same command can come in three forms, marked in the `style` column.

| `style` | What it is like | Real example from train |
| --- | --- | --- |
| `official` | from the generator used at the competition | guide the sitting person from the trashbin to the office |
| `reworded` | different words, same meaning | Please find the person who is pointing right at the desk and guide them to the couch table. |
| `transcript` | like the output of speech recognition | could you go to the trashbin um to meet axle then uh look for them in the bedroom |

A `transcript` row may contain fillers such as uh and um, repeated words and misheard words. In gpsr and multi it has no punctuation at all.
In finals the numbering and quotation marks remain, and only the words inside are distorted. In the example, *axle* is **Axel**,
which you can tell because Axel is on that arena's list of people. The plan must always use the correct name from the arena.

The test set is worded with a different set of phrases from train, so expect a lower score on the leaderboard
than you measure on train (chapter 4 has a real example).

> **Summary** One row is an `input` plus its arena. Test is harder than train in two ways: new arenas and new wording.
> The next chapter explains how a correct plan is written.
