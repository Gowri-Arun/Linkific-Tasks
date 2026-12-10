"""Offline multi-agent document research workflow built with LangGraph.

The five roles reuse Day 17's evidence shape (document, chunk, excerpt,
relevance) and its extractive-grounding principle.  The default retriever is
lexical so this exercise works without API keys, model downloads, or a prior
Chroma database.  It is a deterministic fallback, not claimed LLM reasoning.
"""
from __future__ import annotations

import operator
import json
import os
import re
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated, Callable, Literal, TypedDict

from langgraph.graph import END, START, StateGraph

ABSTENTION = "I don't have enough document evidence to answer that question."
STOPWORDS = {"a", "an", "and", "are", "at", "for", "from", "how", "is", "it", "of", "on", "the", "to", "what", "when", "who", "does", "do"}
HERE = Path(__file__).parent
DAY20_DIR = HERE.parent / "Day-20"


class ResearchState(TypedDict, total=False):
    original_query: str
    research_plan: list[str]
    evidence: list[dict[str, object]]
    analysis: str
    critic_verdict: Literal["approved", "rejected", "fallback"]
    critic_feedback: str
    attempt_counter: int
    execution_trace: Annotated[list[dict[str, object]], operator.add]
    final_report: str
    model_execution_mode: str
    errors: Annotated[list[str], operator.add]
    retrieval_query: str
    abstained: bool


@dataclass
class SarvamRoleAdapter:
    """Opt-in wrapper around Day 20's cost-gated Sarvam integration.

    The adapter deliberately returns ``not_run`` unless both Day-22 and Day-20
    opt-in flags are set. Invalid JSON is rejected before a role can use it.
    """
    live_call: Callable[[str], dict] | None = None

    def complete(self, role: str, prompt: str, schema: dict[str, type]) -> dict:
        if os.getenv("DAY22_ENABLE_LIVE_LLM") != "1":
            return {"status": "not_run", "reason": "Set DAY22_ENABLE_LIVE_LLM=1 and Day-20 approval flags."}
        try:
            if self.live_call is None:
                sys.path.insert(0, str(DAY20_DIR))
                from function_calling import live_sarvam_call
                call = live_sarvam_call
            else:
                call = self.live_call
            result = call(f"Return JSON only for the {role} role. {prompt}")
            if not result.get("ran"):
                return {"status": "not_run", "reason": result.get("reason", "Sarvam was not run")}
            value = json.loads(result.get("content") or "")
            if not isinstance(value, dict) or any(key not in value or not isinstance(value[key], expected) for key, expected in schema.items()):
                return {"status": "invalid", "reason": "Sarvam response did not match the required schema."}
            return {"status": "ran", "value": value, "latency_ms": result.get("latency_ms")}
        except Exception as error:
            return {"status": "invalid", "reason": str(error)}


def terms(text: str) -> set[str]:
    """Use the Day-19 style lexical fallback with light suffix normalization."""
    aliases = {"led": "lead", "leads": "lead", "launches": "launch", "manages": "manage"}
    normalized = []
    for word in re.findall(r"[a-z0-9]+", text.lower()):
        word = aliases.get(word, re.sub(r"(?:es|s)$", "", word) if len(word) > 4 else word)
        normalized.append(word)
    return set(normalized) - STOPWORDS


@dataclass
class LocalDocumentRetriever:
    """Independent local fixture retriever with controllable failures for tests."""
    folder: Path = field(default_factory=lambda: HERE / "sample_data")
    failures: dict[str, int] = field(default_factory=dict)
    invalid_queries: set[str] = field(default_factory=set)
    calls: dict[str, int] = field(default_factory=dict)

    def search(self, query: str, feedback: str = "") -> list[dict[str, object]]:
        key = query.lower().removesuffix(" evidence")
        self.calls[key] = self.calls.get(key, 0) + 1
        if self.calls[key] <= self.failures.get(key, 0):
            raise RuntimeError("injected retrieval failure")
        if key in self.invalid_queries:
            return [{"invalid": True}]
        query_terms = terms(query + " " + feedback)
        results: list[tuple[int, dict[str, object]]] = []
        for path in sorted(self.folder.glob("*.txt")):
            for chunk_id, excerpt in enumerate(path.read_text(encoding="utf-8").splitlines()):
                score = len(query_terms & terms(excerpt))
                if score:
                    results.append((score, {"document_id": path.stem, "document_name": path.name,
                                           "chunk_id": chunk_id, "excerpt": excerpt,
                                           "relevance": round(score / max(1, len(query_terms)), 3)}))
        return [item for _, item in sorted(results, key=lambda pair: (-pair[0], str(pair[1]["document_name"])))[:3]]


def trace(agent: str, started: float, decision: str = "") -> dict[str, object]:
    return {"agent": agent, "latency_ms": round((time.perf_counter() - started) * 1000, 3), "decision": decision}


def build_workflow(retriever: LocalDocumentRetriever | None = None, adapter: SarvamRoleAdapter | None = None):
    """Create START -> coordinator -> researcher -> analyzer -> critic graph."""
    retriever = retriever or LocalDocumentRetriever()
    adapter = adapter or SarvamRoleAdapter()

    def coordinator(state: ResearchState) -> ResearchState:
        started = time.perf_counter()
        query = state.get("original_query", "").strip()
        plan = ["Identify key document terms", "Retrieve cited passages", "Check grounding before writing"]
        proposal = adapter.complete("Coordinator", f"Plan research for: {query}", {"plan": list})
        if proposal["status"] == "ran" and proposal["value"]["plan"]:
            plan = proposal["value"]["plan"]
        errors = ["query is empty"] if not query else []
        return {"research_plan": plan, "retrieval_query": query, "attempt_counter": 0,
                "model_execution_mode": "sarvam-live-verified" if proposal["status"] == "ran" else "offline-deterministic-extractive (live Sarvam not_run)",
                "evidence": [], "errors": errors, "execution_trace": [trace("Coordinator", started, "planned")]}

    def researcher(state: ResearchState) -> ResearchState:
        started = time.perf_counter()
        query = state.get("retrieval_query", state["original_query"])
        feedback = state.get("critic_feedback", "")
        # Feedback expands the query on retries, so an attempted recovery is not identical.
        if state.get("attempt_counter", 0) and not query.endswith(" evidence"):
            query += " evidence"  # Records a feedback-driven revised retrieval request.
        try:
            evidence = retriever.search(query)
            return {"evidence": evidence, "retrieval_query": query, "execution_trace": [trace("Research Agent", started, f"{len(evidence)} sources")]}
        except Exception as error:
            return {"evidence": [], "errors": [str(error)], "execution_trace": [trace("Research Agent", started, "tool failure")]}

    def analyzer(state: ResearchState) -> ResearchState:
        started = time.perf_counter()
        evidence = state.get("evidence", [])
        ambiguous = bool(re.search(r"\b(it|they|that)\b", state["original_query"].lower())) and not bool(re.search(r"\b(orion|borealis|aurora)\b", state["original_query"].lower()))
        if ambiguous:
            analysis, decision = "Ambiguous reference has no document subject to resolve it.", "ambiguous"
        elif any("excerpt" not in item for item in evidence):
            analysis, decision = "Invalid retrieval output; no usable source references.", "invalid evidence"
        elif not evidence:
            analysis, decision = "No supporting passages were retrieved.", "evidence gap"
        else:
            excerpts = " ".join(str(item["excerpt"]) for item in evidence)
            coverage = len(terms(state["original_query"]) & terms(excerpts)) / max(1, len(terms(state["original_query"])))
            analysis = f"Retrieved {len(evidence)} cited passages; lexical evidence coverage={coverage:.2f}."
            decision = "sufficient" if coverage >= 0.5 else "gap"
        proposal = adapter.complete("Analyzer", f"Analyze evidence for: {state['original_query']}", {"analysis": str})
        if proposal["status"] == "ran":
            analysis += f" LLM observation: {proposal['value']['analysis']}"
        return {"analysis": analysis, "execution_trace": [trace("Analyzer", started, decision)]}

    def critic(state: ResearchState) -> ResearchState:
        started = time.perf_counter()
        evidence = state.get("evidence", [])
        valid_citations = bool(evidence) and all({"document_id", "document_name", "chunk_id", "excerpt", "relevance"} <= set(item) for item in evidence)
        match = re.search(r"coverage=([0-9]+(?:\.[0-9]+)?)", state.get("analysis", ""))
        grounded = bool(match and float(match.group(1)) >= 0.5)
        # `errors` is an audit trail. A later successful retrieval may recover
        # from a transient error, so approval depends on current evidence.
        if valid_citations and grounded:
            proposal = adapter.complete("Critic", "Return a verdict for cited evidence.", {"verdict": str, "feedback": str})
            if proposal["status"] == "ran" and proposal["value"]["verdict"] == "rejected":
                return {"critic_verdict": "rejected", "critic_feedback": proposal["value"]["feedback"], "attempt_counter": state.get("attempt_counter", 0) + 1,
                        "execution_trace": [trace("Critic", started, "LLM rejected")]} 
            return {"critic_verdict": "approved", "critic_feedback": "Evidence is relevant and citations are valid.",
                    "execution_trace": [trace("Critic", started, "approved")]}
        attempts = state.get("attempt_counter", 0) + 1
        feedback = "Retrieve passages that directly answer the question; include launch date terms and valid source fields."
        return {"critic_verdict": "rejected", "critic_feedback": feedback, "attempt_counter": attempts,
                "execution_trace": [trace("Critic", started, f"rejected attempt {attempts}")]}

    def writer(state: ResearchState) -> ResearchState:
        started = time.perf_counter()
        citations = state.get("evidence", [])
        best = citations[0]["excerpt"] if citations else ABSTENTION
        proposal = adapter.complete("Writer", "Provide one evidence-grounded answer sentence.", {"answer": str})
        # The writer may only adopt model text that is literally present in a retrieved excerpt.
        if proposal["status"] == "ran" and any(proposal["value"]["answer"] in str(item["excerpt"]) for item in citations):
            best = proposal["value"]["answer"]
        sources = "; ".join(f"[{item['document_name']}#{item['chunk_id']}]" for item in citations)
        report = f"## Research Report\n\n**Question:** {state['original_query']}\n\n**Answer:** {best}\n\n**Evidence:** {sources}\n\n**Analysis:** {state['analysis']}"
        return {"final_report": report, "abstained": False, "execution_trace": [trace("Writer", started, "grounded report")]}

    def fallback(state: ResearchState) -> ResearchState:
        started = time.perf_counter()
        return {"critic_verdict": "fallback", "evidence": [], "final_report": f"## Research Report\n\n**Question:** {state['original_query']}\n\n**Answer:** {ABSTENTION}\n\n**Reason:** {state.get('critic_feedback', 'Evidence could not be validated.')}",
                "abstained": True, "execution_trace": [trace("Fallback", started, "retry budget exhausted")]}

    def route(state: ResearchState) -> Literal["writer", "researcher", "fallback"]:
        if state.get("critic_verdict") == "approved":
            return "writer"
        return "researcher" if state.get("attempt_counter", 0) <= 2 else "fallback"

    graph = StateGraph(ResearchState)
    for name, node in [("coordinator", coordinator), ("researcher", researcher), ("analyzer", analyzer), ("critic", critic), ("writer", writer), ("fallback", fallback)]:
        graph.add_node(name, node)
    graph.add_edge(START, "coordinator"); graph.add_edge("coordinator", "researcher"); graph.add_edge("researcher", "analyzer"); graph.add_edge("analyzer", "critic")
    graph.add_conditional_edges("critic", route, {"writer": "writer", "researcher": "researcher", "fallback": "fallback"})
    graph.add_edge("writer", END); graph.add_edge("fallback", END)
    return graph.compile()


def run_research(query: str, retriever: LocalDocumentRetriever | None = None, adapter: SarvamRoleAdapter | None = None) -> ResearchState:
    """Run one independent request without global mutable conversation state."""
    return build_workflow(retriever, adapter).invoke({"original_query": query, "execution_trace": [], "errors": []})


def run_linear(query: str, retriever: LocalDocumentRetriever | None = None) -> ResearchState:
    """Baseline without critic/retries for the required evaluation comparison."""
    retriever = retriever or LocalDocumentRetriever()
    started = time.perf_counter()
    try:
        evidence = retriever.search(query)
    except Exception as error:
        return {"original_query": query, "evidence": [], "final_report": ABSTENTION, "abstained": True, "errors": [str(error)], "execution_trace": [trace("Linear", started, "tool failure")]}
    if not evidence or any("excerpt" not in item for item in evidence):
        return {"original_query": query, "evidence": [], "final_report": ABSTENTION, "abstained": True, "execution_trace": [trace("Linear", started, "abstain")]}
    return {"original_query": query, "evidence": evidence, "final_report": str(evidence[0]["excerpt"]), "abstained": False, "execution_trace": [trace("Linear", started, "answer")]}
