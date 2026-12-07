# Day 19: LangGraph Fundamentals

This CPU-only demonstration builds a self-correcting RAG workflow using `langgraph.graph.StateGraph` and `MemorySaver`. It deliberately uses a deterministic lexical retriever and evidence-only extractive generation fallback, rather than downloading a model. Day 17's extractive, grounded-generation approach informed that choice.

## Run

```powershell
cd Day-19
python evaluate.py
python -m pytest -q
```

`langgraph` is the only non-standard runtime dependency. `evaluate.py` regenerates both `evaluation_results.csv` and the compiled-graph Mermaid source.

`python model_demo.py` separately exercises cached, offline-only Day 17 backends: `all-MiniLM-L6-v2` retrieval and `google/flan-t5-small` generation with `local_files_only=True`. Results report both active modes. Reproducible evaluation remains `lexical-deterministic` plus `extractive`.

## Architecture

`prepare -> retrieve -> evaluate` routes conditionally to `generate`, `rewrite`, or `abstain`. `rewrite -> retrieve` is bounded to two retries, allowing three total retrieval attempts. Both terminal paths run `remember`, which checkpoint-saves a turn under LangGraph's `thread_id`. See `workflow_diagram.mmd` for Mermaid emitted by `compiled_graph.get_graph().draw_mermaid()`.

Lexical relevance is `|normalized_query_terms intersect normalized_document_terms|`; it returns the top two positive-score documents. Semantic mode uses normalized MiniLM vectors: `q dot d` (cosine similarity), top two results, threshold `>= 0.20`. Evidence passes when `|query_terms intersect evidence_terms| / max(1, |query_terms|) >= 0.70`. Retries append `launch` only for a `date` query lacking `launch`; follow-ups append the previous thread question. `prepare` resets attempts, retries, documents, and error on each turn. `MemorySaver` append-reduces turns and isolates them by `thread_id`.

## Measured Results

The recorded 12-case comparison uses identical `LocalRetriever` and extractive generator backends for both workflows.

| Workflow | Correctness | Failure recovery | Abstention accuracy | Median latency |
|---|---:|---:|---:|---:|
| Linear RAG | 58.3% | 0.0% | 58.3% | 0.014 ms |
| Conditional LangGraph RAG | 100.0% | 100.0% | 100.0% | 16.740 ms |

Memory isolation was independently verified: context written under `alice` did not answer an ambiguous follow-up under `bob`.

## Files

- `rag_graph.py`: typed state, graph nodes, exception handling, checkpointing, and Mermaid export.
- `evaluate.py`: 12 labelled cases and measured comparison.
- `test_rag_graph.py`: focused retry and isolation tests.
- `langgraph_workflow.ipynb`: executed walkthrough.
- `workflow_analysis.md` and `error_handling.md`: experiment interpretation and operational behavior.

## Limitations

The corpus is intentionally tiny and lexical, so results demonstrate orchestration rather than semantic retrieval quality. The generator is labelled deterministic fallback, not an LLM. `MemorySaver` is process-local; use a durable LangGraph checkpointer for production.
