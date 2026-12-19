"""Deterministic evidence-based failure diagnostics for AgentCrashLab."""
from __future__ import annotations


def generate_diagnostics(baseline: dict, safeguarded: dict, config: dict) -> dict:
    """Generate a deterministic diagnostic summary grounded in execution events."""
    failure_type = config.get("failure_type", "none")
    target_node = config.get("target_node", "tool_retrieval")

    if failure_type == "none":
        return {
            "root_failure_location": "None",
            "failure_propagation": "No faults injected; all 5 workflow stages completed normally.",
            "recovery_mechanism": "Not required (nominal execution).",
            "final_outcome": "Both baseline and safeguarded runs succeeded with valid grounded output.",
            "recommended_mitigation": "Maintain current retry and validation policies as baseline guardrails.",
            "summary": (
                "Nominal execution: no faults were injected. Both baseline and safeguarded workflows "
                "completed all 5 stages and produced valid grounded responses."
            ),
        }

    b_status = baseline.get("status", "unknown")
    s_status = safeguarded.get("status", "unknown")
    s_attempts = safeguarded.get("total_attempts", 1)
    s_retries = safeguarded.get("retry_count", 0)
    b_failed_node = baseline.get("failed_node") or target_node
    s_failed_node = safeguarded.get("failed_node")

    if b_status in ("failed", "invalid") and s_status == "recovered":
        root_loc = f"{b_failed_node} ({failure_type})"
        propagation = (
            f"In baseline mode, '{b_failed_node}' failed with {failure_type} and halted downstream execution "
            f"({len(baseline.get('completed_stages', []))}/5 stages completed)."
            if b_status == "failed"
            else f"In baseline mode, '{b_failed_node}' accepted an unvalidated {failure_type} and propagated invalid output."
        )
        recovery = (
            f"Safeguarded mode detected {failure_type} at '{target_node}', applied bounded retry policy "
            f"({s_retries} retry/retries across {s_attempts} attempt(s)), and validated the recovered output."
        )
        outcome = "Safeguarded workflow recovered and completed all 5 stages with valid output."
        mitigation = (
            f"Keep bounded retries (max_retries >= {max(1, s_retries)}) and strict schema/evidence validation "
            f"around '{target_node}'."
        )
        summary = (
            f"{target_node} failed on attempt 1 due to an injected {failure_type}. "
            f"The safeguarded retry policy recovered on attempt {s_attempts}. "
            f"Downstream validation succeeded and execution completed."
        )
    elif s_status == "failed":
        root_loc = f"{s_failed_node or target_node} ({failure_type})"
        propagation = (
            f"Both baseline and safeguarded runs encountered {failure_type} at '{target_node}'. "
            f"Safeguarded mode exhausted {s_retries} retry/retries without recovery."
        )
        recovery = (
            f"Bounded retry policy exhausted ({s_attempts} total attempts); "
            f"safeguards terminated execution gracefully without emitting a fabricated response."
        )
        outcome = "Graceful failure containment: safeguarded run halted safely with explicit error state."
        mitigation = (
            f"Add circuit-breaker or fallback corpus/cache for '{target_node}' when {failure_type} persists "
            f"beyond {config.get('max_retries', 2)} retries."
        )
        summary = (
            f"{target_node} experienced a persistent {failure_type}. "
            f"Safeguarded mode attempted {s_attempts} time(s) before exhausting retries and "
            f"gracefully terminating without returning an invalid response."
        )
    else:
        root_loc = f"{target_node} ({failure_type})"
        propagation = f"Baseline status: {b_status}; Safeguarded status: {s_status}."
        recovery = f"Safeguarded mode executed {s_attempts} attempt(s) with {s_retries} retry/retries."
        outcome = f"Safeguarded execution finished with status '{s_status}'."
        mitigation = f"Monitor '{target_node}' for {failure_type} and verify validation thresholds."
        summary = (
            f"Fault '{failure_type}' targeted '{target_node}'. "
            f"Baseline finished with '{b_status}'; safeguarded finished with '{s_status}'."
        )

    return {
        "root_failure_location": root_loc,
        "failure_propagation": propagation,
        "recovery_mechanism": recovery,
        "final_outcome": outcome,
        "recommended_mitigation": mitigation,
        "summary": summary,
    }
