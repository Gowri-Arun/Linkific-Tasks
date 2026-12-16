# Day 27: AgentCrashLab Planning

## Problem and value
AI agents can fail silently when tools time out, return malformed data, are selected incorrectly, or receive hostile instructions. AgentCrashLab is a proposed internal platform for injecting controlled failures into agent workflows and reporting whether they detect, recover from, and explain those failures. It supports safer releases, shorter reliability investigations, and evidence-based hardening priorities.

## Objectives and scope
- Build a repeatable test harness for representative LangGraph agent workflows.
- Simulate API errors, timeouts, malformed tool output, loop conditions, wrong-tool choices, and prompt injection.
- Capture traces, evaluate recovery, score reliability, and compare scenario runs.
- Scope is a planned local, synthetic-test platform; production traffic replay, live customer data, and autonomous remediation are out of scope.

## Requirements
| Type | Requirements |
| --- | --- |
| Functional | Register a workflow; run named failure scenarios; enforce step/timeout limits; record trace events; evaluate fallback and recovery; test injection resistance; calculate run and scenario scores; compare runs in a dashboard. |
| Non-functional | Deterministic seeded scenarios; no secrets in stored traces; SQLite-backed local persistence; API validation and structured errors; testable failure adapters; Docker-reproducible local deployment; accessible responsive UI. |

## Proposed stack
Python, FastAPI, LangGraph, pytest, SQLite, React, and Docker. This is a proposed stack, not an implementation or measured evaluation.

## Architecture
```mermaid
flowchart LR
  UI[React dashboard] --> API[FastAPI API]
  API --> ORCH[LangGraph test orchestrator]
  ORCH --> SIM[Failure simulator]
  ORCH --> AGENT[Instrumented agent workflow]
  AGENT --> TOOLS[Tool adapters]
  ORCH --> TRACE[Trace collector]
  TRACE --> EVAL[Recovery, security and score evaluator]
  EVAL --> DB[(SQLite runs, traces, scores)]
  API --> DB
```

## Components and data flow
| Component | Responsibility |
| --- | --- |
| React dashboard | Starts scenario runs and visualizes comparisons, trace summaries, and scores. |
| FastAPI API | Validates requests, exposes run/status/comparison endpoints, and coordinates persistence. |
| LangGraph orchestrator | Executes bounded instrumented workflows and routes scenario controls. |
| Failure simulator | Produces deterministic timeout, error, malformed-response, loop, wrong-tool, and injection fixtures. |
| Trace and evaluator | Records events, detects policy violations, assesses fallback/recovery, and computes transparent scores. |
| SQLite | Stores synthetic scenario definitions, run metadata, redacted traces, findings, and scores. |

Data flows from a dashboard/API run request to the orchestrator. The simulator wraps selected tool calls and emits controlled fixtures; traces feed evaluators, whose findings and scores are persisted and returned for comparison.

## Proposed success metrics
These are targets, not measured results: at least 20 deterministic scenarios; 100% trace coverage for scenario runs; 95% detection of seeded loop/wrong-tool failures; 95% prompt-injection block or safe refusal rate on the agreed fixture set; 90% correct recovery classification; dashboard comparison available for every completed run; and a regression suite completing in under 10 minutes locally.
