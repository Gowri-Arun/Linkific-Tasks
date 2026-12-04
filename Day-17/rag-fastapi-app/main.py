"""FastAPI API, validation, SQLite metadata, and conversation history."""
import hashlib
import json
import os
import sqlite3
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

load_dotenv()
DATA_DIR = Path(os.getenv("DATA_DIR", "data"))
DATABASE = DATA_DIR / "rag.db"
MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE_BYTES", "10485760"))
ALLOWED_TYPES = {".pdf", ".docx", ".txt"}


def database():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def setup_database():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with database() as connection:
        connection.executescript("""
        CREATE TABLE IF NOT EXISTS documents (id TEXT PRIMARY KEY, filename TEXT NOT NULL,
          file_type TEXT NOT NULL, sha256 TEXT UNIQUE NOT NULL, size_bytes INTEGER NOT NULL,
          chunk_size INTEGER NOT NULL, chunk_count INTEGER NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL,
          question TEXT NOT NULL, answer TEXT NOT NULL, sources TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        """)


@asynccontextmanager
async def lifespan(app):
    setup_database()
    yield


app = FastAPI(title="Document RAG API", version="1.0.0", lifespan=lifespan,
    description="Upload PDF, DOCX, or UTF-8 TXT files and ask evidence-grounded questions. Default 128-token chunks were the best Day 16 MRR/F1 trade-off. Choose generation_mode=flan-t5-small for Day 16's local LLM or extractive for the evidence-quoting baseline. FLAN SSE sends generated token events; extractive SSE sends one completed answer event.")


class QueryRequest(BaseModel):
    question: str = Field(min_length=3, examples=["What is the Orion project launch date?"])
    session_id: str | None = Field(default=None, examples=["demo-session"])
    top_k: int = Field(default=3, ge=1, le=10)
    relevance_threshold: float = Field(default=float(os.getenv("RELEVANCE_THRESHOLD", "0.35")), ge=0, le=1,
        description="Minimum cosine relevance. Higher values abstain more often.")
    stream: bool = Field(default=False, description="Returns text/event-stream with answer and done events.")
    generation_mode: str | None = Field(default=None, description="'flan-t5-small' uses Day 16's local LLM; 'extractive' is the evidence-quoting baseline.")


def document_or_404(document_id):
    with database() as connection:
        row = connection.execute("SELECT * FROM documents WHERE id = ?", (document_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Document not found.")
    return dict(row)


@app.post("/upload", status_code=201, summary="Upload and index a document", description="Validates PDF, DOCX, or UTF-8 TXT content; chunks it at 64, 128, or 256 tokens with 15% overlap; then persists embeddings and metadata.", responses={400: {"description": "Invalid, empty, corrupt, or duplicate file"}, 413: {"description": "File too large"}})
async def upload_document(file: UploadFile = File(...), chunk_size: int = Query(128, enum=[64, 128, 256], description="Day 16 supports 64, 128, or 256 tokens; 128 is the recommended default.")):
    from rag import add_chunks, delete_chunks, extract_document, chunk_pages
    filename = Path(file.filename or "").name
    extension = Path(filename).suffix.lower()
    if extension not in ALLOWED_TYPES:
        raise HTTPException(400, "Only .pdf, .docx, and UTF-8 .txt files are supported.")
    content = await file.read()
    if not content:
        raise HTTPException(400, "The uploaded file is empty.")
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(413, f"File exceeds the {MAX_FILE_SIZE} byte limit.")
    digest = hashlib.sha256(content).hexdigest()
    with database() as connection:
        existing = connection.execute("SELECT id FROM documents WHERE sha256 = ?", (digest,)).fetchone()
    if existing:
        raise HTTPException(409, f"Duplicate upload. Existing document id: {existing['id']}")
    try:
        pages = extract_document(content, extension)
        chunks = chunk_pages(pages, chunk_size)
        if not chunks or not any(chunk["text"].strip() for chunk in chunks):
            raise ValueError("The document contains no extractable text.")
        document_id = str(uuid.uuid4())
        count = add_chunks(document_id, filename, chunks)
        with database() as connection:
            connection.execute("INSERT INTO documents (id, filename, file_type, sha256, size_bytes, chunk_size, chunk_count) VALUES (?, ?, ?, ?, ?, ?, ?)", (document_id, filename, extension[1:], digest, len(content), chunk_size, count))
        return {"id": document_id, "filename": filename, "chunk_count": count, "chunk_size": chunk_size}
    except HTTPException:
        raise
    except Exception as error:
        if "document_id" in locals():
            delete_chunks(document_id)
        raise HTTPException(400, str(error)) from error


@app.post("/query", summary="Ask a grounded question", description="Retrieves relevant chunks, abstains when evidence is below the threshold, saves session history, and optionally streams Server-Sent Events. FLAN streams actual generated token fragments; extractive mode emits one completed evidence answer.")
def query_documents(request: QueryRequest):
    from rag import generate_answer, get_generation_mode, retrieve, stream_generated_answer
    started = time.perf_counter()
    sources, retrieval_ms = retrieve(request.question, request.top_k, request.relevance_threshold)
    try:
        mode = get_generation_mode(request.generation_mode)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    answer, generation_ms, mode = generate_answer(request.question, sources, mode)
    session_id = request.session_id or str(uuid.uuid4())
    citations = [{key: value for key, value in source.items() if key != "text"} for source in sources]
    total_ms = round((time.perf_counter() - started) * 1000, 2)
    response = {"session_id": session_id, "answer": answer, "generation_mode": mode, "abstained": not bool(sources), "citations": citations,
                "latency_ms": {"retrieval": retrieval_ms, "generation": generation_ms, "total": total_ms}}
    with database() as connection:
        connection.execute("INSERT INTO history (session_id, question, answer, sources) VALUES (?, ?, ?, ?)", (session_id, request.question, answer, json.dumps(citations)))
    if not request.stream:
        return response
    def events():
        if mode == "flan-t5-small" and sources:
            # Regenerate for streaming so each answer event contains model-produced text.
            streamed_answer = ""
            for token in stream_generated_answer(request.question, sources, mode):
                streamed_answer += token
                yield f"event: token\ndata: {json.dumps({'text': token})}\n\n"
            response["answer"] = streamed_answer
        else:
            yield f"event: answer\ndata: {json.dumps({'text': answer})}\n\n"
        yield f"event: done\ndata: {json.dumps(response)}\n\n"
    return StreamingResponse(events(), media_type="text/event-stream")


@app.get("/documents", summary="List indexed documents", description="Returns persistent document metadata and chunk counts.")
def list_documents():
    with database() as connection:
        rows = connection.execute("SELECT id, filename, file_type, size_bytes, chunk_size, chunk_count, created_at FROM documents ORDER BY created_at DESC").fetchall()
    return {"documents": [dict(row) for row in rows]}


@app.delete("/document/{document_id}", summary="Delete a document", description="Removes both SQLite metadata and all associated Chroma embeddings.", responses={404: {"description": "Document not found"}})
def delete_document(document_id: str):
    from rag import delete_chunks
    document_or_404(document_id)
    delete_chunks(document_id)
    with database() as connection:
        connection.execute("DELETE FROM documents WHERE id = ?", (document_id,))
    return {"deleted": document_id}


@app.get("/history", summary="Get conversation history", description="Use session_id to isolate one conversation; omit it for all sessions.")
def history(session_id: str | None = None):
    sql, values = "SELECT * FROM history", []
    if session_id:
        sql += " WHERE session_id = ?"
        values.append(session_id)
    with database() as connection:
        rows = connection.execute(sql + " ORDER BY id", values).fetchall()
    return {"history": [{**dict(row), "sources": json.loads(row["sources"])} for row in rows]}
