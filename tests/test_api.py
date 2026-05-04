from fastapi.testclient import TestClient

from app.api import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json()["status"] == "ok"


def test_chat_routes_and_reports_savings():
    r = client.post("/v1/chat", json={"prompt": "Extract the email from: a@b.com",
                                       "team": "support", "feature": "reply_draft"})
    assert r.status_code == 200
    body = r.json()
    assert body["tier"] == 1
    assert body["cost_usd"] >= 0


def test_budget_endpoint_and_block():
    # exhaust the tiny growth budget ($0.04/day), then expect a 429
    for _ in range(100):
        client.post("/v1/chat", json={"prompt": "Analyze root cause " * 50,
                                      "team": "growth", "feature": "incident_summary"})
    b = client.get("/v1/budget/growth").json()
    assert b["spent_today"] > 0
    r = client.post("/v1/chat", json={"prompt": "Summarize: x", "team": "growth",
                                      "feature": "ticket_summary"})
    assert r.status_code == 429
