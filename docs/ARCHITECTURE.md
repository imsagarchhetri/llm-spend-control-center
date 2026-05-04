# Architecture

```
 POST /v1/chat {prompt, team, feature, risk}
        │
   classify_tier ─► 1 cheap (gpt-4o-mini) | 2 mid (claude-sonnet) | 3 strong (gpt-4o)
        │           feature OVERRIDES force tier 3
   budget.check_pre_call(team, estimate)         ◄── Redis counter + Postgres limit
        │   BLOCKED (low-priority over budget) ─► 429
   llm.call_model(model, prompt)  ─► text + token counts
        │
   cost = registry.cost_of(model, tokens)
   budget.reconcile_post_call(team, cost)        ─► Redis INCRBYFLOAT (daily TTL)
   db: insert UsageRecord                         ─► Postgres audit trail
        │
   tier==1 & sampled? ─► Celery verify_routing.delay(...)  ──► compare vs strongest
        │                                                      log RoutingMiss if worse
   ChatResponse {text, model, tier, cost, status, routed_savings}

 analytics: savings_report / spend_by_team / spend_by_model  ◄── Streamlit dashboard
```

## Key decisions

### Pre-call enforcement, post-call reconciliation
You must decide whether to allow a request *before* calling the provider, but the
true cost is only known *after*. So we check a conservative estimate against the
Redis counter first, then increment the counter with the actual cost. Limits are
durable (Postgres); counters are fast and ephemeral with a daily TTL (Redis).

### Two stores, two jobs
- **Postgres** (SQLAlchemy): durable budget policies, full usage audit trail,
  routing misses. Same ORM runs on SQLite for dev/CI.
- **Redis**: hot path budget counters and (in prod) the Celery broker.

### Cost is computed from a price table
`registry.cost_of` makes accounting provider-independent and exact, so the savings
number (vs the all-strongest baseline) is trustworthy even in keyless `test` mode.

### Async verification keeps the user path fast
Quality checks of cheap-model outputs run in a Celery task, never blocking the
response. Eager mode makes this testable inline; a real worker scales it in prod.

### Routing is pluggable
`classify_tier` is a heuristic today; swap a trained scikit-learn classifier
behind the same signature without touching the gateway.

## Scaling notes
- Add rate limiting via Redis token buckets per team/key.
- Partition the `usage` table by month; add indexes on (team, ts).
- Add an auto-escalation path: rerun high-risk / low-confidence requests on a
  stronger model before returning.
- Export metrics to Prometheus/Grafana for ops dashboards.
```
