"""Run a small reproducible linear-versus-multi-agent evaluation."""
from __future__ import annotations

import csv
import statistics
import time
from pathlib import Path

from multi_agent import ABSTENTION, LocalDocumentRetriever, run_linear, run_research

CASES = [
    ("orion-launch", "supported", "When does Project Orion launch?", "15 October 2026", False, 0, False),
    ("orion-manager", "supported", "Who manages Project Orion?", "Maya Chen", False, 0, False),
    ("orion-budget", "supported", "What is Orion's budget?", "2.4 million", False, 0, False),
    ("borealis-safety", "supported", "How often are Borealis safety inspections?", "14 days", False, 0, False),
    ("aurora-lead", "supported", "Who leads Aurora?", "Leo Martinez", False, 0, False),
    ("aurora-retention", "supported", "How long does Aurora retain data?", "90 days", False, 0, False),
    ("capital", "insufficient", "What is the capital of France?", ABSTENTION, True, 0, False),
    ("weather", "insufficient", "Will it rain tomorrow?", ABSTENTION, True, 0, False),
    ("ambiguous", "ambiguous", "When does it launch?", ABSTENTION, True, 0, False),
    ("recover", "recoverable failure", "Who manages Project Orion?", "Maya Chen", False, 1, False),
    ("exhaust", "retry exhaustion", "When does Project Orion launch?", ABSTENTION, True, 3, False),
    ("invalid", "invalid output", "When does Project Orion launch?", ABSTENTION, True, 0, True),
]


def evaluate() -> list[dict[str, object]]:
    rows = []
    for workflow in ("linear", "multi-agent"):
        for case_id, category, question, expected, expect_abstain, failures, invalid in CASES:
            retriever = LocalDocumentRetriever(failures={question.lower(): failures}, invalid_queries={question.lower()} if invalid else set())
            started = time.perf_counter()
            result = run_linear(question, retriever) if workflow == "linear" else run_research(question, retriever)
            latency = (time.perf_counter() - started) * 1000
            answer = str(result["final_report"])
            evidence = result.get("evidence", [])
            citations_valid = bool(evidence) and all({"document_name", "chunk_id", "excerpt"} <= set(item) for item in evidence)
            if result["abstained"]:
                citations_valid = not evidence
            correct = (expected in answer) if not expect_abstain else bool(result["abstained"])
            rows.append({"workflow": workflow, "case_id": case_id, "category": category, "correct": correct,
                         "citation_valid": citations_valid, "abstention_correct": result["abstained"] == expect_abstain,
                         "recoverable_failure_recovered": case_id == "recover" and not result["abstained"],
                         "retry_exhaustion_correct": case_id == "exhaust" and result["abstained"] and result.get("attempt_counter") == 3,
                         "latency_ms": round(latency, 3),
                         "agent_executions": len(result["execution_trace"]), "abstained": result["abstained"], "answer": answer.replace("\n", " ")})
    return rows


def summary(rows: list[dict[str, object]]) -> str:
    lines = []
    for workflow in ("linear", "multi-agent"):
        group = [row for row in rows if row["workflow"] == workflow]
        percent = lambda key: 100 * sum(bool(row[key]) for row in group) / len(group)
        recover = next(row for row in group if row["case_id"] == "recover")
        exhaust = next(row for row in group if row["case_id"] == "exhaust")
        lines.append(f"{workflow}: correctness={percent('correct'):.1f}%, citation_validity={percent('citation_valid'):.1f}%, abstention={percent('abstention_correct'):.1f}%, recoverable_failure_recovered={bool(recover['recoverable_failure_recovered'])}, retry_exhaustion_correct={bool(exhaust['retry_exhaustion_correct'])}, median_latency_ms={statistics.median(float(row['latency_ms']) for row in group):.3f}, average_agent_executions={statistics.mean(int(row['agent_executions']) for row in group):.2f}")
    return "\n".join(lines)


if __name__ == "__main__":
    rows = evaluate()
    output = Path(__file__).parent / "evaluation_results.csv"
    with output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)
    print(summary(rows))
