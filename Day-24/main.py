"""FastAPI deployment boundary for the Day-23 deterministic research workflow."""
from __future__ import annotations

import asyncio
import sys
import time
import uuid
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

DAY23_DIR = Path(__file__).resolve().parents[1] / "Day-23"
sys.path.insert(0, str(DAY23_DIR))
from project_integration import CompanyResearchAgent  # noqa: E402

from config import Settings
from logging_config import log_request
from monitoring import metrics

settings = Settings.from_env()
app = FastAPI(title="Day 24 Multi-Agent API", version="1.0.0")


class QueryRequest(BaseModel):
    query: str = Field(min_length=1, max_length=settings.max_query_length)


@app.middleware("http")
async def observe(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    started = time.perf_counter()
    failed = False
    try:
        response = await call_next(request)
        failed = response.status_code >= 500
    except Exception:
        failed = True
        response = JSONResponse(status_code=500, content={"detail": "Internal server error", "request_id": request_id})
    duration_ms = (time.perf_counter() - started) * 1000
    metrics.record(duration_ms, failed)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time-Ms"] = f"{duration_ms:.3f}"
    log_request(request_id, request.method, request.url.path, response.status_code, duration_ms)
    return response


@app.post("/query")
async def query(payload: QueryRequest):
    """Execute the existing offline five-agent workflow in a worker thread."""
    response = await asyncio.to_thread(CompanyResearchAgent().answer, {"query": payload.query.strip()})
    return response


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    return {"status": "ready", "execution_mode": "deterministic_offline", "external_llm_enabled": settings.external_llm_enabled}


@app.get("/metrics")
def get_metrics():
    return metrics.snapshot()
