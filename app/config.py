"""Typed settings.

Defaults are dev/test friendly (SQLite, in-process fake Redis, eager Celery) so
everything runs with no external services. Point DATABASE_URL at Postgres and
REDIS_URL at a Redis server for production.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="", extra="ignore")

    # --- storage ---
    database_url: str = "sqlite:///./data/spend.db"
    redis_url: str = "memory://"           # memory:// => fakeredis (dev/test)

    # --- celery (async verification) ---
    celery_broker_url: str = "memory://"   # memory:// => eager, no broker needed
    celery_always_eager: bool = True       # run tasks inline in dev/test

    # --- llm ---
    llm_provider: Literal["openai", "anthropic", "ollama", "test"] = "test"
    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
    ollama_host: str = "http://localhost:11434"

    # --- routing / quality ---
    verify_sample_rate: float = 0.15       # fraction of cheap-model calls verified
    quality_floor: float = 0.6             # below this, a cheap routing is a "miss"

    # --- budgets (defaults seeded into DB on init) ---
    warn_ratio: float = 0.8                # warn at 80% of daily budget


@lru_cache
def get_settings() -> Settings:
    return Settings()
