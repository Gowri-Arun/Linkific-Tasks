# Workflow Analysis

## Failure Scenario

The `transient-failure` case asks who manages Orion while the retriever is configured to raise once. Linear RAG catches the error and immediately abstains. The LangGraph workflow catches the same error, evaluates it as insufficient evidence, rewrites, and retries. Its second retrieval succeeds and the generator returns `Maya Chen manages Project Orion.`

Successful recovery trace:

```text
prepare
retrieve_error:1
evaluate:fail
rewrite
retrieve:2
evaluate:pass
generate
remember
```

## Comparison

`evaluation_results.csv` contains actual measurements for 12 labelled cases per workflow. Conditional LangGraph RAG reached 100.0% answer correctness, 100.0% transient-failure recovery, and 100.0% abstention accuracy. Linear RAG recorded 58.3%, 0.0%, and 58.3% respectively. The graph adds orchestration overhead: recorded median latency was 16.740 ms versus 0.014 ms for linear RAG.

The retry-exhaustion case injects three failures. The graph performs exactly three retrieval attempts, then abstains after its two permitted rewrites. Conversational context is checkpointed per `thread_id`; the independent memory-isolation check returned an abstention for Bob despite Alice's prior Orion turn.

## Limitations

Results are deterministic and corpus-specific. Lexical scoring and small hand-coded term normalization are not substitutes for embeddings, a semantic grader, or a production LLM. The in-memory checkpointer does not survive process restarts. Evaluation latency is dominated by local Python/LangGraph overhead and should not be generalized to remote-model deployments.

## Evaluation Independence

Expected answers exist only in `evaluate.py`; graph nodes do not inspect case IDs or expected answers. There is transparent wording overlap: the labelled follow-up uses `date`, covered by the `date -> launch` rewrite/coverage normalization, and the support case uses `hours -> open`. These are general vocabulary rules, not case branches, but make this synthetic benchmark unsuitable as an unbiased model-quality claim.
