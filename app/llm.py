"""Provider adapters returning normalized output + token counts.

The `test` provider is deterministic and keyless; token counts come from text
length so cost accounting is realistic in dev/CI.
"""
from __future__ import annotations

import time
from dataclasses import dataclass

from .config import get_settings
from .registry import REGISTRY


@dataclass
class Completion:
    text: str
    input_tokens: int
    output_tokens: int
    latency_ms: float


def call_model(model: str, prompt: str, *, max_tokens: int = 256) -> Completion:
    s = get_settings()
    start = time.perf_counter()
    provider = REGISTRY[model].provider if model in REGISTRY else "test"
    if s.llm_provider == "openai":
        text, it, ot = _openai(model, prompt, max_tokens)
    elif s.llm_provider == "anthropic":
        text, it, ot = _anthropic(model, prompt, max_tokens)
    elif s.llm_provider == "ollama":
        text, it, ot = _ollama(model, prompt, max_tokens)
    else:
        text = f"[{model}] response to: {prompt[:60]}"
        it, ot = max(1, len(prompt) // 4), max(1, len(text) // 4)
    return Completion(text, it, ot, (time.perf_counter() - start) * 1000)


def _openai(model, prompt, max_tokens):
    from openai import OpenAI
    r = OpenAI().chat.completions.create(
        model=model, messages=[{"role": "user", "content": prompt}],
        max_tokens=max_tokens)
    u = r.usage
    return r.choices[0].message.content, u.prompt_tokens, u.completion_tokens


def _anthropic(model, prompt, max_tokens):
    import anthropic
    r = anthropic.Anthropic().messages.create(
        model=model, max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}])
    return r.content[0].text, r.usage.input_tokens, r.usage.output_tokens


def _ollama(model, prompt, max_tokens):
    import requests
    s = get_settings()
    r = requests.post(f"{s.ollama_host}/api/chat", timeout=120, json={
        "model": model, "stream": False,
        "messages": [{"role": "user", "content": prompt}]})
    txt = r.json()["message"]["content"]
    return txt, len(prompt) // 4, len(txt) // 4
