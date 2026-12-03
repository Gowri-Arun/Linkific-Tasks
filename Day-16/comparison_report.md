# Day 16 Experiment Report

## Corpus and protocol
- Documents: 8 public official scikit-learn sections, saved with headings, URLs, attribution, and BSD 3-Clause notice.
- Questions: 15 (5 direct, 4 paraphrased, 3 conceptual, 3 unanswerable). References and supporting page evidence were authored independently in `evaluation_questions.csv`.
- Embeddings: `all-MiniLM-L6-v2`, CPU, normalized. Chunks use approximately 15% overlap. Each chunk is token-counted with special-token capacity reserved, so embedding inputs cannot silently truncate.
- Retrieval: top-k=3. FAISS is inner product over normalized vectors; Chroma is cosine distance over identical vectors. Unanswerables are excluded from Hit Rate@3 and MRR.
- Generation: `google/flan-t5-small`, CPU. Evidence is only appended while `truncation=False` tokenization stays inside the model ceiling.

## Measured comparison
|   chunk_size |    chunks |   hit_rate_at_3 |    mrr |   faiss_retrieval_ms |   chroma_retrieval_ms |   same_top3_rate |   answer_token_f1 |   generation_latency_ms |   unanswerable_rejection_accuracy |
|-------------:|----------:|----------------:|-------:|---------------------:|----------------------:|-----------------:|------------------:|------------------------:|----------------------------------:|
|      64.0000 | 2103.0000 |          0.9167 | 0.7083 |               0.3358 |                1.1771 |           0.7500 |            0.0384 |                350.0112 |                            0.0000 |
|     128.0000 | 1042.0000 |          0.9167 | 0.8056 |               0.2147 |                1.6072 |           0.7500 |            0.0697 |                702.0408 |                            0.0000 |
|     256.0000 |  519.0000 |          0.8333 | 0.7500 |               0.1410 |                8.7218 |           0.6667 |            0.0316 |                684.0222 |                            0.0000 |

## Best configuration
128 tokens won by Hit Rate@3, then MRR, then FAISS latency; it created 1042 chunks. Smaller chunks are more focused but enlarge the index. Larger chunks retain context but dilute matches and consume more prompt capacity. All chunk sizes were independently generated and measured; larger evidence windows can increase generation time.

## ChromaDB vs FAISS
Top-3 ordering matched for 72.2% of answerable queries. Mean FAISS query latency was 0.23 ms; Chroma was 3.84 ms in an ephemeral in-process collection.

## Generation failure audit
- Input verification: FLAN tokenizer `model_max_length` and configured ceiling are both 512; every prompt uses `truncation=False` and an assertion before `generate`. Decoding uses deterministic greedy generation (`do_sample=False`, `max_new_tokens=64`) and `skip_special_tokens=True`.
- Token F1 uses lowercased `\w+` token multisets with the standard harmonic mean. The five direct reference answers are concise, evidence-grounded targets; this exact-match-oriented metric does not credit semantically equivalent paraphrases.
- Oracle-context (q01-q05): retrieved-context mean F1 was 0.0642; manually anchored correct-source-window mean F1 was 0.0571. Retrieved had 1 empty output and oracle had 0. The lack of oracle improvement identifies FLAN-T5-small generation/copying behavior as the primary issue for this subset.
- Original benchmark preserved for comparison: the prior 128-token run reported answer F1 0.0697 and generation latency 1073.17 ms. This audit does not replace those benchmark results.

## ChromaDB--FAISS agreement denominator
`same_top3_rate` is calculated separately for each chunk size over its 12 answerable questions: 9/12 (64), 9/12 (128), and 8/12 (256). The reported 72.2% is their unweighted mean, equivalently 26/36 ordered top-3 comparisons, not a single-question denominator.

## Observed failures
- Unanswerable questions not rejected: q13, q14, q15.
- FLAN-T5-small can give incomplete answers despite relevant evidence; token-level F1 is reported without manual correction.
- Page-level collection can retrieve adjacent sections rather than an exact subsection.
