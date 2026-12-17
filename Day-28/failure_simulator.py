"""Deterministic local failure simulation for a small AI-agent tool workflow.

No network calls or wall-clock delays are used: a timeout is a traceable,
synthetic failure outcome.  This makes scenarios repeatable in tests.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class FailureType(str, Enum):
    SUCCESS = "success"
    API_TIMEOUT = "api_timeout"
    TOOL_FAILURE = "tool_failure"
    INVALID_RESPONSE = "invalid_response"


@dataclass(frozen=True)
class Scenario:
    """A deterministic failure plan for one named tool invocation."""

    name: str
    failure_type: FailureType = FailureType.SUCCESS
    failures_before_success: int = 0
    max_retries: int = 0

    def __post_init__(self) -> None:
        if self.failures_before_success < 0 or self.max_retries < 0:
            raise ValueError("failure and retry counts must be non-negative")


@dataclass
class ExecutionResult:
    status: str
    attempts: int
    logs: List[Dict[str, Any]] = field(default_factory=list)
    reason: Optional[str] = None
    response: Optional[Dict[str, str]] = None

    def as_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status, "attempts": self.attempts, "reason": self.reason,
            "response": self.response, "logs": self.logs,
        }


class FailureSimulator:
    """Executes a bounded synthetic tool call and records structured events."""

    def run(self, scenario: Scenario) -> ExecutionResult:
        logs: List[Dict[str, Any]] = [self._event("workflow_started", scenario, 0)]
        for attempt in range(1, scenario.max_retries + 2):
            logs.append(self._event("tool_call", scenario, attempt))
            outcome = self._tool_outcome(scenario, attempt)
            if outcome is None:
                response = {"status": "ok", "answer": "synthetic answer"}
                logs.append(self._event("tool_result", scenario, attempt, response=response))
                logs.append(self._event("workflow_completed", scenario, attempt))
                return ExecutionResult("success", attempt, logs, response=response)

            logs.append(self._event("failure_detected", scenario, attempt, failure=outcome))
            if attempt <= scenario.max_retries:
                logs.append(self._event("retry_scheduled", scenario, attempt, failure=outcome))
                continue
            logs.append(self._event("workflow_stopped", scenario, attempt, reason="retries_exhausted"))
            return ExecutionResult("failed", attempt, logs, "retries_exhausted")
        raise RuntimeError("unreachable bounded retry state")

    @staticmethod
    def _tool_outcome(scenario: Scenario, attempt: int) -> Optional[str]:
        if attempt <= scenario.failures_before_success:
            return scenario.failure_type.value
        if scenario.failure_type == FailureType.INVALID_RESPONSE and scenario.failures_before_success == 0:
            # Zero preceding failures denotes a persistently malformed fixture.
            return FailureType.INVALID_RESPONSE.value
        return None

    @staticmethod
    def _event(event: str, scenario: Scenario, attempt: int, **details: Any) -> Dict[str, Any]:
        return {"event": event, "scenario": scenario.name, "attempt": attempt, **details}
