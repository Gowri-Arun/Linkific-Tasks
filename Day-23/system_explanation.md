# System Explanation

## Reuse boundary

`multi_agent.py` loads Day-22's unchanged `multi_agent.py` by file path. That implementation supplies the five LangGraph nodes: Coordinator, Research Agent, Analyzer, Critic, and Writer; it also supplies Fallback. Day-23 only adds observable execution capture around `StateGraph.stream` and does not modify any earlier-day file.

## Shared State And Routing

The typed state carries the original query, research plan, retrieval query, cited evidence, analysis, critic verdict and feedback, attempt counter, errors, final report, and an additive execution trace. Each node returns a delta. LangGraph merges additive `execution_trace` and `errors`; Day-23 mirrors that merge solely to reconstruct the state snapshots in its audit log.

Critic approval routes to Writer. Any rejection increments `attempt_counter` and routes to Research Agent until the counter exceeds two. The next conditional route uses Fallback, returning a clear abstention without invalid citations. Retrieval exceptions become auditable errors and participate in the same bounded recovery path.

## Deterministic Operation

The default `LocalDocumentRetriever` searches Day-22's local text fixtures. Live Sarvam calls are disabled unless explicit existing opt-in flags are set, so the delivered run has no API cost and is reproducible. The generated log records `offline-deterministic-extractive (live Sarvam not_run)` rather than claiming live model execution.

## Project Integration

`project_integration.py` exposes `ResearchService.answer(request)` via `CompanyResearchAgent` and `handle_research_request`. It accepts `{"query": "..."}` and returns a stable dictionary including response, citations, trace, abstention status, and mode. A company-owned project and its approved retrieval backend were not identified in the accessible workspace, so no external project was changed. The adapter is working locally and permits dependency injection of an approved retriever.
