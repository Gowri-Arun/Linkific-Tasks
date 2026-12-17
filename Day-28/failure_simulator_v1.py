"""Initial deterministic failure simulator for the AgentCrashLab exercise.

This intentionally compact baseline is retained for before/after evaluation.
"""


class FailureSimulatorV1:
    """Runs one synthetic tool call with retry handling."""

    def run(self, scenario):
        retries = scenario.get("max_retries", 0)
        failures = scenario.get("failures_before_success", 0)
        kind = scenario.get("failure_type", "success")
        logs = []
        for attempt in range(retries + 1):
            logs.append({"event": "tool_call", "attempt": attempt + 1})
            if attempt < failures:
                logs.append({"event": "error", "type": kind, "attempt": attempt + 1})
                continue
            # Baseline limitation: malformed data is returned as a successful result.
            response = "not-a-response" if kind == "invalid_response" else {"status": "ok", "answer": "synthetic answer"}
            logs.append({"event": "result", "attempt": attempt + 1, "response": response})
            return {"status": "success", "attempts": attempt + 1, "logs": logs}
        logs.append({"event": "stopped", "reason": "retries_exhausted"})
        return {"status": "failed", "attempts": retries + 1, "reason": "retries_exhausted", "logs": logs}
