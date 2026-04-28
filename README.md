# LLM Spend Control Center

A lightweight, robust routing and budgeting gateway for LLM applications. 

## Overview
This service sits in front of LLM calls to classify request complexity, route simple tasks to cheaper models, and enforce per-team budgets using Redis counters and Postgres policies. It also logs every call for auditing and runs async quality verification of cheap-model outputs via Celery.

## Architecture
- **API Gateway**: FastAPI
- **Storage**: PostgreSQL (Prod) / SQLite (Dev)
- **Budget Counters**: Redis
- **Async Workers**: Celery
- **Dashboard**: Streamlit

## Quickstart

```bash
python -m venv .venv 
source .venv/bin/activate
pip install -r requirements.txt
```

### Running Locally (Development)
You can run the API locally using SQLite and in-memory Redis:
```bash
uvicorn app.api:app --reload 
```
You can also simulate a workload to test the routing and budget logic:
```bash
python -m app.simulate
```

### Running with Docker Compose (Full Stack)
If you want to run the full production-like stack with Postgres, a real Redis broker, the API, the Streamlit dashboard, and the Celery worker:
```bash
docker compose up --build
```

## Key Features
- **Dynamic Routing**: Cuts costs by intelligently routing low-complexity queries to smaller, cheaper models without sacrificing quality.
- **Budget Enforcement**: Prevents silent overspending by enforcing limits before the API call is made using fast Redis counters, and reconciling exact token costs asynchronously in Postgres.
- **Async Verification**: Periodically samples outputs from cheaper models and compares them against the strongest model via Celery to ensure routing isn't hurting quality.
