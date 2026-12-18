# Architecture

## Implemented system

```text
Dashboard (HTML/CSS/JS)
        |
        v
FastAPI endpoints + Pydantic request validation
        |
        +--> Day-28 FailureSimulator --> ExecutionResult + structured events
        |
        +--> Day-28 evaluator --> v1/reviewed scenario rows + metrics
```

| Component | Responsibility | Status |
| --- | --- | --- |
| Browser dashboard | Scenario controls, results, trace and evaluation views | Implemented |
| FastAPI API | Validation, response shaping, CSV/JSON downloads | Implemented |
| `FailureSimulator` | Deterministic tool outcomes, retry boundary, event records | Implemented in Day-28 |
| `evaluate.py` | Runs 16 fixtures against baseline and reviewed implementations | Implemented in Day-28 |
| In-memory history | Keeps the last eight dashboard runs in one process | Implemented |
| Trace database and auth | Durable multi-user history and access control | Proposed |

## Execution flow

1. The dashboard posts a scenario name, failure type, recovery choice, and retry count.
2. FastAPI validates the bounded input and maps it to the Day-28 `Scenario` contract.
3. The simulator emits `workflow_started`, tool calls, detected failures, scheduled retries, and a completion or safe stop event.
4. The API measures local function duration and returns the actual result and logs.
5. The client draws the returned events, without inventing intermediary trace events.

## Design decisions

- Reused Day-28 directly rather than reimplementing reliability behavior to keep the demo evidence honest.
- Kept storage out of scope to preserve a single-command local demo and avoid implying operational capabilities that do not exist.
- Used deterministic fixtures for reproducibility. This makes regression comparison useful, but does not model network timing, provider behavior, or an agent graph.
- Retry policy is intentionally uniform and bounded at the simulator level; production policy should depend on idempotency, error class, budgets, and cancellation.
