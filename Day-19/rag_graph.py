"""A small, reproducible self-correcting RAG graph built with LangGraph.

The extractive generator is an intentional deterministic fallback: it avoids a
model download while ensuring every answer is grounded in the local corpus.
"""
from __future__ import annotations

import operator
import re
from dataclasses import dataclass, field
from typing import Annotated, Literal, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

ABSTENTION = "I don't have enough evidence to answer that."
CORPUS = [
    "Project Orion launches on 15 October 2026.",
    "Maya Chen manages Project Orion.",
    "Project Atlas launches on 3 March 2027.",
    "The support desk is open from 09:00 to 17:00 UTC.",
]
STOPWORDS = {"a", "an", "and", "are", "at", "for", "from", "how", "i", "is", "it", "of", "on", "the", "to", "was", "what", "when", "who"}


class RAGState(TypedDict, total=False):
    question: str
    query: str
    documents: list[str]
    evidence_ok: bool
    answer: str
    abstained: bool
    attempts: int
    retries: int
    error: str
    retrieval_mode: str
    generation_mode: str
    trace: Annotated[list[str], operator.add]
    turns: Annotated[list[dict[str, str]], operator.add]


@dataclass
class LocalRetriever:
    """Lexical retriever with per-question injected transient failures."""

    corpus: list[str] = field(default_factory=lambda: CORPUS.copy())
    failures: dict[str, int] = field(default_factory=dict)
    calls: dict[str, int] = field(default_factory=dict)

    def search(self, query: str) -> list[str]:
        key = query.lower()
        self.calls[key] = self.calls.get(key, 0) + 1
        if self.calls[key] <= self.failures.get(key, 0):
            raise RuntimeError("injected retriever failure")
        terms = set(re.findall(r"[a-z0-9]+", key)) - STOPWORDS
        scored = [(len(terms & set(re.findall(r"[a-z0-9]+", text.lower()))), text) for text in self.corpus]
        return [text for score, text in sorted(scored, reverse=True) if score > 0][:2]


@dataclass
class SemanticRetriever:
    """Offline MiniLM cosine retriever; raises rather than downloading a model."""

    corpus: list[str] = field(default_factory=lambda: CORPUS.copy())
    threshold: float = 0.20
    mode: str = "semantic-minilm-local"

    def __post_init__(self) -> None:
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2", device="cpu", local_files_only=True)
        self.vectors = self.model.encode(self.corpus, normalize_embeddings=True, show_progress_bar=False)

    def search(self, query: str) -> list[str]:
        vector = self.model.encode([query], normalize_embeddings=True, show_progress_bar=False)[0]
        scores = self.vectors @ vector  # normalized dot product = cosine similarity
        return [self.corpus[index] for index in scores.argsort()[::-1][:2] if scores[index] >= self.threshold]


def _terms(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    # Lightweight suffix normalization keeps the deterministic fallback from
    # treating "launch" and "launches" as different evidence concepts.
    return {re.sub(r"(?:es|s)$", "", word) if len(word) > 4 else word for word in words} - STOPWORDS


def _is_follow_up(question: str) -> bool:
    return bool(re.search(r"\b(it|that|they|its)\b", question.lower()))


def build_graph(retriever: LocalRetriever | SemanticRetriever | None = None, generation_mode: str = "extractive"):
    """Compile the graph and its isolated in-memory checkpoint store."""
    retriever = retriever or LocalRetriever()
    if generation_mode not in {"extractive", "flan-t5-small-local"}:
        raise ValueError("generation_mode must be extractive or flan-t5-small-local")
    retrieval_mode = getattr(retriever, "mode", "lexical-deterministic")

    def prepare(state: RAGState) -> RAGState:
        query = state["question"]
        if _is_follow_up(query) and state.get("turns"):
            query = f"{query} {state['turns'][-1]['question']}"
        return {"query": query, "attempts": 0, "retries": 0, "documents": [], "error": "",
                "retrieval_mode": retrieval_mode, "generation_mode": generation_mode, "trace": ["prepare"]}

    def retrieve(state: RAGState) -> RAGState:
        attempts = state.get("attempts", 0) + 1
        try:
            return {"documents": retriever.search(state["query"]), "attempts": attempts,
                    "error": "", "trace": [f"retrieve:{attempts}"]}
        except Exception as error:  # Retrieval must not terminate a conversation.
            return {"documents": [], "attempts": attempts, "error": str(error), "trace": [f"retrieve_error:{attempts}"]}

    def evaluate(state: RAGState) -> RAGState:
        # Evidence must cover the substantive question terms, not merely retrieve a document.
        if _is_follow_up(state["question"]) and not state.get("turns"):
            return {"evidence_ok": False, "trace": ["evaluate:fail"]}
        question_terms = _terms(state["query"])
        # Small deterministic vocabulary normalizes request wording to corpus wording.
        if "hour" in question_terms:
            question_terms.add("open")
            question_terms.remove("hour")
        # "date" asks for a field in the supporting launch sentence, rather
        # than a literal token which that sentence needs to contain.
        question_terms.discard("date")
        evidence_terms = _terms(" ".join(state.get("documents", [])))
        coverage = len(question_terms & evidence_terms) / max(1, len(question_terms))
        ok = bool(state.get("documents")) and coverage >= 0.7 and not state.get("error")
        return {"evidence_ok": ok, "trace": ["evaluate:pass" if ok else "evaluate:fail"]}

    def route(state: RAGState) -> Literal["generate", "rewrite", "abstain"]:
        if state.get("evidence_ok"):
            return "generate"
        return "rewrite" if state.get("retries", 0) < 2 else "abstain"

    def rewrite(state: RAGState) -> RAGState:
        # A deterministic expansion makes retries inspect related evidence without an LLM.
        query = state["query"]
        if "launch" not in query.lower() and "date" in query.lower():
            query += " launch"
        return {"query": query, "retries": state.get("retries", 0) + 1, "trace": ["rewrite"]}

    def generate(state: RAGState) -> RAGState:
        try:
            question_terms = _terms(state["query"])
            if generation_mode == "flan-t5-small-local":
                from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
                tokenizer = AutoTokenizer.from_pretrained("google/flan-t5-small", local_files_only=True)
                model = AutoModelForSeq2SeqLM.from_pretrained("google/flan-t5-small", local_files_only=True).eval()
                prompt = "Answer only from evidence. If insufficient, say insufficient evidence.\nEvidence: " + " ".join(state["documents"]) + "\nQuestion: " + state["question"] + "\nAnswer:"
                answer = tokenizer.decode(model.generate(**tokenizer(prompt, return_tensors="pt", truncation=True, max_length=480), max_new_tokens=64)[0], skip_special_tokens=True)
            else:
                answer = max(state["documents"], key=lambda text: len(question_terms & _terms(text)))
            return {"answer": answer, "abstained": False, "trace": ["generate"]}
        except Exception as error:
            return {"answer": ABSTENTION, "abstained": True, "error": str(error), "trace": ["generate_error"]}

    def abstain(state: RAGState) -> RAGState:
        return {"answer": ABSTENTION, "abstained": True, "trace": ["abstain"]}

    def remember(state: RAGState) -> RAGState:
        return {"turns": [{"question": state["question"], "answer": state["answer"]}], "trace": ["remember"]}

    graph = StateGraph(RAGState)
    graph.add_node("prepare", prepare)
    graph.add_node("retrieve", retrieve)
    graph.add_node("evaluate", evaluate)
    graph.add_node("rewrite", rewrite)
    graph.add_node("generate", generate)
    graph.add_node("abstain", abstain)
    graph.add_node("remember", remember)
    graph.add_edge(START, "prepare")
    graph.add_edge("prepare", "retrieve")
    graph.add_edge("retrieve", "evaluate")
    graph.add_conditional_edges("evaluate", route, {"generate": "generate", "rewrite": "rewrite", "abstain": "abstain"})
    graph.add_edge("rewrite", "retrieve")
    graph.add_edge("generate", "remember")
    graph.add_edge("abstain", "remember")
    graph.add_edge("remember", END)
    return graph.compile(checkpointer=MemorySaver())


def invoke(graph, question: str, thread_id: str = "default") -> RAGState:
    """Invoke a checkpointed conversation under one isolated thread identifier."""
    return graph.invoke({"question": question, "trace": []}, config={"configurable": {"thread_id": thread_id}})


def export_mermaid(graph, destination: str) -> None:
    """Write the Mermaid source generated from the compiled LangGraph graph."""
    with open(destination, "w", encoding="utf-8") as output:
        output.write(graph.get_graph().draw_mermaid())


def local_model_workflow() -> tuple[object, str]:
    """Return the offline MiniLM + FLAN workflow, or raise if caches are unavailable."""
    return build_graph(SemanticRetriever(), "flan-t5-small-local"), "semantic-minilm-local + flan-t5-small-local"
