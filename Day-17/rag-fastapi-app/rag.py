"""Document extraction, embedding, retrieval, and grounded generation."""
import os
import re
import time
from threading import Thread
from pathlib import Path

import chromadb
from docx import Document
from PyPDF2 import PdfReader
from sentence_transformers import SentenceTransformer

MODEL_NAME = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
DATA_DIR = Path(os.getenv("DATA_DIR", "data"))
_embedder = None
_collection = None
_generator = None
_generator_tokenizer = None


def get_embedder():
    global _embedder
    if _embedder is None:
        _embedder = SentenceTransformer(MODEL_NAME, device="cpu")
        _embedder.max_seq_length = 256
    return _embedder


def get_collection():
    global _collection
    if _collection is None:
        client = chromadb.PersistentClient(path=str(DATA_DIR / "chroma"))
        _collection = client.get_or_create_collection("document_chunks", metadata={"hnsw:space": "cosine"})
    return _collection


def extract_document(content: bytes, extension: str):
    """Return (page_number, text) entries and reject malformed files."""
    try:
        if extension == ".txt":
            return [(None, content.decode("utf-8"))]
        if extension == ".pdf":
            reader = PdfReader(__import__("io").BytesIO(content))
            return [(number, page.extract_text() or "") for number, page in enumerate(reader.pages, 1)]
        document = Document(__import__("io").BytesIO(content))
        return [(None, "\n".join(p.text for p in document.paragraphs))]
    except Exception as error:
        raise ValueError(f"Could not read this {extension[1:].upper()} file: {error}") from error


def chunk_pages(pages, chunk_size: int):
    """Chunk with the embedding model tokenizer, retaining the source page."""
    tokenizer = get_embedder().tokenizer
    overlap = max(1, round(chunk_size * 0.15))
    chunks = []
    for page_number, text in pages:
        words, current_words = text.split(), []
        for word in words:
            candidate = " ".join(current_words + [word])
            if current_words and len(tokenizer.encode(candidate, add_special_tokens=False)) > chunk_size:
                chunks.append({"text": " ".join(current_words), "page_number": page_number})
                # Keep approximately 15% of the previous token budget as context.
                current_words = current_words[-overlap:] + [word]
            else:
                current_words.append(word)
        if current_words:
            chunks.append({"text": " ".join(current_words), "page_number": page_number})
    return chunks


def add_chunks(document_id: str, filename: str, chunks):
    texts = [chunk["text"] for chunk in chunks]
    vectors = get_embedder().encode(texts, normalize_embeddings=True, show_progress_bar=False).tolist()
    ids = [f"{document_id}:{index}" for index in range(len(chunks))]
    metadata = [{"document_id": document_id, "filename": filename, "chunk_id": index,
                 "page_number": chunk["page_number"] or 0} for index, chunk in enumerate(chunks)]
    get_collection().add(ids=ids, documents=texts, embeddings=vectors, metadatas=metadata)
    return len(ids)


def delete_chunks(document_id: str):
    get_collection().delete(where={"document_id": document_id})


def retrieve(question: str, limit: int, threshold: float):
    started = time.perf_counter()
    vector = get_embedder().encode([question], normalize_embeddings=True, show_progress_bar=False).tolist()
    result = get_collection().query(query_embeddings=vector, n_results=limit, include=["documents", "metadatas", "distances"])
    sources = []
    for text, metadata, distance in zip(result["documents"][0], result["metadatas"][0], result["distances"][0]):
        relevance = 1 - distance
        if relevance >= threshold:
            sources.append({"document_id": metadata["document_id"], "document_name": metadata["filename"],
                            "chunk_id": metadata["chunk_id"], "page_number": metadata["page_number"] or None,
                            "excerpt": text[:400], "relevance": round(relevance, 4), "text": text})
    return sources, round((time.perf_counter() - started) * 1000, 2)


def get_generation_mode(requested_mode=None):
    mode = (requested_mode or os.getenv("GENERATION_MODEL", "extractive")).lower()
    if mode not in {"extractive", "flan-t5-small"}:
        raise ValueError("generation_mode must be 'extractive' or 'flan-t5-small'.")
    return mode


def get_generator():
    global _generator, _generator_tokenizer
    if _generator is None:
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
        _generator_tokenizer = AutoTokenizer.from_pretrained("google/flan-t5-small")
        _generator = AutoModelForSeq2SeqLM.from_pretrained("google/flan-t5-small").eval()
    return _generator, _generator_tokenizer


def model_inputs(question, sources):
    _, tokenizer = get_generator()
    evidence = "\n".join(source["text"] for source in sources[:2])[:1600]
    prompt = f"Answer only from this evidence. If insufficient say insufficient evidence.\nEvidence: {evidence}\nQuestion: {question}\nAnswer:"
    return tokenizer(prompt, return_tensors="pt", truncation=True, max_length=480)


def generate_answer(question: str, sources, requested_mode=None):
    """Generate with Day 16's FLAN model or use the labelled extractive baseline."""
    started = time.perf_counter()
    mode = get_generation_mode(requested_mode)
    if not sources:
        return "I don't have enough evidence in the uploaded documents to answer that question.", 0.0, mode
    if mode == "flan-t5-small":
        model, tokenizer = get_generator()
        answer = tokenizer.decode(model.generate(**model_inputs(question, sources), max_new_tokens=100)[0], skip_special_tokens=True)
    else:
        # Extractive answers cannot introduce facts not present in a citation.
        question_words = set(re.findall(r"[a-z0-9]+", question.lower()))
        related_words = {"target": "goal", "improvement": "goal", "interval": "occur", "owns": "owner"}
        expanded_words = {related_words[word] for word in question_words & related_words.keys()}
        question_words.update(expanded_words)
        sentences = re.split(r"(?<=[.!?])\s+", sources[0]["text"])
        def sentence_score(sentence):
            words = set(re.findall(r"[a-z0-9]+", sentence.lower()))
            return len(question_words & words) + 2 * len(expanded_words & words)
        answer = max(sentences, key=sentence_score).strip()
        if answer and answer[-1] not in ".!?":
            answer += "."
    return answer, round((time.perf_counter() - started) * 1000, 2), mode


def stream_generated_answer(question, sources, requested_mode=None):
    """Yield real FLAN tokens; the extractive baseline yields its completed evidence sentence."""
    mode = get_generation_mode(requested_mode)
    if mode == "extractive" or not sources:
        answer, _, mode = generate_answer(question, sources, mode)
        yield answer
        return
    from transformers import TextIteratorStreamer
    model, tokenizer = get_generator()
    streamer = TextIteratorStreamer(tokenizer, skip_special_tokens=True)
    thread = Thread(target=model.generate, kwargs={**model_inputs(question, sources), "streamer": streamer, "max_new_tokens": 100})
    thread.start()
    yield from streamer
