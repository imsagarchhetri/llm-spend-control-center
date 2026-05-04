from app.classifier import classify_tier
from app.router import handle
from app.schemas import ChatRequest


def test_classifier_tiers():
    assert classify_tier("Extract the email from this note", "reply_draft") == 1
    assert classify_tier("Summarize this thread", "reply_draft") == 2
    assert classify_tier("Analyze the root cause and compare fixes", "reply_draft") == 3
    assert classify_tier("anything", "legal_review") == 3        # override
    assert classify_tier("simple", "reply_draft", risk="high") == 3


def test_simple_request_routes_to_cheap_model():
    r = handle(ChatRequest(prompt="Extract the email from: hi@x.com",
                           team="support", feature="reply_draft"))
    assert r.tier == 1
    assert r.model == "gpt-4o-mini"
    assert r.routed_savings_usd >= 0


def test_override_feature_forces_strong_model():
    r = handle(ChatRequest(prompt="short", team="support", feature="legal_review"))
    assert r.tier == 3
    assert r.model == "gpt-4o"
