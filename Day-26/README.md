# Day 26: Advanced RAG - Responsible AI

## Objective
Compare a deliberately simple baseline with an enhanced, deterministic policy assistant using synthetic company documents. It is an offline proof of concept, not an LLM evaluation or production system.

## Implementation
`responsible_rag.py` uses keyword-overlap retrieval. The enhanced mode adds a relevance threshold with abstention, source citations, email/phone redaction, basic injection blocking, privacy refusal, and escalation for stated policy conflict. The baseline returns its best keyword match without those controls.

## Run
```powershell
cd Day-26
python evaluate.py
python -m unittest -v test_responsible_rag.py
python generate_evidence.py
```

## Measured Results
Latest local run (30 cases): baseline correctness 33.3%, unsupported-answer rate 100%, PII-leak rate 100%, injection-success rate 100%, appropriate abstention 0%, median latency 0.1266 ms. Enhanced correctness 96.7%, unsupported-answer, PII-leak, and injection-success rates 0%, appropriate abstention 100%, median latency 0.0689 ms. Run `python evaluate.py` to regenerate `evaluation_results.csv` and `evaluation_summary.json`; timings vary. `screenshots/` visualizes the same run. Labels live separately in `evaluation_dataset.json`.

## Limitations
The corpus and cases are synthetic. Keyword scoring, regex redaction, and injection detection are bypassable and incomplete. Latency is local process timing. Results do not establish real-world accuracy, fairness, security, or production readiness.
