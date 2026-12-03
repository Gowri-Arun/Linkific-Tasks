# Day 16: scikit-learn Documentation RAG

CPU-compatible, documentation-grounded RAG experiment using public official scikit-learn pages. Run `jupyter nbconvert --to notebook --execute --inplace rag_pipeline.ipynb` from this directory to recollect the documents, run all three chunk experiments, and regenerate the CSVs, charts, and report.

The notebook uses `all-MiniLM-L6-v2`, normalized vectors, Chroma cosine search, FAISS inner-product search, and `google/flan-t5-small`. It checks token lengths before embedding and generation rather than passing truncation options. Collected documentation preserves source attribution and the BSD 3-Clause license notice.
