# AgentCrashLab

AgentCrashLab is a local reliability demo for a bounded AI-agent tool workflow. It wraps the actual Day-28 deterministic failure simulator in an interactive FastAPI dashboard; it is not a claim about production agent reliability.

## Start

From this directory run:

```powershell
python -m uvicorn app:app --reload --port 8000
```

Open `http://127.0.0.1:8000`. The only runtime dependencies are FastAPI and Uvicorn, already available in the workspace.

## Features

- Inject normal, timeout, tool-failure, and invalid-response cases.
- Choose recoverable versus persistent fixtures and a 0-5 retry bound.
- Inspect actual structured logs, event timeline, status, attempts, and measured local duration.
- Run the 16-scenario Day-28 evaluator and compare baseline v1 with reviewed code.
- Filter results and download fresh JSON or CSV output.
- Responsive, dependency-free dark developer interface.

## Architecture

Browser dashboard -> FastAPI validation/API -> Day-28 `FailureSimulator` -> structured logs. The evaluation endpoint calls Day-28 `evaluate_implementations()` and `metrics()` directly; no values are copied into the application. See [architecture.md](architecture.md).

## Verified controlled evaluation

The evaluator runs 16 deterministic scenarios against each implementation (32 rows total):

| Implementation | Execution correctness | Recovery | Graceful failure handling |
| --- | ---: | ---: | ---: |
| Baseline v1 | 25.0% | 0.0% | 66.7% |
| Reviewed Day-28 | 100.0% | 100.0% | 100.0% |

Correctness requires a valid structured response for successful runs. These are synthetic fixture outcomes, not real-world availability, latency, or production reliability measurements.

## Test

```powershell
python -m pytest tests -q
```

## Limitations

- One synchronous, synthetic tool call only; timeout is an immediate fixture.
- Runs and traces live only in process memory.
- No authentication, persistence, cancellation, concurrency controls, real model, or external tool integration.
- The baseline comparison intentionally preserves Day-28 v1 behavior for evaluation.
