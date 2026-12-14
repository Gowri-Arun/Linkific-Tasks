# Key Learning Points

1. Input and output tokens are separate billable dimensions; measure both from provider usage records.
2. Remove redundant context and cap output before changing providers.
3. Stable prompt prefixes make provider caching effective; variable prefixes lower hit rate.
4. Cache writes, TTL, storage, and cache misses belong in total-cost accounting.
5. Batch APIs can reduce cost only when asynchronous completion meets the product SLO.
6. Production latency is end-to-end, not merely model output tokens per second.
7. Retries need timeouts, jitter, and idempotency to avoid duplicate cost and retry storms.
8. Route on validated workload-specific quality, latency, capability, policy, and availability constraints.
9. Vendor benchmarks with different methods are evidence, not a common quality ranking.
10. Cost per correct response requires a comparable accuracy evaluation; otherwise report it as unavailable.
