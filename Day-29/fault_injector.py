"""Fault injection engine for AgentCrashLab."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

FailureType = Literal[
    "none",
    "api_timeout",
    "tool_exception",
    "malformed_response",
    "empty_retrieval",
    "transient_failure",
    "persistent_failure",
]

WorkflowNode = Literal[
    "query_interpretation",
    "task_planning",
    "tool_retrieval",
    "response_validation",
    "final_generation",
]


class InjectedTimeoutError(TimeoutError):
    """Raised when an API timeout fault is injected."""


class InjectedToolError(RuntimeError):
    """Raised when a tool execution exception is injected."""


class InjectedMalformedResponseError(ValueError):
    """Raised when a malformed response is detected."""


@dataclass
class FaultConfig:
    target_node: WorkflowNode = "tool_retrieval"
    failure_type: FailureType = "none"
    affected_attempts: int = 1
    max_retries: int = 2
    safeguards_enabled: bool = True


class FaultInjector:
    """Deterministic fault injector scoped to a single workflow run."""

    def __init__(self, config: FaultConfig) -> None:
        self.config = config
        self.attempts_by_node: dict[str, int] = {}

    def should_fail(self, node_name: str) -> tuple[bool, str | None]:
        """Record an attempt for node_name and return (should_fail, failure_type)."""
        attempt = self.attempts_by_node.get(node_name, 0) + 1
        self.attempts_by_node[node_name] = attempt

        if self.config.failure_type == "none":
            return False, None
        if node_name != self.config.target_node:
            return False, None
        if self.config.failure_type == "persistent_failure":
            return True, "persistent_failure"
        if attempt <= self.config.affected_attempts:
            return True, self.config.failure_type
        return False, None

    def inject_exception(self, failure_type: str, node_name: str, attempt: int) -> None:
        """Raise the appropriate exception for exception-based faults."""
        if failure_type == "api_timeout":
            raise InjectedTimeoutError(
                f"Injected API timeout at '{node_name}' on attempt {attempt}."
            )
        if failure_type in ("tool_exception", "transient_failure", "persistent_failure"):
            raise InjectedToolError(
                f"Injected {failure_type} at '{node_name}' on attempt {attempt}."
            )
