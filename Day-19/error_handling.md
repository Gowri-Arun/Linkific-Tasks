# Error Handling

- `retrieve` catches every retriever exception, records the error in typed state, and yields no documents. The graph routes this through evidence evaluation instead of crashing.
- `generate` also catches exceptions and turns them into the explicit abstention response.
- Evidence evaluation rejects empty evidence, insufficient concept coverage, and stateless pronoun questions. It therefore avoids treating a partial lexical hit as support.
- The route function permits at most two rewrites (`retries < 2`), so each request has no more than three retrieval attempts.
- `MemorySaver` is compiled into the graph and all calls provide `configurable.thread_id`; checkpoint keys isolate independent conversations.
- The deterministic retriever and generator are intentional fallbacks. They make tests reproducible and avoid downloading local models, but they should be replaced by validated embedding and generation services in production.
