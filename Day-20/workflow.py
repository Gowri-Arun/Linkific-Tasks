"""Bounded validated workflows with structured traces."""
from __future__ import annotations
import time
from execution_guard import Decision, assess
from tools import invoke

def run_steps(request: str, steps: list[tuple[str, dict]]):
    trace, outputs, dependency_ok = [], [], True
    for tool, args in steps[:3]:
        start = time.perf_counter(); guard = assess(tool, args, request, dependency_ok)
        item = {"tool": tool, "arguments": args, "decision": guard.decision.value, "reason": guard.reason}
        if guard.decision == Decision.EXECUTE:
            output = invoke(tool, args); item["status"] = "ok" if output["ok"] else "failed"; outputs.append(output); dependency_ok = output["ok"]
        else: item["status"] = "blocked"; dependency_ok = False; outputs.append({"ok": False, "error": guard.reason})
        item["latency_ms"] = round((time.perf_counter() - start) * 1000, 3); trace.append(item)
        if not dependency_ok: break
    return {"outputs": outputs, "trace": trace}

def database_to_calculator(): return run_steps("calculate total sales", [("database", {"query": "SELECT SUM(revenue) AS total FROM sales"}), ("calculator", {"expression": "4200 / 4"})])
def file_to_analyzer_to_email(confirm=True): return run_steps("analyze metrics and email summary", [("file_reader", {"path": "business_metrics.csv"}), ("data_analyzer", {"path": "business_metrics.csv", "group_by": "region", "metric": "revenue"}), ("email", {"to": "team@example.com", "subject": "Metrics", "body": "Summary attached", "confirm": confirm})])
def weather_to_email(location="London", confirm=True): return run_steps("get weather then email it", [("weather", {"location": location}), ("email", {"to": "team@example.com", "subject": "Weather", "body": "Weather update", "confirm": confirm})])
