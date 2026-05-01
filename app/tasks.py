"""Celery app + async quality-verification task.

In dev/test `celery_always_eager=True` runs tasks inline (no broker/worker). In
production set CELERY_BROKER_URL to Redis and run a worker:
    celery -A app.tasks.celery_app worker --loglevel=info
"""
from __future__ import annotations

from celery import Celery

from .config import get_settings
from .db import RoutingMiss, get_sessionmaker
from .llm import call_model
from .registry import STRONGEST

_s = get_settings()
celery_app = Celery("spend_control", broker=_s.celery_broker_url,
                    backend="cache+memory://")
celery_app.conf.task_always_eager = _s.celery_always_eager
celery_app.conf.task_eager_propagates = True


def _quality_proxy(text: str) -> float:
    """Cheap deterministic quality proxy (stand-in for an LLM judge)."""
    if not text or text.strip().endswith(("...", ":")):
        return 0.3
    return min(1.0, 0.5 + len(text.strip()) / 400)


@celery_app.task(name="verify_routing")
def verify_routing(prompt: str, feature: str, chosen_model: str,
                   cheap_text: str) -> dict:
    """Compare a cheap-model output against the strongest model; log misses."""
    cheap_q = _quality_proxy(cheap_text)
    strong = call_model(STRONGEST, prompt)
    strong_q = _quality_proxy(strong.text)
    miss = cheap_q < get_settings().quality_floor and strong_q > cheap_q
    if miss:
        with get_sessionmaker()() as s:
            s.add(RoutingMiss(feature=feature, chosen_model=chosen_model,
                              better_model=STRONGEST, quality=round(cheap_q, 3),
                              prompt_preview=prompt[:200]))
            s.commit()
    return {"miss": miss, "cheap_quality": round(cheap_q, 3),
            "strong_quality": round(strong_q, 3)}
