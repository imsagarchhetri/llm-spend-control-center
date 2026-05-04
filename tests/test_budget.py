import pytest

from app.budget import daily_spend, check_pre_call, reconcile_post_call, BudgetDecision
from app.router import BudgetExceeded, handle
from app.schemas import ChatRequest


def test_reconcile_increments_redis_counter():
    assert daily_spend("support") == 0.0
    reconcile_post_call("support", 0.5)
    assert daily_spend("support") == pytest.approx(0.5)


def test_pre_call_blocks_when_over_budget():
    # growth daily limit is 0.04; push spend over it
    reconcile_post_call("growth", 0.05)
    assert check_pre_call("growth", 0.001, high_priority=False) == BudgetDecision.BLOCKED
    # high-priority requests are allowed to override
    assert check_pre_call("growth", 0.001, high_priority=True) == BudgetDecision.OK


def test_gateway_blocks_low_priority_over_budget():
    reconcile_post_call("growth", 0.05)
    with pytest.raises(BudgetExceeded):
        handle(ChatRequest(prompt="Summarize: x", team="growth", feature="ticket_summary"))
