"""Reusable company-project adapter for the Day-22 research agent."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from multi_agent import LocalDocumentRetriever, run_traced_research


class ResearchService(Protocol):
    """Minimal interface a web route, worker, or CLI command can depend on."""

    def answer(self, request: dict[str, Any]) -> dict[str, Any]: ...


@dataclass
class CompanyResearchAgent:
    """Adapt the existing Research Agent workflow to a stable request contract.

    Inject ``retriever`` when a company system provides its own approved document
    backend. The default remains deterministic local fixtures and has no API cost.
    """

    retriever: LocalDocumentRetriever | None = None

    def answer(self, request: dict[str, Any]) -> dict[str, Any]:
        query = request.get("query")
        if not isinstance(query, str) or not query.strip():
            return {"ok": False, "error": "request.query must be a non-empty string"}
        result, communication = run_traced_research(query.strip(), self.retriever)
        return {
            "ok": not result["abstained"],
            "answer": result["final_report"],
            "abstained": result["abstained"],
            "citations": result.get("evidence", []),
            "trace": communication,
            "mode": result["model_execution_mode"],
        }


def handle_research_request(payload: dict[str, Any]) -> dict[str, Any]:
    """Drop-in callable for a FastAPI endpoint, job consumer, or controller."""
    return CompanyResearchAgent().answer(payload)
