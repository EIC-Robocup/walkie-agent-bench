# Fine-tuning your own model (optional)

Few-shot prompting explains the rules again for every row. This chapter teaches them to the model from the training data instead.
Follow along in notebook 03, which needs a GPU.

> **Note** This chapter is an extra, and you can skip to chapter 7. You can take part fully and compete for both prizes without it.
> Read it when you have time and GPU quota left.

## What LoRA is

A model such as `Qwen/Qwen3-1.7B` has about 1.7 billion parameters. Training all of them in 32 bit with Adam takes 16 bytes each
(the weight, its gradient and Adam's two running values), about $1.7 \times 16 \approx 27$ GB, while one T4 has 16 GB.
**LoRA** (low-rank adaptation) freezes the original weights and trains only two small matrices added beside them.

![LoRA in one layer. The grey box is the original weights, which do not change. Blue marks the part that trains. The output is the sum of both paths](fig/ch6_lora.svg)

$$
y = W x + \frac{\alpha}{r}\, B A x \tag{6.1}
$$

$W$ is the original weights, $A$ and $B$ are trained, $r$ is the width of the shortcut and $\alpha$ scales its strength.

**Worked example** If $W$ is $2048 \times 2048$ and $r = 16$, the parameter counts are

$$
\begin{aligned}
W &: \; 2048 \times 2048 = 4{,}194{,}304 \\
A, B &: \; 2 \times 2048 \times 16 = 65{,}536 \approx 1.6\% \text{ of } W
\end{aligned}
$$

## Teach only the answer

One training example is the prompt followed by the correct plan. We want the model to get better at writing plans, not at writing commands,
so the prompt part gets the label $-100$, which PyTorch leaves out of the loss.

![The top row is what the model sees, the bottom row is what the loss uses. Only the boxes outlined in blue affect training](fig/ch6_labels.svg)

### A much shorter prompt

Once the model has learned the rules from data, the tool descriptions, the rules and the examples can go. The longest training example, answer included,
is 788 tokens, against about 2,900 for a few-shot prompt. Training and prediction are both faster.

> **Watch out** The arena's vocabulary must stay in the prompt. Without it the model would memorise names from train and fail in new arenas.

## Running it on Kaggle

1. Set Accelerator to **GPU T4 x2** and turn on Internet
2. Press Run All and watch the `loss`, printed every 10 steps. It should fall quickly at first and then level off
3. Read the dev score before creating a submission

> **In this project** Notebook 03 uses $r = 16$ and $\alpha = 32$, and trains for 2 epochs with learning rate $2 \times 10^{-4}$.

| Problem | What to change |
| --- | --- |
| out of memory while training | `TRAIN_BATCH = 1` |
| out of memory while predicting | a smaller `BATCH` |
| too slow | `Qwen/Qwen3-0.6B` or `EPOCHS = 1` |

> **Note** A full training run on a T4 GPU had not been done when this guide was written, so there are no reference times or scores.

### A more honest measurement

Dev has the same arenas and wording as the training data, so its score is too optimistic. To see how the model copes with a new arena,
hold out one whole arena.

```python
held_out = train.arena == "germanopen2026"
fit, dev = train[~held_out], train[held_out].sample(120, random_state=0)
```

> **Summary** LoRA trains only a small add-on. Teach only the answer, and keep the arena's vocabulary in the prompt.
