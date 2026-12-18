# Technical Interview Q&A

1. **Why build AgentCrashLab?** Agent tool failures can be silent or inconsistently recovered. The project makes a small set of failures deterministic, inspectable and regression-testable.
2. **How is the system separated?** The frontend only renders API responses. FastAPI validates and coordinates; the Day-28 simulator owns execution semantics; the evaluator owns comparison metrics.
3. **How are failures injected?** A `Scenario` specifies a `FailureType`, failures before success, and a retry bound. The simulator deterministically returns the planned outcome for each attempt.
4. **How is retry bounded?** The loop runs at most `max_retries + 1` attempts. Once the bound is reached it records `workflow_stopped` with `retries_exhausted`.
5. **What is response validation?** A successful evaluation requires a response dictionary whose `status` is `ok`; an apparent success with malformed output is not counted correct.
6. **Why structured logs?** Every event has event name, scenario and attempt plus contextual fields. That supports trace rendering and test assertions without parsing text logs.
7. **How are metrics calculated?** `evaluate.py` runs the same 16 fixtures against v1 and reviewed implementations and computes rates only on applicable recovery/graceful cases.
8. **How is reproducibility achieved?** The simulator has no network calls, timeouts are synthetic, and the scenarios are fixed. This makes tests stable, while limiting realism.
9. **What are current limitations?** It simulates one synchronous tool, keeps history in memory, and has no real provider, persistence, security, cancellation or multi-agent graph.
10. **How would it scale to production?** Add signed scenario storage, asynchronous workers, redacted durable traces, real tool adapters, policy per error/idempotency class, tenancy, rate limits and observability exports.
