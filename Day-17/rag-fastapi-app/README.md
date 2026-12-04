# Document RAG API

A persistent, local FastAPI RAG service for PDF, DOCX, and UTF-8 TXT documents. It validates uploads, detects duplicates, stores metadata/history in SQLite, and stores normalized `all-MiniLM-L6-v2` embeddings in ChromaDB.

## Architecture
```mermaid
flowchart LR
  U[Swagger or Postman] --> A[FastAPI]
  A --> V[Validate/extract/chunk]
  V --> C[Chroma vectors]
  V --> S[SQLite metadata/history]
  A --> R[Retrieve + grounded answer]
  R --> U
```

`main.py` implements the API, validation, SQLite records, history, and SSE. `rag.py` extracts each supported format, token-chunks text, embeds it, queries Chroma, and produces either Day 16's FLAN-T5 grounded answer or an evidence-only extractive baseline.

## Run
```bash
cd Day-17/rag-fastapi-app
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```
Open `http://127.0.0.1:8000/docs`; ReDoc and OpenAPI are at `/redoc` and `/openapi.json`. Copy `.env.example` to `.env` to configure local paths, size limits, relevance threshold, and generation mode. The default `extractive` mode deliberately quotes retrieved evidence; send `"generation_mode":"flan-t5-small"` to use Day 16's local `google/flan-t5-small` model.

## Workflows
Ingestion: validate extension/size/content -> SHA-256 duplicate check -> extract -> 64/128/256-token chunks with 15% overlap -> normalized embeddings -> Chroma and SQLite write; failed writes remove added vectors.

Query: embed question -> cosine retrieval -> threshold filter -> grounded answer or abstention -> citations and latency -> SQLite session history. Every response identifies `generation_mode`. With `stream: true`, FLAN mode emits actual `token` events from `TextIteratorStreamer`, followed by `done`; extractive mode has no token generator and accurately emits one completed `answer` event then `done`.

| Endpoint | Purpose |
|---|---|
| `POST /upload` | Ingest document; `chunk_size` defaults to 128 |
| `POST /query` | Answer with citations, latency, optional SSE |
| `GET /documents` | List indexed metadata |
| `DELETE /document/{id}` | Delete vectors and metadata |
| `GET /history` | List history, optionally by `session_id` |

Example query: `{"question":"When does Orion launch?","session_id":"demo"}`. It returns the answer, `abstained`, source document/chunk/page/excerpt/relevance, and retrieval/generation/total milliseconds.

## Why 128 tokens
Day 16 measured chunk sizes 64/128/256. At 128, hit@3 was 0.917, MRR was the best at 0.806, and answer F1 was the best at 0.070; it is therefore the default. Use 64 for precise short passages or 256 for broader context.

## Testing and Postman
Run `python -m pytest -q`. Tests use real cached `all-MiniLM-L6-v2` embeddings and cover all formats, citations, rejection, duplicates, invalid/empty files, session isolation, SSE, deletion, and persistent data. Import `postman_collection.json`, set `base_url`, and use Postman's file picker to select the three local files under `sample_documents`; the TXT upload captures `document_id`. The collection structure was JSON-validated, not manually run in Postman.

`evaluation_results.csv` records an actual 15-question comparison per mode: 10 supported questions (including paraphrases and one multi-document question) and 5 unsupported questions. Extractive achieved supported answer correctness 70% (7/10), citation correctness 100% (10/10), abstention 100% (5/5), and 33.96 ms median total latency. FLAN-T5 achieved 80% (8/10), 100% (10/10), 100% (5/5), and 212.75 ms respectively. A supported answer is correct only when it contains every expected fact; citation correctness verifies every expected fact appears in a returned excerpt, which is a direct prefix of the retrieved Chroma chunk.

## Three-minute demo
1. Start Uvicorn and open `/docs`.
2. Upload `sample.txt`, `sample.pdf`, and `sample.docx`.
3. Ask `When does Orion launch?` with `generation_mode: flan-t5-small`; expect 15 October 2026 plus a citation, mode, and latency.
4. Ask `Who manages Orion?` with `session_id: demo`, then inspect `/history?session_id=demo`.
5. Ask `What is the capital of France?` with threshold `0.9`; expect abstention.
6. Delete the Orion document, repeat its question at `0.9`, and observe it is no longer supported.
7. Repeat the launch question with `stream: true` and FLAN mode to show token events, then show the Postman collection and CSV.

## Limitations
Scanned PDFs without a text layer need OCR, retrieval quality depends on the local embedding model and threshold, and FLAN-T5 is materially slower than the extractive baseline and missed two synthetic supported questions. No authentication, tenant isolation, or background ingestion is included.
