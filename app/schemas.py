"""API request/response schemas."""
from __future__ import annotations

from pydantic import BaseModel


class ChatRequest(BaseModel):
    prompt: str
    team: str = "support"
    feature: str = "general"
    risk: str = "low"                 # low | high
    model_pref: str | None = None     # caller override (still budget-checked)


class ChatResponse(BaseModel):
    text: str
    model: str
    tier: int
    cost_usd: float
    latency_ms: float
    status: str                        # ok | budget_warning | blocked
    routed_savings_usd: float          # vs sending to the strongest model
