# Agentic Research Assistant with Evidence Verification

## Problem statement

Knowledge-work questions often require several source types, arithmetic, and explicit support for each material claim. A single-pass answer can miss subproblems, choose an unsuitable tool, or attach citations that do not support the statement. This proposal defines a bounded research assistant that plans work, executes tool calls adaptively, verifies evidence, and reports uncertainty instead of inventing results.

## Capabilities

- Turn a scoped question into a finite, inspectable research plan.
- Use web search, document retrieval, and a calculator through typed tool calls.
- Keep working memory for the plan, observations, claims, and evidence ledger.
- Track execution state: current step, retries, deadlines, budget, and terminal status.
- Verify claim-to-source support, source quality, corroboration, and citation coverage.
- Generate citations only for retained evidence and request clarification when necessary.
- Stop on completion, an unrecoverable block, exhausted retry budget, tool timeout, or overall deadline.

## Tools and invocation contract

Each tool call is structured JSON validated against an allowlisted schema before execution. Example:

```json
{"tool":"web_search","arguments":{"query":"official 2024 renewable capacity report","max_results":5},"timeout_s":15}
```

| Tool | Purpose | Required controls |
|---|---|---|
| `web_search` | Discover candidate authoritative sources | query length limit, result cap, timeout |
| `document_retrieval` | Fetch and extract a selected document | approved URL/identifier, size cap, timeout |
| `calculator` | Reproducible arithmetic from supplied values | expression-only input, no external side effects |

## Hybrid workflow

1. The request guard checks scope, policy, deadline, and available tool budget.
2. If the topic, jurisdiction, period, output format, or decision criterion is essential and missing, ask a focused human clarification; otherwise proceed.
3. The deliberative Planner decomposes the goal into claims and a bounded sequence of tool actions.
4. The ReAct executor runs one planned step: it reasons over the current state, emits a structured action, records the observation, and selects the next action.
5. Working memory stores compact observations and an evidence ledger. Execution state records attempt counts, deadlines, and plan progress.
6. The verifier checks whether each proposed claim is entailed by its cited source, whether the source is appropriate, and whether independent corroboration is needed.
7. Insufficient evidence causes a bounded retry or re-plan. Tool failures receive at most the configured retry count; a timeout becomes a recorded failure, not an unbounded wait.
8. The termination controller ends on a verified answer, retry exhaustion, timeout, cancellation, or a block requiring the user. The response contains citations and explicit limitations.

## Concrete trace

**Query:** “Compare the 2023 and 2024 annual revenue of Company X from its annual reports and calculate percentage change.”

1. Guardrails identify the entity, years, annual-report-only constraint, and need for a calculation. If “Company X” is ambiguous, the assistant asks which legal entity or ticker is intended.
2. Planner creates three steps: find each annual report, retrieve the reported revenue figures with page locations, then calculate `(2024 - 2023) / 2023 * 100`.
3. ReAct calls `web_search` for each report, then `document_retrieval` only for selected official investor-relations documents. Each observation is saved with URL, page/section, date, and extracted value.
4. ReAct calls `calculator` using the two verified figures. The calculation input and output are retained in the ledger.
5. Verifier confirms that each revenue claim matches the cited report and that the denominator is nonzero. If a PDF extraction is unclear, it retries retrieval once or returns the ambiguity rather than guessing.
6. Citation generator returns the two report citations, the calculation, and any limitation such as currency or reporting-basis differences. No financial results are asserted in this proposal.

## Proposed evaluation targets

These are **proposed acceptance targets, not measured results**. Evaluation requires a held-out, human-annotated task set and timestamped execution logs.

| Metric | Definition | Proposed target |
|---|---|---|
| Citation correctness | Share of sampled citations that directly support their attached claim, judged by reviewers | >= 95% |
| Task completion | Share of in-scope tasks ending with all required deliverables or an explicit justified block | >= 90% |
| Tool selection | Share of tool decisions matching an expert-labeled needed tool or a valid no-tool decision | >= 90% |
| Execution latency | End-to-end p95 for successful standard research tasks, excluding user wait time | <= 60 seconds |

## Scope and non-goals

This is an architecture proposal, not an implementation or benchmark. It does not claim live web access, source truth beyond the verification policy, autonomous high-stakes decisions, or measured performance.
