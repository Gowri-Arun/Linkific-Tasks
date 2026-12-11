"""Day-23 observable interface over Day-22's five-agent LangGraph workflow.

The original implementation is deliberately imported without modification. This
module adds an auditable node-level communication trace around its compiled graph.
"""
from __future__ import annotations

import copy
import importlib.util
import json
import sys
import time
from pathlib import Path
from typing import Any

DAY22_FILE = Path(__file__).resolve().parents[1] / "Day-22" / "multi_agent.py"


def _load_day22() -> Any:
    spec = importlib.util.spec_from_file_location("day22_multi_agent", DAY22_FILE)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Day-22 implementation is unavailable: {DAY22_FILE}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


_day22 = _load_day22()
ABSTENTION = _day22.ABSTENTION
LocalDocumentRetriever = _day22.LocalDocumentRetriever
SarvamRoleAdapter = _day22.SarvamRoleAdapter
build_workflow = _day22.build_workflow
run_research = _day22.run_research


def _json_copy(value: Any) -> Any:
    """Copy trace values into JSON-safe, immutable evidence snapshots."""
    return json.loads(json.dumps(value, default=str))


def _merge(state: dict[str, Any], update: dict[str, Any]) -> None:
    # These two state fields use LangGraph's additive reducer in Day-22.
    for key, value in update.items():
        if key in {"execution_trace", "errors"}:
            state[key] = [*state.get(key, []), *value]
        else:
            state[key] = value


def run_traced_research(
    query: str,
    retriever: LocalDocumentRetriever | None = None,
    adapter: SarvamRoleAdapter | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Run all Day-22 agents and return the result plus actual graph updates.

    ``StateGraph.stream(..., stream_mode='updates')`` yields each node's real
    output delta. The pre-node state snapshot and the reducer-aware post-node
    state are recorded so the trace exposes inter-agent communication exactly.
    """
    graph = build_workflow(retriever, adapter)
    state: dict[str, Any] = {"original_query": query, "execution_trace": [], "errors": []}
    communications: list[dict[str, Any]] = []
    started = time.perf_counter()

    for update_event in graph.stream(copy.deepcopy(state), stream_mode="updates"):
        agent, output = next(iter(update_event.items()))
        input_state = _json_copy(state)
        output_delta = _json_copy(output)
        _merge(state, output)
        communications.append(
            {
                "step": len(communications) + 1,
                "agent": agent,
                "input_state": input_state,
                "output_delta": output_delta,
                "state_after": _json_copy(state),
            }
        )

    state["wall_clock_ms"] = round((time.perf_counter() - started) * 1000, 3)
    return state, communications


def write_communication_log(path: str | Path, query: str) -> dict[str, Any]:
    """Execute one request and persist its unmodified communication evidence."""
    result, communications = run_traced_research(query)
    record = {
        "run_metadata": {
            "query": query,
            "execution_mode": result["model_execution_mode"],
            "agent_count": 5,
            "communication_steps": len(communications),
            "wall_clock_ms": result["wall_clock_ms"],
        },
        "communications": communications,
        "final_state": _json_copy(result),
        "final_response": result["final_report"],
    }
    Path(path).write_text(json.dumps(record, indent=2), encoding="utf-8")
    return record
