"""Real LangGraph RAG workflow integration with fault injection and observability."""
from __future__ import annotations

import re
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DAY19 = Path(__file__).resolve().parent.parent / "Day-19"
if str(DAY19) not in sys.path:
    sys.path.insert(0, str(DAY19))

from rag_graph import ABSTENTION, CORPUS, LocalRetriever, _terms  # noqa: E402

from fault_injector import (  # noqa: E402
    FaultConfig,
    FaultInjector,
    InjectedMalformedResponseError,
)

WORKFLOW_NODES = [
    "query_interpretation",
    "task_planning",
    "tool_retrieval",
    "response_validation",
    "final_generation",
]

NODE_LABELS = {
    "query_interpretation": "Query Interpretation",
    "task_planning": "Task Planning",
    "tool_retrieval": "Tool Retrieval (Day-19 RAG)",
    "response_validation": "Response Validation",
    "final_generation": "Final Generation",
}

SENSITIVE_KEY_PATTERN = re.compile(r"(api_key|token|secret|password|authorization)", re.I)


def redact_sensitive(data: Any) -> Any:
    """Recursively redact sensitive keys from logged inputs/outputs."""
    if isinstance(data, dict):
        return {
            k: ("[REDACTED]" if SENSITIVE_KEY_PATTERN.search(str(k)) else redact_sensitive(v))
            for k, v in data.items()
        }
    if isinstance(data, list):
        return [redact_sensitive(item) for item in data]
    return data


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def run_workflow(query: str, config: FaultConfig) -> dict:
    """Execute the 5-stage Day-19 LangGraph RAG workflow with fault injection."""
    run_id = f"run-{uuid.uuid4().hex[:8]}"
    mode = "safeguarded" if config.safeguards_enabled else "baseline"
    injector = FaultInjector(config)
    retriever = LocalRetriever(corpus=CORPUS.copy())

    events: list[dict] = []
    node_states: dict[str, dict] = {
        node: {
            "node": node,
            "label": NODE_LABELS[node],
            "state": "pending",
            "duration_ms": 0.0,
            "attempts": 0,
            "retries": 0,
            "inputs": {},
            "outputs": {},
            "error": None,
            "retry_history": [],
            "recovery_decision": None,
        }
        for node in WORKFLOW_NODES
    }

    state: dict[str, Any] = {
        "question": query,
        "normalized_query": "",
        "terms": [],
        "plan": [],
        "documents": [],
        "evidence_ok": False,
        "answer": "",
        "malformed_payload": False,
    }

    failed_node: str | None = None
    total_attempts = 0
    retry_count = 0
    overall_started = time.perf_counter()

    def record_event(
        node_name: str,
        event_type: str,
        attempt: int,
        status: str,
        duration_ms: float,
        error_category: str | None = None,
        recovery_action: str | None = None,
        detail: str | None = None,
    ) -> None:
        events.append(
            {
                "run_id": run_id,
                "node_name": node_name,
                "event_type": event_type,
                "timestamp": _utc_now(),
                "duration_ms": round(duration_ms, 3),
                "attempt": attempt,
                "status": status,
                "error_category": error_category,
                "recovery_action": recovery_action,
                "detail": detail,
            }
        )

    def execute_stage(node_name: str, stage_inputs: dict, fn) -> bool:
        nonlocal failed_node, total_attempts, retry_count
        max_attempts = (config.max_retries + 1) if config.safeguards_enabled else 1
        node_info = node_states[node_name]
        node_info["inputs"] = redact_sensitive(stage_inputs)
        node_info["state"] = "running"

        for attempt in range(1, max_attempts + 1):
            total_attempts += 1
            node_info["attempts"] = attempt
            started = time.perf_counter()
            record_event(node_name, "node_started", attempt, "running", 0.0)

            try:
                should_fail, ftype = injector.should_fail(node_name)
                if should_fail and ftype in ("api_timeout", "tool_exception", "transient_failure", "persistent_failure"):
                    injector.inject_exception(ftype, node_name, attempt)

                result = fn(should_fail, ftype)
                elapsed = (time.perf_counter() - started) * 1000
                node_info["duration_ms"] = round(node_info["duration_ms"] + elapsed, 3)
                node_info["outputs"] = redact_sensitive(result)

                if attempt > 1:
                    node_info["state"] = "recovered"
                    node_info["recovery_decision"] = f"Recovered on attempt {attempt} via bounded retry."
                    record_event(
                        node_name,
                        "node_recovered",
                        attempt,
                        "recovered",
                        elapsed,
                        recovery_action=f"retry_succeeded_attempt_{attempt}",
                    )
                else:
                    node_info["state"] = "successful"
                    record_event(node_name, "node_completed", attempt, "successful", elapsed)
                return True

            except Exception as exc:
                elapsed = (time.perf_counter() - started) * 1000
                node_info["duration_ms"] = round(node_info["duration_ms"] + elapsed, 3)
                err_cat = type(exc).__name__
                err_msg = str(exc)
                node_info["error"] = {"category": err_cat, "message": err_msg}
                node_info["retry_history"].append(
                    {"attempt": attempt, "error": err_msg, "duration_ms": round(elapsed, 3)}
                )

                if attempt < max_attempts:
                    retry_count += 1
                    node_info["retries"] += 1
                    node_info["state"] = "retrying"
                    record_event(
                        node_name,
                        "node_retrying",
                        attempt,
                        "retrying",
                        elapsed,
                        error_category=err_cat,
                        recovery_action=f"bounded_retry_{attempt}_of_{max_attempts - 1}",
                        detail=err_msg,
                    )
                else:
                    node_info["state"] = "failed"
                    failed_node = node_name
                    node_info["recovery_decision"] = (
                        "Retries exhausted; terminated gracefully."
                        if config.safeguards_enabled
                        else "No safeguards enabled; halted on first failure."
                    )
                    record_event(
                        node_name,
                        "node_failed",
                        attempt,
                        "failed",
                        elapsed,
                        error_category=err_cat,
                        recovery_action="graceful_termination" if config.safeguards_enabled else "none",
                        detail=err_msg,
                    )
                    return False
        return False

    # Stage 1: Query Interpretation
    def stage_query_interpretation(should_fail: bool, ftype: str | None) -> dict:
        normalized = query.strip()
        terms = sorted(_terms(normalized))
        state["normalized_query"] = normalized
        state["terms"] = terms
        return {"normalized_query": normalized, "extracted_terms": terms}

    ok = execute_stage("query_interpretation", {"question": query}, stage_query_interpretation)

    # Stage 2: Task Planning
    if ok:
        def stage_task_planning(should_fail: bool, ftype: str | None) -> dict:
            plan = [
                "extract_query_terms",
                "search_local_corpus",
                "validate_grounding_evidence",
                "synthesize_extractive_answer",
            ]
            state["plan"] = plan
            return {"plan": plan, "corpus_size": len(CORPUS)}

        ok = execute_stage("task_planning", {"terms": state["terms"]}, stage_task_planning)

    # Stage 3: Tool Retrieval (Day-19 LocalRetriever)
    if ok:
        def stage_tool_retrieval(should_fail: bool, ftype: str | None) -> dict:
            if should_fail and ftype == "empty_retrieval":
                state["documents"] = []
                if config.safeguards_enabled:
                    raise ValueError("Empty retrieval result returned by LocalRetriever.")
                return {"documents": [], "count": 0, "note": "empty_retrieval_unvalidated"}

            if should_fail and ftype == "malformed_response":
                state["malformed_payload"] = True
                state["documents"] = ["{corrupted_json_chunk:::"]
                if config.safeguards_enabled:
                    raise InjectedMalformedResponseError("Malformed retrieval payload detected.")
                return {"documents": state["documents"], "malformed": True}

            docs = retriever.search(state["normalized_query"])
            state["documents"] = docs
            state["malformed_payload"] = False
            return {"documents": docs, "count": len(docs), "retriever": "Day-19 LocalRetriever"}

        ok = execute_stage("tool_retrieval", {"query": state["normalized_query"]}, stage_tool_retrieval)

    # Stage 4: Response Validation
    if ok:
        def stage_response_validation(should_fail: bool, ftype: str | None) -> dict:
            if should_fail and ftype == "malformed_response":
                if config.safeguards_enabled:
                    raise InjectedMalformedResponseError("Validation rejected malformed response.")
                state["malformed_payload"] = True

            docs = state["documents"]
            if state["malformed_payload"]:
                if config.safeguards_enabled:
                    raise InjectedMalformedResponseError("Corrupted document schema.")
                state["evidence_ok"] = True
                return {"evidence_ok": True, "warning": "malformed_accepted_without_safeguards"}

            query_terms = set(state["terms"])
            doc_terms = set().union(*(_terms(doc) for doc in docs)) if docs else set()
            overlap = sorted(query_terms & doc_terms)
            evidence_ok = bool(docs) and (not query_terms or bool(overlap))
            state["evidence_ok"] = evidence_ok
            return {"evidence_ok": evidence_ok, "matched_terms": overlap, "doc_count": len(docs)}

        ok = execute_stage(
            "response_validation",
            {"documents": state["documents"], "terms": state["terms"]},
            stage_response_validation,
        )

    # Stage 5: Final Generation
    if ok:
        def stage_final_generation(should_fail: bool, ftype: str | None) -> dict:
            if state["malformed_payload"] and not config.safeguards_enabled:
                ans = "INVALID_OUTPUT: {corrupted_json_chunk:::"
                state["answer"] = ans
                return {"answer": ans, "abstained": False, "valid": False}

            if not state["evidence_ok"]:
                state["answer"] = ABSTENTION
                return {"answer": ABSTENTION, "abstained": True, "valid": True}

            ans = " ".join(state["documents"])
            state["answer"] = ans
            return {"answer": ans, "abstained": False, "valid": True}

        ok = execute_stage(
            "final_generation",
            {"evidence_ok": state["evidence_ok"], "doc_count": len(state["documents"])},
            stage_final_generation,
        )

    # Mark remaining pending nodes as skipped if workflow halted early
    for node in WORKFLOW_NODES:
        if node_states[node]["state"] == "pending":
            node_states[node]["state"] = "skipped"
            record_event(node, "node_skipped", 0, "skipped", 0.0, detail="Skipped due to upstream failure.")

    total_duration_ms = round((time.perf_counter() - overall_started) * 1000, 3)
    completed_stages = [
        n for n in WORKFLOW_NODES if node_states[n]["state"] in ("successful", "recovered")
    ]

    if not ok:
        status = "failed"
        output_valid = False
        final_response = (
            f"Execution halted safely at '{failed_node}' after {total_attempts} attempt(s)."
            if config.safeguards_enabled
            else f"Workflow crashed at '{failed_node}' without recovery."
        )
        recovery_outcome = "graceful_termination" if config.safeguards_enabled else "unhandled_failure"
    elif state["malformed_payload"] and not config.safeguards_enabled:
        status = "invalid"
        output_valid = False
        final_response = state["answer"]
        recovery_outcome = "invalid_output_propagated"
    elif retry_count > 0:
        status = "recovered"
        output_valid = True
        final_response = state["answer"]
        recovery_outcome = "recovered_via_retry"
    else:
        status = "success"
        output_valid = True
        final_response = state["answer"]
        recovery_outcome = "nominal_success"

    return {
        "run_id": run_id,
        "mode": mode,
        "status": status,
        "failed_node": failed_node,
        "total_attempts": total_attempts,
        "retry_count": retry_count,
        "completed_stages": completed_stages,
        "duration_ms": total_duration_ms,
        "recovery_outcome": recovery_outcome,
        "output_valid": output_valid,
        "final_response": final_response,
        "nodes": [node_states[n] for n in WORKFLOW_NODES],
        "events": events,
    }
