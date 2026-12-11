# Scoring higher

This chapter collects a recommended way of working, ideas worth trying, common problems, and the rules.

## The improvement loop

![The loop to repeat. The step not to skip is the grey box: actually reading the mistakes](fig/ch8_loop.svg)

Change one thing at a time and write the result down. If you change three things and the score goes up, you will not know which one helped.

```python
dev.groupby(["task", "style"]).score.agg(["mean", "size"])     # which style fails
dev.groupby("kind").score.mean().sort_values().head(5)         # which kind of command fails
dev[dev.score.between(0.3, 0.6)]                               # the almost-right rows
```

### Ideas, from easy to hard

1. **Repair names.** If a place in the plan is not in the arena, use the closest name that is, with `difflib.get_close_matches`
2. **Check the plan.** `check_plan` in `walkie_checks.py` finds impossible plans, such as placing an object that was never picked up. Ask the model again
3. **Improve the prompt.** Add a rule for a frequent mistake, or change the number of examples
4. **Split the task.** For finals, solve one problem at a time with `split_finals`. For multi, let the model first write down what to do and in which order, then plan
5. **Invent arenas.** Swap people, objects and places in train, in both `input` and `plan`, so the model cannot memorise names
6. **Combine models.** Choose the plan most of them agree on

We tried idea 4 on finals (`split_finals`) and it hardly mattered: Qwen4 went from 0.961 to 0.972 on dev, but from 0.906 to 0.888 on test.
The other ideas have not been measured, so try them on dev. Qwen4 also gives an empty plan `[]` for about 1% of rows; asking again just for those is worth a try.

## Common problems

| What you see | Cause and fix |
| --- | --- |
| `StopIteration` when looking for the data folder | the competition data has not been added as Input |
| the model does not download | Internet is off, or your phone is not verified |
| `No GPU found: running on CPU` | no Accelerator has been set |
| `CUDA out of memory` | lower the batch size and restart the session before running again |
| `No OPENROUTER_API_KEY` | the secret is missing, or not switched on for this notebook |
| `Stopped early: daily quota used up` | continue the next day; finished answers are kept |

| What you see | Cause and fix |
| --- | --- |
| Kaggle says rows are missing | submit all 600 rows, with `[]` for empty ones |
| everything scores 0 | `plan` is not JSON, for example `str(plan)` instead of `json.dumps(plan)` |
| high dev score, low leaderboard score | expected: test has new arenas and wording. Hold out an arena as in chapter 6 |
| many rows stuck around 0.4 | probably one repeated mistake. Check where "me" is, and that categories are singular |

## Rules and fair play

- **Use open-weight models only**, run by yourself or through an API, and name the Hugging Face page of the model (chapter 5)
- You may build your own tools, but they must not contain the answer to any particular row
- External data and data you generate yourself are allowed
- **Do not write test answers by hand.** Every plan must come from a pipeline that can be run again
- Do not share code outside your team during the competition, unless you share it with everyone in Discussion or Code
- Do not put API keys in a notebook

For the team size and the number of submissions per day, see the Rules tab of the competition.

### Before every submission

1. `len(submission) == 600`, with no repeated `id`
2. Every plan can be read with `json.loads`
3. Look at a few plans in `incheon2026` and `bangkok_home`: do they use names from that arena?
4. The dev score is better than last time, and you have written down what changed

> **Summary** Read the mistakes, change one thing, measure on dev, then submit. Have fun teaching the robot!
