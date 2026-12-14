# Gemini Incorrect-Response Analysis

## Evidence boundary

`live_evaluation_results.csv` intentionally stores metrics and exact-match scores, not model text. Therefore a failed exact match cannot be retrospectively classified as a reasoning mistake, omitted instruction, or formatting-only failure. No such cause is asserted here.

## Naive compression on matched successes

The matched successful IDs are `factual_1` through `factual_5` and `reasoning_1` through `reasoning_3`. Original was correct on 8/8. Naive compression was correct on 3/8: `factual_5`, `reasoning_2`, and `reasoning_3`.

- `factual_1` through `factual_4` failed exact match. They are factual tasks, so they are not reasoning-task failures; without retained text they could be incorrect content, extra formatting, or instruction-following failures.
- `reasoning_1` failed exact match. It could be a reasoning error, extra formatting, or instruction-following failure; the evidence cannot distinguish them.
- No structured-extraction item was successful in both original and naive requests, so paired JSON-format analysis is unavailable.

## Constraint-preserving compression

The improved prompt retains all original output constraints: answer only, no explanation, valid JSON for extraction, exactly requested keys, and value types. Five sequential factual calls completed: 1/5 exact matches. The four failures are labelled `incorrect_output_not_retained`; they are not evidence that compression itself caused a specific error category. This implementation is measured but does not demonstrate improvement.
