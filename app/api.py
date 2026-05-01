"""FastAPI gateway.

    uvicorn app.api:app --reload
"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from . import __version__
from .analytics import savings_report, spend_by_model, spend_by_team
from .budget import daily_spend, get_limit
from .config import get_settings
from .db import init_db
from .router import BudgetExceeded, handle
from .schemas import ChatRequest, ChatResponse

DEFAULT_BUDGETS = {"growth": (0.04, 1.0), "support": (2.0, 40.0),
                   "research": (5.0, 100.0)}


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db(seed_budgets=DEFAULT_BUDGETS)
    yield


app = FastAPI(title="LLM Spend Control Center", version=__version__, lifespan=lifespan)


@app.get("/health")
def health():
    s = get_settings()
    return {"status": "ok", "version": __version__, "llm_provider": s.llm_provider}


@app.post("/v1/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    try:
        return handle(req)
    except BudgetExceeded as e:
        raise HTTPException(429, detail={"error": "budget_exceeded", "team": e.team})


@app.get("/v1/budget/{team}")
def budget(team: str):
    limit = get_limit(team)
    if limit is None:
        raise HTTPException(404, "unknown team")
    spent = daily_spend(team)
    return {"team": team, "spent_today": round(spent, 6), "daily_limit": limit,
            "pct": round(spent / limit, 3) if limit else None}


@app.get("/v1/analytics/savings")
def savings():
    return savings_report()


@app.get("/v1/analytics/spend")
def spend():
    return {"by_team": spend_by_team(), "by_model": spend_by_model()}
