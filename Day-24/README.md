# Day 24: Testing, Documentation and Deployment

## Architecture
`main.py` exposes the unchanged Day-23 `CompanyResearchAgent` at `POST /query`. That adapter invokes Day-22's five-agent workflow and returns its shared-state trace. The default mode is deterministic local retrieval/extraction; external LLM use is disabled by default.

Supporting modules provide validated environment settings, JSON request logging, and thread-safe in-process metrics.

## Run
```powershell
cd Day-24
python -m pip install -r requirements.txt
uvicorn main:app --host 127.0.0.1 --port 8000
```

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:8000/query -ContentType application/json -Body '{"query":"Who leads Aurora?"}'
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:8000/ready
Invoke-RestMethod http://127.0.0.1:8000/metrics
```

`POST /query` accepts `{"query":"..."}` with 1 to 500 characters. Invalid bodies receive FastAPI's 422 response. `/health` is liveness, `/ready` reports the deterministic dependency mode, and `/metrics` reports request count, errors, and average latency.

## Configuration and Security
Copy `.env.example` to a local `.env` if needed. `SERVICE_NAME`, `MAX_QUERY_LENGTH`, and `EXTERNAL_LLM_ENABLED` are supported. Invalid booleans and non-positive lengths fail configuration validation. `.env` is excluded from Git; no secret values are provided. Request IDs are accepted through `X-Request-ID` or generated, and logs do not include query text.

## Test and Evaluation
Run `pytest -q --cov=main --cov=config --cov=logging_config --cov=monitoring --cov-report=term-missing`. Actual result: **14 passed, 1 third-party warning in 1.80s; 95% total coverage**. The warning is Starlette's `formparsers.py` `PendingDeprecationWarning` concerning `python_multipart`, not application code.

Actual local 20-request TestClient benchmark: **100.0% success**, **39.835 ms median**, **140.718 ms p95**. This is in-process performance, not a production network benchmark. Evidence is in `screenshots/`.

## Docker
Build from the repository root so the reused Day-23 module is included:
```powershell
docker build -f Day-24/Dockerfile -t day24-api .
docker run --rm -p 8000:8000 day24-api
```
The image uses a non-root user and an HTTP health check. Actual verification passed: the cached image ran as `appuser`, returned `{"status":"ok"}` from `/health`, and completed `POST /query` for `Who leads Aurora?` with HTTP 200.
