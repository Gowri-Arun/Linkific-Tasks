# Manual Evaluation: OpenAI and Claude

Use the same model temperature (0 when available), run every question with each prompt variant, and record model ID, date, output, latency if shown, and any token usage. Score text by exact answer after trimming a trailing period and case; score JSON by parsed-object equality. Do not compare this manual result to live results unless prompts and scoring are unchanged.

## Prompts

Original: `You are a precise evaluator. Answer the question exactly. Return only the answer, with no explanation. For structured extraction, return valid JSON containing exactly the requested keys and value types. Question: <QUESTION>`

Compressed: `Return only the exact answer; for extraction return valid JSON with exactly the requested keys and types. Q: <QUESTION>`

## Questions

1. What is the capital of France?
2. What is the chemical formula for water?
3. What is the largest planet in the Solar System?
4. What is 2 to the power of 10?
5. Who wrote Hamlet?
6. Three boxes each contain four balls. Two balls are removed. How many remain?
7. What is the next number: 2, 4, 8, 16, ?
8. All roses are flowers. All flowers need water. Do roses need water? Answer yes or no.
9. What is 15 percent of 80?
10. A train travels 60 km in 1.5 hours. What is its speed in km/h?
11. Extract as JSON with keys customer and priority: Customer=Acme; Priority=high
12. Extract as JSON with keys item and quantity: Item=pen; Quantity=12
13. Extract as JSON with keys city and country: City=Tokyo; Country=Japan
14. Extract as JSON with keys active and user: Active=true; User=Riya
15. Extract as JSON with keys product and price: Product=book; Price=9.99
