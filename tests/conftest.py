import os
import tempfile
from pathlib import Path

import pytest

# Force keyless, serviceless config before app modules load.
_tmp = Path(tempfile.mkdtemp())
os.environ.update({
    "llm_provider": "test",
    "database_url": f"sqlite:///{_tmp/'spend.db'}",
    "redis_url": "memory://",
    "celery_broker_url": "memory://",
    "celery_always_eager": "true",
})


@pytest.fixture(autouse=True)
def fresh_db():
    from app.db import init_db, Base, get_engine
    Base.metadata.drop_all(get_engine())
    init_db(seed_budgets={"growth": (0.04, 1.0), "support": (2.0, 40.0)})
    # clear redis counters
    from app.budget import get_redis
    get_redis().flushall()
    yield
