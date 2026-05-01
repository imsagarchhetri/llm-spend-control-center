"""Send a mixed workload through the gateway and print a savings report.

    python -m app.simulate [N]
"""
from __future__ import annotations

import random
import sys

from .db import init_db
from .analytics import savings_report
from .budget import daily_spend, get_limit, get_redis
from .router import BudgetExceeded, handle
from .schemas import ChatRequest

SIMPLE = ["Extract the email from: {x}", "Format this list as JSON: {x}",
          "Translate to French: {x}", "Tag the sentiment of: {x}"]
MID = ["Summarize this support thread: {x}", "Write a polite reply to: {x}"]
HARD = ["Analyze the root cause and compare three fixes for: {x}",
        "Diagnose this incident and plan a mitigation: {x}"]
FILLERS = ["the checkout flow", "a billing dispute", "an API timeout",
           "user onboarding", "a data export bug"]
TEAMS = ["growth", "support", "research"]
FEATURES = ["reply_draft", "ticket_summary", "legal_review", "incident_summary"]


def run(n: int = 1000):
    random.seed(7)
    init_db(seed_budgets={"growth": (0.04, 1.0), "support": (2.0, 40.0),
                          "research": (5.0, 100.0)})
    # reset redis counters so reruns are comparable
    r = get_redis()
    for t in TEAMS:
        r.delete(f"spend:{t}:" + __import__("datetime").date.today().isoformat())

    blocked = 0
    for _ in range(n):
        bucket = random.choices([SIMPLE, MID, HARD], weights=[5, 3, 2])[0]
        prompt = random.choice(bucket).format(x=random.choice(FILLERS))
        if bucket is HARD:
            prompt *= 3
        feature = random.choices(FEATURES, weights=[45, 45, 5, 5])[0]
        req = ChatRequest(prompt=prompt, team=random.choice(TEAMS), feature=feature,
                          risk="high" if random.random() < 0.05 else "low")
        try:
            handle(req)
        except BudgetExceeded:
            blocked += 1

    rep = savings_report()
    print("=== LLM Spend Control Center — Simulation ===")
    print(f"requests: {rep['requests']}   blocked: {rep['blocked']}")
    print(f"tier mix: {rep['tier_mix']}   routing misses: {rep['routing_misses']}")
    print(f"actual spend:        ${rep['actual_spend']:.4f}")
    print(f"all-strongest spend: ${rep['all_strongest_spend']:.4f}")
    print(f"saved by routing:    ${rep['saved_usd']:.4f}  ({rep['saved_pct']}%)")
    print("\nper-team spend today (Redis counters):")
    for t in TEAMS:
        print(f"  {t:9} ${daily_spend(t):.4f} / ${get_limit(t):.2f} daily")


if __name__ == "__main__":
    run(int(sys.argv[1]) if len(sys.argv) > 1 else 1000)
