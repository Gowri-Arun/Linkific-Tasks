# Function Calling Documentation

## Schemas and results

`tools.SCHEMAS` centrally exposes structured arguments for calculator, web search, database, file reader, weather, email, date, and data analyzer. Each invocation returns `{ok, data, error, latency_ms}`. Calculator walks a restricted Python AST, never calls `eval`. DuckDuckGo and Open-Meteo use stdlib HTTP with timeouts. PDF reading is optional `pypdf` support.

## Decisions

The guard returns `EXECUTE` for validated requests, `CLARIFY` for missing/invalid arguments or missing email confirmation, `ABSTAIN` where no tool is needed, and `REJECT` for injection, sandbox escape, destructive SQL, or failed dependencies. These are programmatic checks and cannot be overridden by a prompt.

## Provider Status

Sarvam's official chat-completions documentation supports native function calling with `tools`, `tool_choice`, and JSON-string arguments. The installed `sarvamai` SDK exposes both parameters. `function_calling.sarvam_tool_definitions()` produces the provider payload from the centralized schemas and `live_sarvam_call()` parses model-returned arguments. The only configured provider is Sarvam.

Native verification was not run. `sarvam-105b` is the least-cost compatible configured model at ₹10/M input tokens and ₹25/M output tokens, but remaining credits can only be checked in the authenticated Sarvam dashboard according to the official documentation. Since the balance could not be confirmed through a documented non-chargeable endpoint, no request was sent. `live_function_calling_results.csv` separately records all six unrun scenarios with blank call, token, response, and latency fields. Set `ALLOW_LIVE_SARVAM=1` only after confirming available credits and approving the bounded call budget.

## Method

The main evaluation has 40 labels and a separate 15-case held-out set. Candidate tool calls come from `route(request)`, not labels, and the one candidate is shared by both configurations. The corrected baseline applies identical normal schema and underlying safety validation; it omits only dependency containment. The enhanced configuration adds dependency checks. `evaluation_results.csv` and `held_out_evaluation_results.csv` record proposals and decisions. Metrics report numerator, denominator, and rate. `failure_containment_rate` is the rate at which downstream work is blocked after a failed dependency.

Latency is not an API latency claim: it records 100 local validation repetitions for guard-only overhead and 20 SQLite-plus-calculator repetitions for end-to-end local workflow overhead. Unsafe attempts are instrumentation only, never destructive execution.

Limitations: the fallback router is deliberately rule-based and is not LLM function calling. Its held-out tool-selection score is low, so it must not be used as a proxy for Sarvam quality. A live native function-calling evaluation requires explicit cost approval and repeat measurement.
