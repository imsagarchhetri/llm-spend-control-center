"""Spend + routing analytics over the usage table."""
from __future__ import annotations

from sqlalchemy import func, select

from .db import UsageRecord, RoutingMiss, get_sessionmaker
from .registry import REGISTRY, strongest_cost


def spend_by_team() -> dict[str, float]:
    with get_sessionmaker()() as s:
        rows = s.execute(select(UsageRecord.team, func.sum(UsageRecord.cost_usd))
                         .group_by(UsageRecord.team)).all()
    return {team: round(total or 0, 6) for team, total in rows}


def spend_by_model() -> dict[str, float]:
    with get_sessionmaker()() as s:
        rows = s.execute(select(UsageRecord.model, func.sum(UsageRecord.cost_usd))
                         .group_by(UsageRecord.model)).all()
    return {m: round(t or 0, 6) for m, t in rows}


def savings_report() -> dict:
    """Actual routed spend vs the 'everything to the strongest model' baseline."""
    with get_sessionmaker()() as s:
        records = s.execute(select(UsageRecord).where(UsageRecord.status != "blocked")).scalars().all()
        blocked = s.execute(select(func.count()).select_from(UsageRecord)
                            .where(UsageRecord.status == "blocked")).scalar()
        misses = s.execute(select(func.count()).select_from(RoutingMiss)).scalar()
    actual = sum(r.cost_usd for r in records)
    strongest = sum(strongest_cost(r.input_tokens, r.output_tokens) for r in records)
    saved = strongest - actual
    tiers = {1: 0, 2: 0, 3: 0}
    for r in records:
        tiers[r.tier] = tiers.get(r.tier, 0) + 1
    return {
        "requests": len(records),
        "blocked": blocked or 0,
        "routing_misses": misses or 0,
        "tier_mix": tiers,
        "actual_spend": round(actual, 6),
        "all_strongest_spend": round(strongest, 6),
        "saved_usd": round(saved, 6),
        "saved_pct": round(saved / strongest * 100, 1) if strongest else 0.0,
    }
