# Day 25: AI Trends and Cost Optimization

## Run

```powershell
cd Day-25
python generate_results.py
pytest -q
```

`matplotlib` is the only chart dependency. `tiktoken` is optional: if absent, prompt tokens are explicitly labelled as a 1.3-tokens-per-whitespace-word estimate. No API calls, API keys, caches, or live benchmarks are used.

## Methodology and results

Prices are published USD per million text tokens from official provider pages, accessed 2026-12-14. The representative economical models are `gpt-5.4-mini`, `claude-haiku-5-5`, `gemini-3.5-flash-lite`, and `openai/gpt-oss-20b` on Groq. `provider_comparison.csv` contains source URLs, model IDs, status labels, benchmark names, and methodology. The Groq documentation publishes 1,000 output tokens/second for GPT-OSS 20B; it is not an end-to-end latency benchmark. It also publishes MMLU, SWE-Bench Verified, AIME 2025-with-tools, and MMMLU results for that model. They are not comparable with a common cross-provider evaluation and are never used as router accuracy. The other selected-model rows have no numeric reproducible speed or accuracy value recorded here.

The calculator computes `(input_tokens * input_rate + output_tokens * output_rate) / 1,000,000`. The router selects the lowest-cost candidate that has all requested known constraints. Because no compatible cross-provider accuracy benchmark was found, accuracy and cost-per-correct are deliberately unavailable and the trade-off image is a pricing chart.

`optimization_results.csv` has 10 synthetic token workloads. It compares an original prompt with a compressed form and projects per-request plus 1K, 10K, and 100K-request costs using the selected model's published list price. The compressed prompt preserves all stated task requirements: summarize the customer issue, identify root cause, and propose two safe next actions with concise rationale. It does not demonstrate that answer quality is preserved. Savings are projections, not experimentally verified savings or quality results.

## Live evaluation

`live_evaluation.py` discovers models and uses at most 30 requests per provider (15 deterministic questions x two prompt variants), two concurrent workers, 25-second request timeouts, and no retry after a rate limit. It stores no prompt outputs or secrets. `credential_status.csv` contains booleans only. `live_evaluation_results.csv` is request-level live evidence; `live_evaluation_summary.csv` contains live metrics. Gemini selected the matching `gemini-3.5-flash-lite`; its discovery endpoint does not expose free-tier entitlement, and requests stopped when HTTP 429 appeared. A Groq credential was present but its official model-discovery endpoint returned HTTP 403, so no Groq inference or alternative model was attempted. Actual provider usage fields are used when returned; costs remain official-list-price projections.

The recorded Gemini run has 9 successful responses out of 15 for each variant (60% success rate); the remaining calls returned HTTP 429. On successful responses, original prompts had 100% exact-match accuracy, 459 input tokens, 18 output tokens, 1,054 ms median latency, 3,599 ms p95 latency, and $0.00018270 projected cost. Compressed prompts had 44.44% exact-match accuracy, 303 input tokens, 78 output tokens, 1,234 ms median latency, 2,577 ms p95 latency, and $0.00028590 projected cost. Therefore observed input tokens fell 33.99%, but output growth made projected cost increase 56.49%; this small, rate-limited run does not validate compression as a saving or a quality-preserving change. Groq's credential was present but model discovery returned HTTP 403, so its live metrics are unavailable.

`paired_evaluation_analysis.csv` restricts the comparison to the eight IDs that succeeded for both original and naive prompts. Original: 8/8 (100%), 409 input tokens, 16 output tokens, and $0.00016270 projected cost. Naive compression: 3/8 (37.5%), 265 input tokens, 53 output tokens, and $0.00021200 projected cost. `constraint_preserving_evaluation.csv` is separate rather than paired: it used five sequential factual calls with a shorter prompt that retains every output constraint, yielded 1/5 exact matches, 176 input tokens, 31 output tokens, and $0.00013030 projected cost. It is measured but does not demonstrate an improvement. See `incorrect_response_analysis.md` for why the discarded model text prevents assigning the failures to reasoning, instruction, or formatting causes.

## Production recommendations

Measure provider-reported tokens and cache hit rate. Cache stable prompt prefixes, use retrieval and output caps, batch noninteractive work, and enforce per-request budgets. Monitor p95/p99 time-to-first-token, completion time, error rate, retries, queue depth, quality, and spend. Use idempotency, bounded backoff, circuit breakers, and observable fallbacks.

## Sources and limitations

- Anthropic, [Claude Haiku 5.5](https://www.anthropic.com/claude/haiku), October 7, 2026.
- OpenAI, [API pricing](https://platform.openai.com/docs/pricing), accessed 2026-12-14.
- Anthropic, [Claude API pricing](https://platform.claude.com/docs/en/about-claude/pricing), accessed 2026-12-14.
- Google, [Gemini Developer API pricing](https://ai.google.dev/gemini-api/docs/pricing), accessed 2026-12-14.
- Groq, [Supported models](https://console.groq.com/docs/models), accessed 2026-12-14.
- Groq, [GPT-OSS 20B model page](https://console.groq.com/docs/model/openai/gpt-oss-20b), accessed 2026-12-14.

Prices and availability change. The sources must be rechecked before purchasing. The model families, tokenizers, regions, service tiers, context limits, and capabilities are not equivalent. No credentials were inspected or used, no live request was run, and no accuracy claim is inferred from price or throughput.
