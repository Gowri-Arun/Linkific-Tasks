import asyncio
import importlib.util
import os
import shutil
import sys
import tempfile
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from threading import Lock

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Request
from pydantic import BaseModel, Field


DAY17_DIR = Path(__file__).resolve().parents[1] / "Day-17" / "rag-fastapi-app"
RUNTIME_DIR = Path(tempfile.gettempdir()) / "day21-rag-runtime"
os.environ["DATA_DIR"] = str(RUNTIME_DIR)
os.environ["GENERATION_MODEL"] = "extractive"
sys.path.insert(0, str(DAY17_DIR))

# Load Day 17 under a distinct module name. Its query function and RAG helpers
# are used unchanged, while DATA_DIR above keeps all writes out of Day 17.
spec = importlib.util.spec_from_file_location("day17_app", DAY17_DIR / "main.py")
if spec is None or spec.loader is None:
    raise RuntimeError("Could not load the Day 17 application.")
day17_app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(day17_app)
import rag  # noqa: E402  # Imported from DAY17_DIR after DATA_DIR is isolated.

rag_lock = Lock()


def prepare_isolated_rag() -> None:
    """Create a fresh, self-contained Day 17 database and vector collection."""
    with rag_lock:
        shutil.rmtree(RUNTIME_DIR, ignore_errors=True)
        RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
        rag._collection = None
        day17_app.setup_database()
        document_id = "day21-demo-document"
        chunks = [
            {"text": "The Orion project launches on 15 October 2026. Maya Chen manages the Orion project.", "page_number": None},
            {"text": "Orion has a budget of 2.4 million dollars and targets a 30 percent improvement.", "page_number": None},
            {"text": "Borealis requires two supervisors and has safety inspections every 14 days.", "page_number": None},
        ]
        rag.add_chunks(document_id, "day21-demo.txt", chunks)
        with day17_app.database() as connection:
            connection.execute(
                "INSERT OR REPLACE INTO documents (id, filename, file_type, sha256, size_bytes, chunk_size, chunk_count) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (document_id, "day21-demo.txt", "txt", "day21-demo", sum(len(chunk["text"]) for chunk in chunks), 128, len(chunks)),
            )


@asynccontextmanager
async def lifespan(app: FastAPI):
    await asyncio.to_thread(prepare_isolated_rag)
    yield


app = FastAPI(
    title="Day 21: Async Query API",
    version="1.0.0",
    description=(
        "Compares synchronous and async wrappers around Day 17's real retrieval, "
        "extractive answer generation, and SQLite history logic."
    ),
    lifespan=lifespan,
)
jobs: dict[str, dict[str, str]] = {}


class Settings(BaseModel):
    service_name: str = "day-21-query-api"


class QueryRequest(BaseModel):
    question: str = Field(min_length=3, max_length=200, examples=["When does Orion launch?"])
    session_id: str | None = Field(default=None, max_length=100, examples=["demo-session"])
    top_k: int = Field(default=3, ge=1, le=10)
    relevance_threshold: float = Field(default=0.35, ge=0, le=1)
    generation_mode: str = Field(default="extractive", pattern="^extractive$", description="Benchmarks use Day 17's extractive generator.")


class ReportRequest(BaseModel):
    name: str = Field(min_length=3, max_length=100, examples=["daily-summary"])
    delay_ms: int = Field(default=100, ge=10, le=2000)


class BlockingRequest(BaseModel):
    delay_ms: int = Field(default=100, ge=10, le=500)


def get_settings() -> Settings:
    """A small dependency that can later be replaced in tests or configuration."""
    return Settings()


@app.middleware("http")
async def add_response_time(request: Request, call_next):
    started = time.perf_counter()
    response = await call_next(request)
    response.headers["X-Process-Time-Ms"] = f"{(time.perf_counter() - started) * 1000:.2f}"
    return response


def run_day17_query(request: QueryRequest) -> dict:
    """Call the original synchronous Day 17 endpoint with its original request model."""
    with rag_lock:
        original_request = day17_app.QueryRequest(
            question=request.question,
            session_id=request.session_id,
            top_k=request.top_k,
            relevance_threshold=request.relevance_threshold,
            generation_mode=request.generation_mode,
            stream=False,
        )
        return day17_app.query_documents(original_request)


@app.post(
    "/api/v1/query",
    summary="Process a query synchronously",
    description="Runs Day 17's original synchronous retrieval, extractive answer generation, and SQLite-history path in FastAPI's worker thread.",
)
def query_v1(request: QueryRequest, settings: Settings = Depends(get_settings)):
    return run_day17_query(request)


@app.post(
    "/api/v2/query",
    summary="Process a query asynchronously",
    description="Runs the exact Day 17 path used by v1 in a worker thread, so blocking embedding, Chroma, and SQLite calls do not block the event loop.",
)
async def query_v2(request: QueryRequest, settings: Settings = Depends(get_settings)):
    return await asyncio.to_thread(run_day17_query, request)


@app.post(
    "/api/v2/query-blocking",
    summary="Safely call blocking query code",
    description="Shows the correct pattern for a blocking SDK or CPU-light legacy function inside an async endpoint.",
)
async def query_blocking(request: BlockingRequest, settings: Settings = Depends(get_settings)):
    # Never call time.sleep() or another blocking library directly in async code.
    await asyncio.to_thread(time.sleep, request.delay_ms / 1000)
    return {"service": settings.service_name, "status": "completed", "delay_ms": request.delay_ms}


def create_report(job_id: str, delay_ms: int) -> None:
    jobs[job_id]["status"] = "running"
    time.sleep(delay_ms / 1000)
    jobs[job_id]["status"] = "completed"


@app.post(
    "/api/v2/reports",
    status_code=202,
    summary="Start a background report",
    description="Queues a short report job and returns its id immediately. Status is held in memory for this demo.",
)
async def start_report(request: ReportRequest, background_tasks: BackgroundTasks):
    job_id = str(uuid.uuid4())
    jobs[job_id] = {"name": request.name, "status": "queued"}
    background_tasks.add_task(create_report, job_id, request.delay_ms)
    return {"job_id": job_id, "status": "queued"}


@app.get("/api/v2/reports/{job_id}", summary="Get a background report status")
async def report_status(job_id: str):
    job = jobs.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Report job not found")
    return {"job_id": job_id, **job}


@app.get("/api/v2/history", summary="Read Day 17 query history from isolated SQLite")
async def query_history(session_id: str | None = None):
    return await asyncio.to_thread(day17_app.history, session_id)


@app.get("/api/v2/runtime", include_in_schema=False)
async def runtime_details():
    """Used only by benchmark.py to reject a different process on its port."""
    return {"pid": os.getpid()}


@app.get("/api/v1/process")
def sync_process():
    time.sleep(1)
    return {"status": "completed"}


@app.get("/api/v2/process")
async def async_process():
    await asyncio.sleep(1)
    return {"status": "completed"}
