"""Evaluate baseline and reviewed simulators against deterministic scenarios."""

import csv
from pathlib import Path
from failure_simulator import FailureSimulator, FailureType, Scenario
from failure_simulator_v1 import FailureSimulatorV1


SCENARIOS = [
    ("success-1", FailureType.SUCCESS, 0, 0, "success"),
    ("success-2", FailureType.SUCCESS, 0, 2, "success"),
    ("success-3", FailureType.SUCCESS, 0, 1, "success"),
    ("success-4", FailureType.SUCCESS, 0, 3, "success"),
    ("timeout-recover-1", FailureType.API_TIMEOUT, 1, 1, "success"),
    ("timeout-recover-2", FailureType.API_TIMEOUT, 2, 3, "success"),
    ("timeout-exhausted", FailureType.API_TIMEOUT, 2, 1, "failed"),
    ("timeout-no-retry", FailureType.API_TIMEOUT, 1, 0, "failed"),
    ("tool-recover-1", FailureType.TOOL_FAILURE, 1, 2, "success"),
    ("tool-recover-2", FailureType.TOOL_FAILURE, 2, 2, "success"),
    ("tool-exhausted", FailureType.TOOL_FAILURE, 3, 2, "failed"),
    ("tool-no-retry", FailureType.TOOL_FAILURE, 1, 0, "failed"),
    ("malformed-recover", FailureType.INVALID_RESPONSE, 1, 1, "success"),
    ("malformed-persistent", FailureType.INVALID_RESPONSE, 0, 1, "failed"),
    ("malformed-no-retry", FailureType.INVALID_RESPONSE, 0, 0, "failed"),
    ("timeout-recover-3", FailureType.API_TIMEOUT, 3, 3, "success"),
]


def valid_response(result):
    return isinstance(result.get("response"), dict) and result["response"].get("status") == "ok"


def evaluate_implementations():
    rows = []
    implementations = [("v1", FailureSimulatorV1()), ("reviewed", FailureSimulator())]
    for name, kind, failures, retries, expected in SCENARIOS:
        for implementation, simulator in implementations:
            if implementation == "v1":
                result = simulator.run({"failure_type": kind.value, "failures_before_success": failures, "max_retries": retries})
            else:
                result = simulator.run(Scenario(name, kind, failures, retries)).as_dict()
            status_correct = result["status"] == expected
            execution_correct = status_correct and (expected == "failed" or valid_response(result))
            recovery_applicable = failures > 0 and expected == "success"
            recovery_success = execution_correct if recovery_applicable else None
            graceful_applicable = expected == "failed"
            graceful = result["status"] == "failed" and result.get("reason") == "retries_exhausted" if graceful_applicable else None
            rows.append({
                "implementation": implementation, "scenario": name, "failure_type": kind.value,
                "expected_status": expected, "actual_status": result["status"], "attempts": result["attempts"],
                "execution_correct": execution_correct, "recovery_success": recovery_success,
                "graceful_failure": graceful,
            })
    return rows


def metrics(rows, implementation):
    selected = [row for row in rows if row["implementation"] == implementation]
    def rate(key):
        applicable = [row[key] for row in selected if row[key] is not None]
        return 100 * sum(applicable) / len(applicable)
    return {"execution_correctness": rate("execution_correct"), "recovery_success": rate("recovery_success"), "graceful_failure_handling": rate("graceful_failure")}


def write_svg(before, after):
    text = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="320">
<rect width="100%" height="100%" fill="#f8fafc"/><text x="35" y="48" font-family="Arial" font-size="25" fill="#0f172a">Deterministic evaluation: baseline versus reviewed</text>
<text x="35" y="95" font-family="Arial" font-size="18" fill="#334155">16 scenarios per implementation; local synthetic fixtures only</text>
<text x="35" y="145" font-family="Arial" font-size="20" fill="#7c2d12">v1: execution {before['execution_correctness']:.1f}% | recovery {before['recovery_success']:.1f}% | graceful {before['graceful_failure_handling']:.1f}%</text>
<text x="35" y="200" font-family="Arial" font-size="20" fill="#166534">reviewed: execution {after['execution_correctness']:.1f}% | recovery {after['recovery_success']:.1f}% | graceful {after['graceful_failure_handling']:.1f}%</text>
<text x="35" y="260" font-family="Arial" font-size="15" fill="#475569">Measured by evaluate.py; correctness requires a valid structured response for success.</text></svg>'''
    path = Path(__file__).parent / "screenshots" / "before_after_evaluation.svg"
    path.parent.mkdir(exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main():
    rows = evaluate_implementations()
    path = Path(__file__).parent / "evaluation_results.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    before, after = metrics(rows, "v1"), metrics(rows, "reviewed")
    write_svg(before, after)
    print("v1", before)
    print("reviewed", after)


if __name__ == "__main__":
    main()
