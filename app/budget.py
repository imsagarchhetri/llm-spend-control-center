"""Redis-backed budget enforcement.

Durable limits live in Postgres (BudgetPolicy); fast real-time spend counters
live in Redis. The key insight: budgets are enforced BEFORE the provider call
using an estimate, but final cost is only known AFTER — so we reconcile.
"""
from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache

from .config import get_settings
from .db import BudgetPolicy, get_sessionmaker


@lru_cache
def get_redis():
    s = get_settings()
    if s.redis_url.startswith("memory://"):
        import fakeredis
        return fakeredis.FakeStrictRedis(decode_responses=True)
    import redis
    return redis.Redis.from_url(s.redis_url, decode_responses=True)


def _daily_key(team: str) -> str:
    return f"spend:{team}:{date.today().isoformat()}"


def daily_spend(team: str) -> float:
    val = get_redis().get(_daily_key(team))
    return float(val) if val else 0.0


def get_limit(team: str) -> float | None:
    with get_sessionmaker()() as s:
        b = s.get(BudgetPolicy, team)
        return b.daily_limit if b else None


class BudgetDecision:
    OK = "ok"
    WARNING = "budget_warning"
    BLOCKED = "blocked"


def check_pre_call(team: str, est_cost: float, *, high_priority: bool) -> str:
    """Enforce budget BEFORE the call using an estimate."""
    limit = get_limit(team)
    if limit is None:
        return BudgetDecision.OK
    spent = daily_spend(team)
    if spent >= limit:
        return BudgetDecision.OK if high_priority else BudgetDecision.BLOCKED
    if spent + est_cost >= get_settings().warn_ratio * limit:
        return BudgetDecision.WARNING
    return BudgetDecision.OK


def reconcile_post_call(team: str, actual_cost: float) -> None:
    """Record actual spend AFTER the call (atomic increment + daily TTL)."""
    r = get_redis()
    key = _daily_key(team)
    r.incrbyfloat(key, actual_cost)
    r.expire(key, int(timedelta(days=2).total_seconds()))
