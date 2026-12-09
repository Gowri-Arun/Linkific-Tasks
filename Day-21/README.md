# Day 21 - Advanced FastAPI and Async Programming

Day 21 wraps **Day 17's actual synchronous `query_documents` logic**. Both RAG endpoints perform the original embedding retrieval, extractive answer generation, citation creation, and SQLite history write. Day 21 sets `DATA_DIR` to a temporary `day21-rag-runtime` directory before importing Day 17, so neither its SQLite database nor Chroma data is modified.

## Setup

```bash
python -m pip install -r requirements.txt
uvicorn main:app --reload
```

Swagger UI is at `http://127.0.0.1:8000/docs`. Startup seeds the isolated runtime with three small factual chunks about Orion and Borealis. The RAG API defaults to Day 17's `extractive` generation mode so the benchmark does not download or execute FLAN-T5.

## API

| Method | Endpoint | Purpose |
| --- | --- | --- |
| POST | `/api/v1/query` | Synchronous Day 17 RAG query. FastAPI executes the blocking handler in its worker pool. |
| POST | `/api/v2/query` | Equivalent Day 17 RAG query. `asyncio.to_thread` keeps embedding, Chroma, and SQLite calls off the event loop. |
| GET | `/api/v2/history` | Reads the isolated Day 17 SQLite query history; optional `session_id`. |
| POST | `/api/v2/query-blocking` | Small `to_thread` example for a generic blocking operation. |
| POST | `/api/v2/reports` | Starts an in-memory background report and returns `202`. |
| GET | `/api/v2/reports/{job_id}` | Returns the report's `queued`, `running`, or `completed` state. |
| GET | `/api/v1/process` | Retained legacy synchronous simulated-I/O example. |
| GET | `/api/v2/process` | Retained legacy async simulated-I/O example. |

Query example:

```json
{
  "question": "When does Orion launch?",
  "session_id": "demo",
  "generation_mode": "extractive"
}
```

`question` is 3-200 characters, `top_k` is 1-10, `relevance_threshold` is 0-1, and the public RAG routes accept only `extractive` generation. Pydantic returns `422` for invalid input. `Settings` is supplied using `Depends(get_settings)`. The timing middleware adds `X-Process-Time-Ms` to every response.

## Implementation Notes

- `run_day17_query` constructs Day 17's original `QueryRequest` then invokes its original `query_documents` function.
- A `threading.Lock` protects Day 17's shared Chroma/model globals and serializes the retrieval/generation/history transaction. This prioritizes correctness for this one-process demo over parallel RAG throughput.
- The v2 endpoint awaits `asyncio.to_thread(run_day17_query, request)`; it remains responsive while the worker waits for the shared RAG lock or runs blocking libraries.
- Report status is intentionally in memory and is lost at restart. It is not a production task queue.

## Benchmark

Run:

```bash
python benchmark.py
```

The script chooses a free local port, starts Uvicorn, and verifies that `/api/v2/runtime` reports the exact spawned process PID before issuing traffic. It sends two warm-up requests to each real endpoint, then measures extractive RAG queries at concurrency 1, 5, and 10 with three trials each. Endpoint order alternates every trial. Each request uses the same Orion question, session id, and `extractive` mode.

`benchmark_results.csv` contains raw data. `real-rag-extractive` rows are the actual benchmark below. `simulated-io-legacy` rows are retained historical measurements from the previous sleep-based implementation and are not used to characterize RAG performance.

### Actual Day 17 RAG Results

Values are means of three trials. Improvement uses mean total execution time: `(sync - async) / sync * 100`.

| Concurrency | Sync avg latency (ms) | Async avg latency (ms) | Sync total (ms) | Async total (ms) | Sync throughput (req/s) | Async throughput (req/s) | Async improvement |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 77.24 | 31.93 | 77.28 | 31.98 | 18.91 | 31.76 | 58.62% |
| 5 | 573.25 | 254.33 | 777.61 | 416.83 | 8.21 | 12.19 | 46.40% |
| 10 | 630.31 | 481.21 | 973.45 | 821.04 | 11.08 | 12.53 | 15.66% |

### Retained Simulated-I/O Results

These old values used `time.sleep` versus `asyncio.sleep`, not Day 17 retrieval, generation, or SQLite work. They remain in the CSV for comparison only. Their three-trial mean async total-time improvements were -19.16% (concurrency 1), -7.05% (10), 28.66% (50), and -82.19% (100).

## Findings and Limitations

- The actual benchmark showed async total-time improvements in this run, but trial variation is substantial. The shared RAG lock deliberately limits concurrency, so these results do not prove that async makes model inference or Chroma faster.
- Actual benchmark work is real local embedding retrieval, Chroma query, extractive answer selection, and SQLite history persistence against seeded temporary data. It is not a benchmark of a production document corpus, remote database, network API, or FLAN-T5 generation.
- A real deployment should use process-safe storage, connection/resource limits, and a task queue. The in-memory job dictionary and one-process lock do not work across multiple Uvicorn workers.
