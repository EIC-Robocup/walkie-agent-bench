# Before you start

This guide takes you through the Walkie Planner Challenge on Kaggle, from never having submitted anything
to using a language model and designing your own tools. You need basic Python and a little experience reading tables with
pandas. Nothing has to be installed on your computer.

## The whole competition on one page

In RoboCup@Home, a service robot hears a command in English and carries it out on its own. Before it can move,
it has to turn that sentence into a sequence of tools to call. That step is the whole of this competition.

![Your work is the middle box: take a command and the arena data, answer with a plan. The plan is compared with the correct one and scored](fig/ch0_overview.svg)

For example, the command *"bring me a coke from the cabinet"* must be answered with

```json
[{"name": "navigate",    "arguments": {"location": "cabinet"}},
 {"name": "find_object", "arguments": {"object": "coke"}},
 {"name": "pick",        "arguments": {"object": "coke"}},
 {"name": "navigate",    "arguments": {"location": "instruction point"}},
 {"name": "deliver",     "arguments": {"object": "coke", "recipient": "me"}}]
```

> **Term** A **tool call** is one use of one tool. It has a name (`name`) and the values passed to it (`arguments`).
> A **plan** is a list of tool calls in the order the robot will do them.

### Which chapter to read when

| Chapter | Answers the question | Use it with |
| --- | --- | --- |
| 1 | What do the task and the data look like? | before writing code |
| 2 | How must a correct plan be written? | open all the time |
| 3 | How is the score computed? | before submitting |
| 4 | How do I make a first submission? | notebook 01 |
| 5 | How do I use a language model, on a GPU or OpenRouter? | notebook 02 |
| 6 | How do I train my own model? (optional) | notebook 03, if you have time left |
| 7 | How do I design my own tools? | notebook 04 |
| 8 | How do I score higher and fix common problems? | when you get stuck |

Short on time? Chapters 1, 2 and 4 are enough to submit. Chapter 6 is an extra that you may skip.

## Get ready before the event

1. Create an account at kaggle.com
2. **Verify your phone number** in your account Settings. Without it you cannot turn on the GPU or Internet in a notebook
3. Open the invitation link from the organisers, press Join and accept the rules
4. Open the Data tab and check that you can see `train.csv` and `test.csv`
5. Optional: create an account at openrouter.ai if you want to call models through an API (chapter 5)

> **Watch out** Do not leave phone verification for the day itself. Do it at least a day ahead, in case the SMS
> does not arrive or the number is not accepted.

> **Note** Button names on Kaggle may differ slightly from this guide. If you cannot find one, look for the closest meaning.
> The text inside the four notebooks is in Thai, but the code, the variable names and the steps are the ones described here.
