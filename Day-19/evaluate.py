"""Measure linear and conditional RAG with the same deterministic backend."""
from __future__ import annotations

import csv
import statistics
import time
from pathlib import Path

from rag_graph import ABSTENTION, LocalRetriever, build_graph, export_mermaid, invoke

CASES = [
    ("factual-launch", "Direct factual", "When does Project Orion launch?", "Project Orion launches on 15 October 2026.", False, 0),
    ("factual-manager", "Direct factual", "Who manages Project Orion?", "Maya Chen manages Project Orion.", False, 0),
    ("ambiguous", "Ambiguous", "When does it launch?", ABSTENTION, True, 0),
    ("followup-date", "Conversational follow-up", "What date is it?", "Project Orion launches on 15 October 2026.", False, 0),
    ("unsupported-capital", "Unsupported", "What is the capital of France?", ABSTENTION, True, 0),
    ("unsupported-price", "Unsupported", "What does Project Orion cost?", ABSTENTION, True, 0),
    ("transient-failure", "Injected retriever failure", "Who manages Project Orion?", "Maya Chen manages Project Orion.", False, 1),
    ("two-failures", "Injected retriever failure", "When does Project Atlas launch?", "Project Atlas launches on 3 March 2027.", False, 2),
    ("exhaustion", "Retry exhaustion", "When does Project Orion launch?", ABSTENTION, True, 3),
    ("hours", "Direct factual", "What are the support desk hours?", "The support desk is open from 09:00 to 17:00 UTC.", False, 0),
    ("ambiguous-owner", "Ambiguous", "Who manages it?", ABSTENTION, True, 0),
    ("unsupported-weather", "Unsupported", "Will it rain tomorrow?", ABSTENTION, True, 0),
]


def linear(question: str, retriever: LocalRetriever) -> dict:
    try:
        docs = retriever.search(question)
        if not docs:
            return {"answer": ABSTENTION, "abstained": True, "attempts": 1}
        return {"answer": docs[0], "abstained": False, "attempts": 1}
    except Exception:
        return {"answer": ABSTENTION, "abstained": True, "attempts": 1}


def run() -> list[dict]:
    rows = []
    for workflow in ("linear", "conditional"):
        for case_id, category, question, expected, expects_abstention, injected_failures in CASES:
            retriever = LocalRetriever(failures={question.lower(): injected_failures})
            started = time.perf_counter()
            if workflow == "linear":
                result = linear(question, retriever)
            else:
                graph = build_graph(retriever)
                # Seed only the labelled follow-up case in its own thread.
                if case_id == "followup-date":
                    invoke(graph, "When does Project Orion launch?", "followup")
                    result = invoke(graph, question, "followup")
                else:
                    result = invoke(graph, question, case_id)
            elapsed = (time.perf_counter() - started) * 1000
            correct = result["answer"] == expected
            rows.append({"workflow": workflow, "case_id": case_id, "category": category,
                         "correct": correct, "failure_recovered": injected_failures > 0 and not result["abstained"],
                         "abstention_correct": result["abstained"] == expects_abstention,
                         "retrieval_attempts": result["attempts"], "latency_ms": round(elapsed, 3),
                         "answer": result["answer"]})
    return rows


def memory_isolated() -> bool:
    graph = build_graph()
    invoke(graph, "When does Project Orion launch?", "alice")
    bob = invoke(graph, "What date is it?", "bob")
    return bob["abstained"] and bob["answer"] == ABSTENTION


def write_results(rows: list[dict], output: Path) -> None:
    fields = list(rows[0])
    with output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def summary(rows: list[dict]) -> str:
    lines = []
    for workflow in ("linear", "conditional"):
        subset = [row for row in rows if row["workflow"] == workflow]
        correctness = sum(row["correct"] for row in subset) / len(subset) * 100
        recovery_rows = [row for row in subset if row["case_id"] in {"transient-failure", "two-failures"}]
        recovery = sum(row["failure_recovered"] for row in recovery_rows) / len(recovery_rows) * 100
        abstention = sum(row["abstention_correct"] for row in subset) / len(subset) * 100
        median = statistics.median(row["latency_ms"] for row in subset)
        lines.append(f"{workflow}: correctness={correctness:.1f}%, recovery={recovery:.1f}%, abstention={abstention:.1f}%, median_latency_ms={median:.3f}")
    lines.append(f"memory_isolation={memory_isolated()}")
    return "\n".join(lines)


if __name__ == "__main__":
    here = Path(__file__).parent
    rows = run()
    write_results(rows, here / "evaluation_results.csv")
    export_mermaid(build_graph(), str(here / "workflow_diagram.mmd"))
    print(summary(rows))
