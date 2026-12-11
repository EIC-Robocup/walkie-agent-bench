"""Where the language model runs: on your own GPU, or behind an API.

Both backends do the same thing, so the rest of the pipeline does not care which one is used:

    backend = make_backend("gpu")                                  # Hugging Face model on this machine
    backend = make_backend("openrouter")                           # OpenRouter, needs OPENROUTER_API_KEY
    backend = make_backend("api", model="qwen3:4b",                # Ollama, vLLM, llama.cpp, ...
                           base_url="http://localhost:11434/v1")
    answers = backend.generate(list_of_chat_messages)              # one text per chat, None if it failed

Only the GPU backend needs torch and transformers.
"""

from __future__ import annotations

import hashlib
import json
import os
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

DEFAULT_MODELS = {"gpu": "Qwen/Qwen3-4B", "openrouter": "google/gemma-4-31b-it:free"}
OPENROUTER_URL = "https://openrouter.ai/api/v1"


def make_backend(kind: str, model: str | None = None, **options):
    model = model or DEFAULT_MODELS.get(kind)
    if not model:
        raise ValueError(f"backend {kind!r} needs a model name")
    if kind == "gpu":
        return LocalModel(model, **options)
    if kind == "openrouter":
        key = get_secret("OPENROUTER_API_KEY")
        if not key:
            raise RuntimeError(
                "No OPENROUTER_API_KEY. On Kaggle: Add-ons > Secrets. Elsewhere: set the environment "
                "variable. Never write the key in a notebook."
            )
        # Planning here is short and direct, so hidden reasoning only adds time and cost.
        options.setdefault("extra", {"reasoning": {"enabled": False}})
        if model.endswith(":free"):
            options.setdefault("per_minute", 18)  # OpenRouter allows 20 for free models
        return ChatAPI(model, OPENROUTER_URL, api_key=key, **options)
    if kind == "api":
        return ChatAPI(model, options.pop("base_url"), api_key=get_secret("OPENAI_API_KEY"), **options)
    raise ValueError(f"unknown backend {kind!r}: use gpu, openrouter or api")


def get_secret(name: str) -> str | None:
    """Read a key from the environment, or from Kaggle Secrets."""
    if os.getenv(name):
        return os.environ[name]
    try:
        from kaggle_secrets import UserSecretsClient

        return UserSecretsClient().get_secret(name)
    except Exception:  # not on Kaggle, or the secret is not attached to this notebook
        return None


class LocalModel:
    """A Hugging Face chat model on this machine. `model` may also be an already loaded model."""

    def __init__(self, model="Qwen/Qwen3-4B", tokenizer=None, batch_size: int = 8, max_new_tokens: int = 1200):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.batch_size, self.max_new_tokens = int(batch_size), int(max_new_tokens)
        if isinstance(model, str):
            device = "cuda" if torch.cuda.is_available() else "cpu"
            if device == "cpu":
                print("No GPU found: running on CPU, which is very slow.")
            tokenizer = AutoTokenizer.from_pretrained(model)
            dtype = torch.float16 if device == "cuda" else torch.float32
            model = AutoModelForCausalLM.from_pretrained(model, torch_dtype=dtype).to(device)
        self.model, self.tokenizer = model.eval(), tokenizer
        self.tokenizer.padding_side = "left"

    def generate(self, chats: list[list[dict]]) -> list[str]:
        import torch

        prompts = [
            self.tokenizer.apply_chat_template(c, tokenize=False, add_generation_prompt=True, enable_thinking=False)
            for c in chats
        ]
        answers = [""] * len(prompts)
        # Similar lengths share a batch, so little time is lost on padding.
        order = sorted(range(len(prompts)), key=lambda i: len(prompts[i]))
        for start in range(0, len(order), self.batch_size):
            ids = order[start : start + self.batch_size]
            batch = self.tokenizer([prompts[i] for i in ids], return_tensors="pt", padding=True,
                                   add_special_tokens=False).to(self.model.device)
            with torch.inference_mode():
                out = self.model.generate(**batch, max_new_tokens=self.max_new_tokens, do_sample=False,
                                          temperature=None, top_p=None, top_k=None)
            texts = self.tokenizer.batch_decode(out[:, batch["input_ids"].shape[1] :], skip_special_tokens=True)
            for i, text in zip(ids, texts):
                answers[i] = text
            print(f"  {start + len(ids)}/{len(order)}", end="\r")
        print()
        return answers


class ChatAPI:
    """Any OpenAI-compatible chat endpoint.

    Every answer is saved to `cache` at once. If the run stops (daily quota, closed
    notebook), run it again: finished requests are read from the file and cost nothing.
    """

    def __init__(self, model: str, base_url: str, api_key: str | None = None, cache: str = "llm_cache.jsonl",
                 workers: int = 8, per_minute: int | None = None, max_tokens: int = 1500,
                 retries: int = 5, timeout: float = 180, extra: dict | None = None):
        self.model, self.url, self.api_key = model, base_url.rstrip("/") + "/chat/completions", api_key
        self.workers, self.max_tokens = int(workers), int(max_tokens)
        self.retries, self.timeout, self.extra = int(retries), float(timeout), extra or {}
        self.gap = 60 / float(per_minute) if per_minute else 0.0
        self.next_slot, self.lock = 0.0, threading.Lock()
        self.stop_reason: str | None = None
        self.usage = {"requests": 0, "prompt_tokens": 0, "completion_tokens": 0, "cost_usd": 0.0}
        self.cache_path, self.cache = Path(cache), {}
        if self.cache_path.exists():
            for line in self.cache_path.read_text(encoding="utf-8").splitlines():
                row = json.loads(line)
                self.cache[row["key"]] = row["answer"]

    def generate(self, chats: list[list[dict]]) -> list[str | None]:
        self.stop_reason, done = None, 0
        bodies = [{"model": self.model, "messages": c, "temperature": 0, "max_tokens": self.max_tokens, **self.extra}
                  for c in chats]
        answers = []
        with ThreadPoolExecutor(self.workers) as pool:
            for answer in pool.map(self._ask, bodies):
                answers.append(answer)
                done += answer is not None
                print(f"  {done}/{len(chats)}", end="\r")
        print()
        empty = sum(a == "" for a in answers)
        if empty:
            print(f"Warning: {empty} empty answers. The model may be spending max_tokens on hidden reasoning: "
                  "raise max_tokens or choose another model.")
        if self.stop_reason:
            print(f"Stopped early: {self.stop_reason}\n{done}/{len(chats)} answers are saved in {self.cache_path}. "
                  "Run again later to continue from there.")
        return answers

    def _ask(self, body: dict) -> str | None:
        key = hashlib.sha256(json.dumps([self.url, body], sort_keys=True).encode()).hexdigest()
        if key in self.cache:
            return self.cache[key]
        for attempt in range(self.retries):
            if self.stop_reason:
                return None
            self._wait_for_slot()
            try:
                reply = self._post(body)
                choice = reply["choices"][0]
                answer = choice["message"]["content"] or ""
            except urllib.error.HTTPError as error:
                message = error.read().decode(errors="replace")[:300]
                if error.code in (400, 401, 402, 403, 404):  # asking again will not help
                    self.stop_reason = f"HTTP {error.code}: {message}"
                    return None
                if error.code == 429 and "per-day" in message:
                    self.stop_reason = f"daily quota used up: {message}"
                    return None
                wait = error.headers.get("Retry-After", "")
                time.sleep(min(float(wait) if wait.isdigit() else 2.0**attempt, 60))
                continue
            except (OSError, ValueError, KeyError, IndexError, TypeError):  # network trouble or an odd reply
                time.sleep(2.0**attempt)
                continue
            self._save(key, answer, reply.get("usage") or {})  # an empty answer is counted but not kept
            return answer
        return None

    def _post(self, body: dict) -> dict:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        request = urllib.request.Request(self.url, json.dumps(body).encode(), headers)
        with urllib.request.urlopen(request, timeout=self.timeout) as reply:
            return json.load(reply)

    def _wait_for_slot(self) -> None:
        with self.lock:
            now = time.monotonic()
            slot = max(now, self.next_slot)
            self.next_slot = slot + self.gap
        time.sleep(slot - now)

    def _save(self, key: str, answer: str, usage: dict) -> None:
        with self.lock:
            self.usage["requests"] += 1
            self.usage["prompt_tokens"] += usage.get("prompt_tokens") or 0
            self.usage["completion_tokens"] += usage.get("completion_tokens") or 0
            self.usage["cost_usd"] += usage.get("cost") or 0.0
            if not answer:
                return
            self.cache[key] = answer
            with self.cache_path.open("a", encoding="utf-8") as file:
                file.write(json.dumps({"key": key, "answer": answer}, ensure_ascii=False) + "\n")
