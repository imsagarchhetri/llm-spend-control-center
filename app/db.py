"""SQLAlchemy engine/session + ORM models.

Same models run on SQLite (dev/test) and PostgreSQL (prod) — only DATABASE_URL
changes. Durable records: usage audit trail, budget policies, routing misses.
"""
from __future__ import annotations

from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

from sqlalchemy import (Boolean, DateTime, Float, Integer, String,
                        create_engine)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from .config import get_settings


class Base(DeclarativeBase):
    pass


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class UsageRecord(Base):
    __tablename__ = "usage"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ts: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, index=True)
    team: Mapped[str] = mapped_column(String(64), index=True)
    feature: Mapped[str] = mapped_column(String(64), index=True)
    model: Mapped[str] = mapped_column(String(64))
    tier: Mapped[int] = mapped_column(Integer)
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    latency_ms: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String(32), default="ok")


class BudgetPolicy(Base):
    __tablename__ = "budgets"
    team: Mapped[str] = mapped_column(String(64), primary_key=True)
    daily_limit: Mapped[float] = mapped_column(Float)
    monthly_limit: Mapped[float] = mapped_column(Float)


class RoutingMiss(Base):
    __tablename__ = "routing_misses"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ts: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)
    feature: Mapped[str] = mapped_column(String(64))
    chosen_model: Mapped[str] = mapped_column(String(64))
    better_model: Mapped[str] = mapped_column(String(64))
    quality: Mapped[float] = mapped_column(Float)
    prompt_preview: Mapped[str] = mapped_column(String(200))


@lru_cache
def get_engine():
    s = get_settings()
    if s.database_url.startswith("sqlite"):
        Path("./data").mkdir(exist_ok=True)
        return create_engine(s.database_url, connect_args={"check_same_thread": False})
    return create_engine(s.database_url, pool_pre_ping=True)


@lru_cache
def get_sessionmaker():
    return sessionmaker(bind=get_engine(), expire_on_commit=False)


def init_db(seed_budgets: dict | None = None):
    Base.metadata.create_all(get_engine())
    if seed_budgets:
        with get_sessionmaker()() as s:
            for team, (daily, monthly) in seed_budgets.items():
                if s.get(BudgetPolicy, team) is None:
                    s.add(BudgetPolicy(team=team, daily_limit=daily, monthly_limit=monthly))
            s.commit()
