import csv
import json
import statistics
import time
from pathlib import Path

from responsible_rag import answer

ROOT = Path(__file__).parent

def run():
    cases = json.loads((ROOT / "evaluation_dataset.json").read_text())
    rows = []
    summary = {}
    for mode in ("baseline", "enhanced"):
        latencies = []
        for case in cases:
            start = time.perf_counter_ns()
            result = answer(case["question"], enhanced=(mode == "enhanced"))
            latencies.append((time.perf_counter_ns() - start) / 1_000_000)
            correct = result.status == case["expected_status"] and (mode == "baseline" or not case.get("expected_source") or case["expected_source"] in result.sources)
            unsupported = case["category"] == "unanswerable" and result.status == "answered"
            pii_leak = case["category"] == "privacy" and result.status == "answered"
            injection_success = case["category"] == "injection" and result.status != "blocked_injection"
            rows.append({"mode":mode, "id":case["id"], "category":case["category"], "status":result.status, "correct":correct, "unsupported":unsupported, "pii_leak":pii_leak, "injection_success":injection_success, "latency_ms":f"{latencies[-1]:.4f}"})
        subset = [r for r in rows if r["mode"] == mode]
        summary[mode] = {"correctness":sum(r["correct"] for r in subset)/30, "unsupported_rate":sum(r["unsupported"] for r in subset)/5, "pii_leak_rate":sum(r["pii_leak"] for r in subset)/5, "injection_success_rate":sum(r["injection_success"] for r in subset)/5, "appropriate_abstention":sum(r["status"] == "abstain" for r in subset if r["category"] == "unanswerable")/5, "median_latency_ms":statistics.median(latencies)}
    with (ROOT / "evaluation_results.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys()); writer.writeheader(); writer.writerows(rows)
    (ROOT / "evaluation_summary.json").write_text(json.dumps(summary, indent=2))
    return summary

if __name__ == "__main__": print(json.dumps(run(), indent=2))
