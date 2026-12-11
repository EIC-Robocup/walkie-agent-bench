# Using a language model

With a large language model (LLM) you do not have to write a rule for every phrasing, so it should cope better with new wording.
This chapter uses a ready-made model with no extra training. Follow along in notebook 02.

## What goes into the prompt

The model knows nothing about our tools or arenas, so we have to tell it everything it needs. `build_messages()` in `walkie_prompting.py`
puts together five parts, about 2,900 tokens per row (median) and 3,524 at most.

![Length of each part of the prompt, median over all 600 test rows. The question itself is tiny compared with the information around it](fig/ch5_prompt_parts.svg)

> **Term** A **token** is a piece of text the model reads as one unit. A short English word is often one token.
> Speed and price depend on the number of tokens.

**Few-shot prompting** means putting examples with answers into the prompt. Our guess is that examples similar to the question help more than
random ones, so `pick_examples()` takes the 4 train rows that share the most words with it.

A model may add other text to its answer. `extract_plan()` takes out only the JSON list, and returns `[]` if there is none.

## Open-weight models only

This competition allows only models whose **weights can be downloaded publicly**, for example from Hugging Face. A robot has to work even when
the network at the venue fails, so the model you choose must be able to move onto the team's own computer.

- You may call an open-weight model through an API such as OpenRouter. You do not need a powerful computer
- Fine-tuned versions of open-weight models are allowed
- Models that exist only behind an API are **not allowed**: GPT (except gpt-oss), Claude, Gemini, and the Plus or Max versions of Qwen whose weights are not released

> **Watch out** One family can contain both kinds. Check that the model has a Hugging Face page where the weight files really download,
> and note that page's name for the judges.

## Choosing where the model runs

In notebook 02 one variable decides where the model runs. The rest of the code stays the same.

```python
BACKEND = "gpu"          # "gpu" | "openrouter" | "api"
```

![The same prompt can go three ways and comes back in the same form. Start with gpu unless you have a reason not to](fig/ch5_backends.svg)

| | `"gpu"` | `"openrouter"` |
| --- | --- | --- |
| You need | GPU T4 x2 and Internet on | an API key and Internet on |
| Default model | `Qwen/Qwen3-4B` | `google/gemma-4-31b-it:free` |
| All 600 test rows | yes | free: 50 or 1,000 rows a day, by account |
| Cost | free, within the weekly GPU quota | free with limits, or paid per token |
| Good for | your main runs | trying larger models, or when the GPU is full |

`"api"` is for a server of your own, such as Ollama or vLLM. Set `BASE_URL` to its address.

### Using Kaggle's GPU

1. In the notebook's right-hand panel, set **Accelerator** to GPU T4 x2
2. Turn on **Internet** so the model can be downloaded
3. Press Run All and read the score on 80 dev rows before letting it run on test

If you see `CUDA out of memory`, lower `BATCH` from 8 to 4 or switch to `Qwen/Qwen3-1.7B`, then restart the session.

> **Note** When this guide was written, the code of notebook 02 had been run from start to end on a CPU with the small model `Qwen/Qwen3-0.6B`.
> It had not been timed or scored on a T4 GPU, so there are no figures to quote. Time it on dev and multiply.

## Using OpenRouter

[OpenRouter](https://openrouter.ai) gives access to models from many providers through one API.

### Keep your API key safe

1. Create a key at openrouter.ai/keys and **set a spending limit** on it
2. In the notebook, go to Add-ons → Secrets, add the name `OPENROUTER_API_KEY` and paste the key
3. Switch the secret on for this notebook

> **Watch out** Never type the key into a cell. Anyone who sees the notebook could use it. If you have published one by mistake, delete the key
> at OpenRouter at once. Removing the text from the notebook is not enough, because old versions remain.

### Quota

| Account | Per minute | Per day |
| --- | --- | --- |
| `:free` models, less than \$10 of credit ever bought | 20 requests | 50 requests |
| `:free` models, \$10 or more ever bought | 20 requests | 1,000 requests |

> **Source** openrouter.ai/docs/api/reference/limits, checked on 11 December 2026. The limits may change.

One row takes one request, so an account that has bought no credit needs $600 / 50 = 12$ days for the whole test set.
That is plenty for 30 dev rows, but not for a real submission.

### If you use a paid model

Take `qwen/qwen4-35b-a3b`, which on 11 December 2026 cost \$0.024 per million input tokens and \$0.144 per million output tokens.

1. Input: all test prompts together are 1.64 million tokens, so $1.64 \times 0.024 \approx 0.039$ dollars
2. Output: answers average 168 tokens, times 600 rows is 0.101 million, so $0.101 \times 0.144 \approx 0.015$ dollars
3. Together about \$0.05 for one pass over the test set

This is an estimate made with the Qwen3 tokenizer, and other models count a little differently. After the dev run the notebook makes a new estimate
from the cost OpenRouter reports. If it shows 0 for a paid model, check the real amount on OpenRouter's Activity page.

### If a run stops halfway

Every answer is saved to `llm_cache.jsonl` straight away. If the quota runs out, the program stops and says why. Run it again and finished rows are not sent twice.
On Kaggle, use Save Version to keep this file, attach it again as Input, and copy it to `/kaggle/working` before you continue.

### The baselines to beat

The organisers ran the prompt of notebook 02 (4 examples, nothing tuned) through OpenRouter. The three columns on the right are test scores by task.

| Baseline | dev | test | gpsr | finals | multi |
| --- | --- | --- | --- | --- | --- |
| rules, no model | 0.558 | 0.239 | 0.212 | 0.643 | 0.123 |
| `Qwen/Qwen3.5-9B` | 0.882 | 0.694 | 0.921 | 0.730 | 0.530 |
| `Qwen/Qwen4-35B-A3B` | 0.943 | 0.878 | 0.963 | 0.906 | 0.811 |

gpsr is almost solved. The room to compete is in **multi**, half of the test set: Qwen4 gets 68% of those plans completely right, Qwen3.5-9B 25%.

Each model was run once, so your scores may differ slightly.

> **Summary** Start on the GPU, compare larger models through OpenRouter, and always pick an open-weight model.
