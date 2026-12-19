"""Automated tests for AgentCrashLab comparative experiments, fault injection, and evaluation."""
import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import app

client = TestClient(app)


def test_nominal_experiment_succeeds_in_both_modes():
    res = client.post(
        "/api/experiments/run",
        json={
            "query": "When does Project Orion launch?",
            "target_node": "tool_retrieval",
            "failure_type": "none",
            "affected_attempts": 0,
            "max_retries": 2,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["baseline"]["status"] == "success"
    assert body["safeguarded"]["status"] == "success"
    assert "15 October 2026" in body["safeguarded"]["final_response"]


def test_transient_timeout_recovers_in_safeguarded_and_fails_in_baseline():
    res = client.post(
        "/api/experiments/run",
        json={
            "query": "When does Project Orion launch?",
            "target_node": "tool_retrieval",
            "failure_type": "api_timeout",
            "affected_attempts": 1,
            "max_retries": 2,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["baseline"]["status"] == "failed"
    assert body["baseline"]["failed_node"] == "tool_retrieval"
    assert body["safeguarded"]["status"] == "recovered"
    assert body["safeguarded"]["retry_count"] == 1
    assert body["safeguarded"]["output_valid"] is True
    assert "recovered" in body["diagnostics"]["summary"].lower()


def test_persistent_failure_terminates_gracefully():
    res = client.post(
        "/api/experiments/run",
        json={
            "query": "When does Project Orion launch?",
            "target_node": "tool_retrieval",
            "failure_type": "persistent_failure",
            "affected_attempts": 5,
            "max_retries": 2,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["safeguarded"]["status"] == "failed"
    assert body["safeguarded"]["recovery_outcome"] == "graceful_termination"
    assert body["safeguarded"]["output_valid"] is False
    assert body["safeguarded"]["retry_count"] == 2


def test_malformed_response_is_rejected_by_safeguards():
    res = client.post(
        "/api/experiments/run",
        json={
            "query": "When does Project Atlas launch?",
            "target_node": "tool_retrieval",
            "failure_type": "malformed_response",
            "affected_attempts": 1,
            "max_retries": 2,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["baseline"]["status"] == "invalid"
    assert body["baseline"]["output_valid"] is False
    assert body["safeguarded"]["status"] == "recovered"
    assert body["safeguarded"]["output_valid"] is True


def test_experiment_persistence_replay_and_export():
    run_res = client.post(
        "/api/experiments/run",
        json={
            "query": "Who manages Project Orion?",
            "target_node": "tool_retrieval",
            "failure_type": "empty_retrieval",
            "affected_attempts": 1,
            "max_retries": 2,
        },
    )
    exp_id = run_res.json()["experiment_id"]

    get_res = client.get(f"/api/experiments/{exp_id}")
    assert get_res.status_code == 200
    assert get_res.json()["experiment_id"] == exp_id

    replay_res = client.post(f"/api/experiments/{exp_id}/replay")
    assert replay_res.status_code == 200
    assert replay_res.json()["replayed_from"] == exp_id

    json_exp = client.get(f"/api/experiments/{exp_id}/export?format=json")
    csv_exp = client.get(f"/api/experiments/{exp_id}/export?format=csv")
    assert json_exp.status_code == 200
    assert csv_exp.status_code == 200
    assert "run_id" in csv_exp.text


def test_workflow_regression_evaluation_returns_measured_metrics():
    res = client.get("/api/evaluation/workflow")
    assert res.status_code == 200
    body = res.json()
    assert body["scenario_count"] == 7
    assert body["safeguarded"]["execution_correctness"] == 100.0
    assert body["safeguarded"]["output_validity"] > body["baseline"]["output_validity"]
