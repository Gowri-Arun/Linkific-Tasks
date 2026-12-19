# AgentCrashLab Architecture

## Components (inside `Day-29/`)
- `app.py`: FastAPI server exposing comparative experiment, replay, export, regression evaluation, and legacy Day-28 compatibility endpoints.
- `workflow_engine.py`: Wraps `Day-19/rag_graph.py` (`LocalRetriever`, `CORPUS`, `ABSTENTION`, `_terms`) into 5 observable stages with structured events, node states (`pending`, `running`, `successful`, `failed`, `retrying`, `recovered`, `skipped`), and sensitive-key redaction.
- `fault_injector.py`: Deterministic `FaultInjector` supporting `api_timeout`, `tool_exception`, `malformed_response`, `empty_retrieval`, `transient_failure`, and `persistent_failure`.
- `diagnostics.py`: Deterministic evidence-based diagnostic generator identifying root failure location, propagation, recovery mechanism, final outcome, and recommended mitigation.
- `experiment_store.py`: SQLite persistence (`agentcrashlab.db`) for experiment configs, baseline/safeguarded runs, and diagnostics.
- `regression_suite.py`: 7-scenario regression suite producing `evaluation_results.csv` and separated from historical Day-28 simulator metrics.
- `static/`: Charcoal-and-emerald developer observability UI (`index.html`, `styles.css`, `app.js`).
