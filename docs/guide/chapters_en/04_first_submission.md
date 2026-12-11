# Your first submission

The goal of this chapter is to get your name on the leaderboard, without a GPU and without a language model.

## The steps on Kaggle

![From joining to seeing your score. The grey box is where to stop and read the result before submitting](fig/ch4_workflow.svg)

1. Open the competition page, go to the **Code** tab and open notebook 01
2. Press **Copy & Edit** to get your own copy
3. Check that the competition data is listed under Input on the right. If not, press **Add Input** and search for the competition
4. Press **Run All**. This notebook needs only a CPU
5. Read the dev score in the output, then look at some of the mistakes
6. Press **Save Version** and wait for it to finish. `submission.csv` appears under Output
7. Press **Submit** next to that file, then look for your score on the Leaderboard tab

### What the submitted file looks like

Two columns, `id` and `plan`, for all 600 rows. Kaggle reports an error if a row is missing.

```text
id,plan
test_00000,"[{""name"": ""navigate"", ""arguments"": {""location"": ""kitchen""}}]"
test_00001,[]
```

The doubled quotation marks are normal for CSV. Let pandas write them, never type them yourself.

```python
test["plan"] = [json.dumps(plan) for plan in my_plans]
test[["id", "plan"]].to_csv("submission.csv", index=False)
```

For a row you cannot solve yet, put `[]`. Only that row scores 0.

## Always measure before you submit

The number of submissions per day is limited, so you need your own way to measure. We set aside every fifth row of train as **dev**.

```python
is_dev = train.index % 5 == 0
dev, fit = train[is_dev], train[~is_dev]      # dev has 640 rows, fit has 2,560
```

> **Term** A **dev set** is data with answers that you deliberately keep away from your pipeline, to estimate your score before submitting.

> **Watch out** Never use dev rows as prompt examples or training data. The score would be too high to base any decision on.

## How far do rules get?

`walkie_rules.py` finds verbs with regular expressions and names from the arena lists.

![Mean score of the rule baseline on dev. Rules drop when the wording changes](fig/ch4_rules_by_style.svg)

| Measured on | Score |
| --- | --- |
| dev, 640 rows | 0.558 |
| test, 600 rows (Public and Private together) | 0.239 |

The test score is less than half the dev score. The rules were written for the wording of the generator and of train, while test uses new wording.
Half of test is also multi, and these rules do not understand reordering, cancelling or corrections.
The leaderboard during the competition uses only the Public 40% of test, so it will not show exactly 0.239.

> **Term** The **Public leaderboard** uses part of the test set and is visible during the competition.
> The **Private leaderboard** uses the rest, is revealed at the end and decides the ranking.

> **Try it** Find rows below 0.3 in notebook 01 and add one rule. How does the dev score change?

> **Summary** Submit once, then measure every change on dev. Next: language models.
