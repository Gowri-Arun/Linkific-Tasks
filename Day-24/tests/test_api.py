import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from main import app

client = TestClient(app)


def test_query_runs_offline_agents():
    response = client.post("/query", json={"query": "Who leads Aurora?"})
    assert response.status_code == 200
    assert response.json()["ok"] is True
    assert "Leo Martinez" in response.json()["answer"]
    assert response.json()["mode"].startswith("offline-deterministic")


def test_query_rejects_empty_request():
    assert client.post("/query", json={"query": ""}).status_code == 422


def test_query_rejects_missing_request():
    assert client.post("/query", json={}).status_code == 422


def test_health_endpoint_and_request_id():
    response = client.get("/health", headers={"X-Request-ID": "test-id"})
    assert response.json() == {"status": "ok"}
    assert response.headers["X-Request-ID"] == "test-id"


def test_ready_endpoint_reports_offline_mode():
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json()["execution_mode"] == "deterministic_offline"


def test_metrics_include_requests_errors_and_latency():
    client.get("/health")
    metrics = client.get("/metrics").json()
    assert metrics["request_count"] >= 1
    assert "error_count" in metrics and "average_latency_ms" in metrics
