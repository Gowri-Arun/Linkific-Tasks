# Presentation Notes (10-15 minutes)

1. **Problem statement (1 min):** Agent workflows often fail at their tool boundary. Silent malformed output and uncontrolled retries make incidents hard to diagnose. The problem here is making controlled failure behavior observable and repeatable.
2. **Proposed solution (1 min):** AgentCrashLab is a local reliability lab. A developer injects a deterministic failure, sees the exact trace, and evaluates the reviewed implementation against a retained baseline.
3. **Product demonstration (2 min):** Open the dashboard, explain the four snapshot metrics, then select simulated timeout, recoverable, one retry, and run it. Point to the status, attempts, duration and trace.
4. **System architecture (1 min):** The dashboard uses small HTTP endpoints. FastAPI validates inputs and directly invokes Day-28 simulator and evaluator functions. No metric is hardcoded into the UI.
5. **Failure simulation and recovery (2 min):** Explain `failures_before_success` and `max_retries + 1` attempts. Then run a persistent tool failure and show `retries_exhausted` rather than a false successful response.
6. **Evaluation methodology (2 min):** The suite has 16 deterministic fixtures per implementation, covering success, recoverable failures, exhausted failures and malformed response. Success requires a valid structured response.
7. **Results (1 min):** Baseline v1 is 25.0% execution correctness, 0.0% recovery and 66.7% graceful handling. Reviewed is 100.0% for all three on this synthetic suite. State the scope clearly.
8. **Challenges, limitations and future work (2 min):** This is a synchronous local tool simulator, not a production agent. Next steps are durable traces, real adapters, cancellation, error-specific policy, redaction and concurrent evaluation.
