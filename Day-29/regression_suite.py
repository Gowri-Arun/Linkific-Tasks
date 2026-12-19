"""Regression suite and measured evaluation for the Day-29 LangGraph workflow."""
from __future__ import annotations

import csv
from pathlib import Path

from fault_injector import FaultConfig
from workflow_engine import run_workflow

REGRESSION_SCENARIOS = [
    {
        "scenario": "nominal_execution",
        "query": "When does Project Orion launch?",
        "target_node": "tool_retrieval",
        "failure_type": "none",
        "affected_attempts": 0,
        "max_retries": 2,
        "expected_safeguarded": "success",
    },
    {
        "scenario": "transient_timeout_recovery",
        "query": "When does Project Orion launch?",
        "target_node": "tool_retrieval",
        "failure_type": "api_timeout",
        "affected_attempts": 1,
        "max_retries": 2,
        "expected_safeguarded": "recovered",
    },
    {
        "scenario": "transient_tool_exception_recovery",
        "query": "Who manages Project Orion?",
        "target_node": "tool_retrieval",
        "failure_type": "tool_exception",
        "affected_attempts": 1,
        "max_retries": 2,
        "expected_safeguarded": "recovered",
    },
    {
        "scenario": "malformed_response_containment",
        "query": "When does Project Atlas launch?",
        "target_node": "tool_retrieval",
        "failure_type": "malformed_response",
        "affected_attempts": 1,
        "max_retries": 2,
        "expected_safeguarded": "recovered",
    },
    {
        "scenario": "empty_retrieval_recovery",
        "query": "What are the support desk hours?",
        "target_node": "tool_retrieval",
        "failure_type": "empty_retrieval",
        "affected_attempts": 1,
        "max_retries": 2,
        "expected_safeguarded": "recovered",
    },
    {
        "scenario": "persistent_failure_graceful_stop",
        "query": "When does Project Orion launch?",
        "target_node": "tool_retrieval",
        "failure_type": "persistent_failure",
        "affected_attempts": 5,
        "max_retries": 2,
        "expected_safeguarded": "failed",
    },
    {
        "scenario": "retry_exhaustion_containment",
        "query": "Who manages Project Orion?",
        "target_node": "tool_retrieval",
        "failure_type": "api_timeout",
        "affected_attempts": 3,
        "max_retries": 1,
        "expected_safeguarded": "failed",
    },
]


def _summarize_mode(rows: list[dict], mode: str) -> dict:
    subset = [r for r in rows if r["mode"] == mode]
    total = len(subset) or 1
    correct = sum(1 for r in subset if r["expected_met"])
    recovered = sum(1 for r in subset if r["status"] == "recovered")
    recoverable_total = sum(1 for r in subset if r["expected_status"] == "recovered") or 1
    graceful = sum(1 for r in subset if r["status"] == "failed" and r["recovery_outcome"] == "graceful_termination")
    unrecoverable_total = sum(1 for r in subset if r["expected_status"] == "failed") or 1
    valid_outputs = sum(1 for r in subset if r["output_valid"])
    avg_retries = round(sum(r["retry_count"] for r in subset) / total, 2)
    avg_latency = round(sum(r["duration_ms"] for r in subset) / total, 3)

    return {
        "execution_correctness": round((correct / total) * 100, 1),
        "recovery_success": round((recovered / recoverable_total) * 100, 1),
        "graceful_failure_handling": round((graceful / unrecoverable_total) * 100, 1),
        "output_validity": round((valid_outputs / total) * 100, 1),
        "retry_overhead": avg_retries,
        "avg_latency_ms": avg_latency,
    }


def run_regression_suite(save_csv: bool = False) -> dict:
    """Execute all regression scenarios against the real Day-19 workflow."""
    rows: list[dict] = []
    for item in REGRESSION_SCENARIOS:
        for mode, safeguards in (("baseline", False), ("safeguarded", True)):
            cfg = FaultConfig(
                target_node=item["target_node"],
                failure_type=item["failure_type"],
                affected_attempts=item["affected_attempts"],
                max_retries=item["max_retries"],
                safeguards_enabled=safeguards,
            )
            res = run_workflow(item["query"], cfg)
            expected = item["expected_safeguarded"] if safeguards else (
                "success" if item["failure_type"] == "none" else "failed"
            )
            rows.append(
                {
                    "scenario": item["scenario"],
                    "mode": mode,
                    "failure_type": item["failure_type"],
                    "status": res["status"],
                    "expected_status": expected,
                    "expected_met": res["status"] == expected,
                    "retry_count": res["retry_count"],
                    "duration_ms": res["duration_ms"],
                    "output_valid": res["output_valid"],
                    "recovery_outcome": res["recovery_outcome"],
                    "failed_node": res["failed_node"] or "none",
                }
            )

    if save_csv:
        csv_path = Path(__file__).resolve().parent / "evaluation_results.csv"
        with csv_path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

    return {
        "scenario_count": len(REGRESSION_SCENARIOS),
        "rows": rows,
        "baseline": _summarize_mode(rows, "baseline"),
        "safeguarded": _summarize_mode(rows, "safeguarded"),
    }
