"""Model registry, tier→model routing, per-feature overrides, price table."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Model:
    name: str
    provider: str
    quality_tier: int      # 1=cheap .. 3=strong
    in_cost: float         # USD / 1M input tokens
    out_cost: float        # USD / 1M output tokens
    max_context: int


REGISTRY = {
    "gpt-4o-mini": Model("gpt-4o-mini", "openai", 1, 0.15, 0.60, 128_000),
    "claude-sonnet": Model("claude-sonnet", "anthropic", 2, 3.0, 15.0, 200_000),
    "gpt-4o": Model("gpt-4o", "openai", 3, 2.50, 10.0, 128_000),
}

TIER_MODELS = {1: "gpt-4o-mini", 2: "claude-sonnet", 3: "gpt-4o"}

# Features that must always use a strong model (correctness > cost).
OVERRIDES = {"legal_review": 3, "incident_summary": 3}

STRONGEST = "gpt-4o"


def cost_of(model: str, in_tok: int, out_tok: int) -> float:
    m = REGISTRY[model]
    return in_tok / 1e6 * m.in_cost + out_tok / 1e6 * m.out_cost


def strongest_cost(in_tok: int, out_tok: int) -> float:
    return cost_of(STRONGEST, in_tok, out_tok)
