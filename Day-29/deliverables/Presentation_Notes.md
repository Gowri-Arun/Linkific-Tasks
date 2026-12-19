# AgentCrashLab — Presentation Notes

**Presenter:** Gowri Arun  
**Target Audience:** AI/ML Internship Mentors & Technical Reviewers  
**Format:** 8-Slide Widescreen (16:9) — Supports 3–4 min condensed pitch or 10–15 min technical deep dive.

---

## Slide 1 — Title
- **Condensed (15s):** Introduce **AgentCrashLab**, an AI Workflow Reliability & Failure Analysis Platform built around three principles: **Recover, Contain, Observe**.
- **Deep Dive:** Mention that it is the Day-29 capstone integrating the Day-19 lexical `LocalRetriever` and extractive grounding into a comparative reliability harness.

## Slide 2 — Problem & Solution
- **Condensed (30s):** Multi-step AI workflows fail silently or crash on transient tool errors, malformed payloads, and persistent outages. AgentCrashLab addresses this with deterministic fault injection, side-by-side Baseline vs. Safeguarded execution, and full-stack observability.
- **Deep Dive:** Highlight the distinction between *transient* faults (recoverable via retry) and *persistent* outages (requiring bounded containment).

## Slide 3 — System Architecture
- **Condensed (30s):** Walk through the flow: **Frontend (HTML/CSS/JS) → FastAPI → Comparative Workflow Engine → Diagnostics → SQLite**. Show the 5 workflow stages (`query_interpretation`, `task_planning`, `tool_retrieval`, `response_validation`, `final_generation`).
- **Deep Dive:** Clarify that `workflow_engine.py` reuses the Day-19 lexical `LocalRetriever` and extractive grounding rather than invoking a live LangGraph graph.

## Slide 4 — Mission Control
- **Condensed (30s):** Show the live dashboard: configure fault type, target stage, and `max_retries`, then run Baseline and Safeguarded side-by-side and inspect any node.
- **Deep Dive:** Point out that sensitive keys (`api_key`, `token`, `secret`, `password`, `authorization`) are automatically redacted before logging or display.

## Slide 5 — Failure Recovery & Containment
- **Condensed (30s):** Contrast the three scenarios:
  1. **API Timeout:** Baseline fails; Safeguarded recovers in 1 retry.
  2. **Invalid Response:** Baseline propagates invalid output; Safeguarded rejects it at `response_validation` and retries.
  3. **Service Outage:** Safeguarded exhausts its bounded retry budget and terminates gracefully.

## Slide 6 — Evaluation & Results
- **Condensed (30s):** Present the 7-scenario controlled regression suite (14 executions):
  - Execution correctness: **71.4% → 100%**
  - Recovery success: **0% → 100%**
  - Graceful failure handling: **0% → 100%**
  - Output validity: **28.6% → 71.4%**
- **Deep Dive:** Explain that output validity is intentionally 71.4% (5/7) because 2 outage scenarios terminate safely rather than emit ungrounded answers, with an average overhead of **1.0 retry per safeguarded run**.

## Slide 7 — Observability & Experiment Management
- **Condensed (25s):** Show the Traces UI: node-level inspection, deterministic root-cause diagnostics, chronological event timelines, SQLite persistence, experiment replay, and JSON/CSV exports.

## Slide 8 — Limitations, Future Scope & Conclusion
- **Condensed (30s):** Acknowledge current boundaries (deterministic local simulation, small lexical corpus, basic validation) and next steps (live agent frameworks, HTTP fault proxies, exponential backoff + circuit breakers, OpenTelemetry). Conclude with **Recovery, Failure Containment, and Observability**.
