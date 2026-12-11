# How scoring works

This chapter explains the formula and works one row out by hand, so you can see what each kind of mistake costs.

## The formula

Each row scores from 0 to 1, and the final score is the mean over all rows.

$$
\mathrm{score} = 0.5 \times \mathrm{step\_f1} + 0.5 \times \mathrm{exact} \tag{3.1}
$$

- **exact** is 1 when the whole plan is correct, otherwise 0
- **step_f1** gives partial credit for the steps that are right

There are two parts for a reason. A robot that gets one step wrong often fails the job, so a fully correct plan is rewarded.
But the real competition also gives partial points, so a nearly correct plan does not get zero.

### step_f1 step by step

Steps in your plan are matched with steps in the answer **in order**, choosing the matching that earns the most credit.

- The right tool name earns 0.4
- Correct arguments earn up to 0.6 more, in proportion to how many are right
- `navigate` has weight 0.5, every other tool has weight 1

$$
\mathrm{step\_f1} = \frac{2C}{G + P} \tag{3.2}
$$

Here $C$ is the total credit after weighting, $G$ is the total weight of the answer and $P$ is the total weight of your plan.
An extra step makes $P$ larger and a missing step makes $C$ smaller. Both cost points.

## Worked by hand

Take *"bring me a coke from the cabinet"* and suppose there is one mistake: looking for pepsi instead of coke.

![Your plan matched with the answer, step by step. The bottom row is weight times credit. Orange marks the step with the right tool and the wrong argument](fig/ch3_alignment.svg)

Adding up the bottom row gives $C$. Both plans use the same tools, so their weights are equal.

$$
\begin{aligned}
C &= 0.5 + 0.4 + 1 + 0.5 + 1 = 3.4 \\
G = P &= 0.5 + 1 + 1 + 0.5 + 1 = 4
\end{aligned}
$$

Put these into equation $(3.2)$ and the result into equation $(3.1)$, with $\mathrm{exact} = 0$ because the plan is not fully correct.

$$
\begin{aligned}
\mathrm{step\_f1} &= \frac{2 \times 3.4}{4 + 4} = 0.85 \\[4pt]
\mathrm{score} &= 0.5 \times 0.85 + 0.5 \times 0 = 0.425
\end{aligned}
$$

One mistake leaves less than half the points. Fixing it lifts the row from 0.425 to 1, so "almost right" rows are well worth the effort.

## What each mistake costs

![Scores for one command, from walkie_metric.py. Orange is earned only by a fully correct plan](fig/ch3_mistakes.svg)

### What costs nothing

- Upper or lower case: `Kitchen` and `kitchen`
- `_` or `-` instead of a space: `kitchen_table` and `kitchen table`
- A leading a, an or the: `the kitchen`
- A repeated `navigate` to where the robot already is

### What makes the whole row zero

- Text that is not a JSON list
- A step without a `name`, or with `arguments` that are not an object, such as `"cup"`
- A plan longer than 60 steps (other rows are not affected)

> **Try it** Check a score before submitting: after `from walkie_metric import score_plan`, run
> `score_plan(my_plan_json, train.plan[0])`. You get a dict with `valid`, `step_f1`, `exact` and `score`.

> **Summary** Half the score needs a fully correct plan. Look first at rows around 0.4: one fix can take them to 1.
