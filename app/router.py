"""The gateway core: classify -> budget check -> call -> log -> async verify."""
from __future__ import annotations

import random

from .budget import BudgetDecision, check_pre_call, reconcile_post_call
from .classifier import classify_tier
from .config import get_settings
from .db import UsageRecord, get_sessionmaker
from .llm import call_model
from .registry import TIER_MODELS, cost_of, strongest_cost
from .schemas import ChatRequest, ChatResponse
from .tasks import verify_routing


class BudgetExceeded(Exception):
    def __init__(self, team: str):
        super().__init__(f"daily budget exceeded for team '{team}'")
        self.team = team


def handle(req: ChatRequest) -> ChatResponse:
    s = get_settings()
    tier = classify_tier(req.prompt, req.feature, req.risk)
    model = req.model_pref or TIER_MODELS[tier]
    high_priority = req.risk == "high"

    # pre-call budget check on an estimate (~256 output tokens, conservative)
    est = strongest_cost(len(req.prompt) // 4, 256) * 0.3
    decision = check_pre_call(req.team, est, high_priority=high_priority)
    if decision == BudgetDecision.BLOCKED:
        _log(req, model, tier, 0, 0, 0.0, 0.0, "blocked")
        raise BudgetExceeded(req.team)

    comp = call_model(model, req.prompt)
    cost = cost_of(model, comp.input_tokens, comp.output_tokens)
    reconcile_post_call(req.team, cost)
    _log(req, model, tier, comp.input_tokens, comp.output_tokens, cost,
         comp.latency_ms, decision)

    # async quality verification for a sample of cheap-model calls
    if tier == 1 and random.random() < s.verify_sample_rate:
        verify_routing.delay(req.prompt, req.feature, model, comp.text)

    savings = strongest_cost(comp.input_tokens, comp.output_tokens) - cost
    return ChatResponse(text=comp.text, model=model, tier=tier,
                        cost_usd=round(cost, 6), latency_ms=round(comp.latency_ms, 2),
                        status=decision, routed_savings_usd=round(savings, 6))


def _log(req, model, tier, it, ot, cost, latency, status):
    with get_sessionmaker()() as s:
        s.add(UsageRecord(team=req.team, feature=req.feature, model=model, tier=tier,
                          input_tokens=it, output_tokens=ot, cost_usd=cost,
                          latency_ms=latency, status=status))
        s.commit()
