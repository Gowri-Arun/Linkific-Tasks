# AgentCrashLab (Day-29)

Chaos engineering and reliability testing platform for AI agents, integrating the **Day-19 LangGraph RAG** workflow (`LocalRetriever` + extractive grounding) with deterministic fault injection, side-by-side comparative execution, SQLite persistence, and evidence-based diagnostics.

## Startup
```powershell
uvicorn app:app --host 127.0.0.1 --port 8000 --app-dir Day-29
```

## Key Capabilities
- **Real Workflow Integration**: 5-stage Day-19 LangGraph RAG pipeline (`query_interpretation`, `task_planning`, `tool_retrieval`, `response_validation`, `final_generation`).
- **Fault Injection Engine**: `api_timeout`, `tool_exception`, `malformed_response`, `empty_retrieval`, `transient_failure`, `persistent_failure`.
- **Comparative Execution**: Runs Baseline (safeguards disabled) vs Safeguarded (bounded retries, validation, graceful termination) side-by-side.
- **Observability & Diagnostics**: Interactive workflow graph, node inspector, chronological timeline, sensitive-key redaction, and deterministic root-cause diagnostics.
- **Reproducibility & Evaluation**: SQLite experiment store, replay, JSON/CSV trace export, and a 7-scenario regression suite (`evaluation_results.csv`).

## Tests
```powershell
python -m pytest Day-29/tests -v
```
