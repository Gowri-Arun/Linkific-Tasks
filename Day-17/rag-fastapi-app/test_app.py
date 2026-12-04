"""Regression tests exercise real local embeddings and persistent storage."""
import os
import shutil
import csv
import importlib
from pathlib import Path

os.environ["DATA_DIR"] = "test_data"
os.environ["GENERATION_MODEL"] = "extractive"
shutil.rmtree("test_data", ignore_errors=True)

from fastapi.testclient import TestClient
import main

client = TestClient(main.app)
SAMPLES = Path("sample_documents")


def upload(name, chunk_size=128):
    with (SAMPLES / name).open("rb") as file:
        return client.post(f"/upload?chunk_size={chunk_size}", files={"file": (name, file)})


def test_upload_all_formats_and_query():
    with client:
        for name in ("sample.txt", "sample.pdf", "sample.docx"):
            response = upload(name)
            assert response.status_code == 201, response.text
        response = client.post("/query", json={"question": "When does Orion launch?", "session_id": "alpha"})
        body = response.json()
        assert response.status_code == 200
        assert "15 october 2026" in body["answer"].lower()
        assert body["generation_mode"] == "extractive"
        assert body["citations"] and body["citations"][0]["document_name"]


def test_validation_history_streaming_and_deletion():
    with client:
        assert upload("sample.txt").status_code == 409
        invalid = client.post("/upload", files={"file": ("bad.pdf", b"not a pdf")})
        assert invalid.status_code == 400
        empty = client.post("/upload", files={"file": ("empty.txt", b"")})
        assert empty.status_code == 400
        unsupported = client.post("/query", json={"question": "What is the capital of France?", "session_id": "beta", "relevance_threshold": 0.9})
        assert unsupported.json()["abstained"] is True
        stream = client.post("/query", json={"question": "Who manages Orion?", "stream": True})
        assert stream.headers["content-type"].startswith("text/event-stream") and "event: done" in stream.text
        llm_stream = client.post("/query", json={"question": "When does Orion launch?", "stream": True, "generation_mode": "flan-t5-small"})
        assert "event: token" in llm_stream.text and '"generation_mode": "flan-t5-small"' in llm_stream.text
        assert len(client.get("/history?session_id=alpha").json()["history"]) == 1
        document_id = next(item["id"] for item in client.get("/documents").json()["documents"] if item["filename"] == "sample.txt")
        assert client.delete(f"/document/{document_id}").status_code == 200
        assert all(item["id"] != document_id for item in client.get("/documents").json()["documents"])
        removed = client.post("/query", json={"question": "When does Orion launch?", "relevance_threshold": 0.9})
        assert removed.json()["abstained"] is True
    # Reloading the module opens the same on-disk SQLite and Chroma stores.
    restarted = TestClient(importlib.reload(main).app)
    with restarted:
        assert len(restarted.get("/documents").json()["documents"]) == 2


def test_fifteen_question_mode_comparison():
    """Write measured evidence from real embedding retrieval, not mocked answers."""
    with client:
        assert upload("sample.txt").status_code == 201
        cases = [
            ("When does Orion launch?", ["15 october 2026"], False),
            ("When is the Orion rollout scheduled?", ["15 october 2026"], False),
            ("Who is Orion's project manager?", ["maya chen"], False),
            ("What is the Orion budget?", ["2.4 million"], False),
            ("What improvement does Orion target?", ["30 percent"], False),
            ("How many supervisors does Borealis require?", ["two supervisors"], False),
            ("How often are Borealis safety inspections?", ["every 14 days"], False),
            ("How long does Aurora retain data?", ["90 days"], False),
            ("Who runs the Aurora program?", ["leo martinez"], False),
            ("State Orion's goal and Aurora's retention duration.", ["30 percent", "90 days"], False),
            ("What is the capital of France?", [], True),
            ("Give me a pancake recipe.", [], True),
            ("Who won the 2022 World Cup?", [], True),
            ("What is the weather tomorrow?", [], True),
            ("What is the stock price of Orion today?", [], True),
        ]
        rows = []
        for mode in ("extractive", "flan-t5-small"):
            for question, expected, unsupported in cases:
                response = client.post("/query", json={"question": question, "generation_mode": mode, "relevance_threshold": 0.9 if unsupported else 0.35}).json()
                answer = response["answer"].lower()
                citation_text = " ".join(item["excerpt"] for item in response["citations"]).lower()
                answer_correct = response["abstained"] if unsupported else all(item in answer for item in expected)
                citation_correct = response["abstained"] if unsupported else all(item in citation_text for item in expected)
                passed = answer_correct and citation_correct
                rows.append([mode, question, "abstain" if unsupported else " and ".join(expected), response["answer"],
                             response["citations"][0]["document_name"] if response["citations"] else "", answer_correct, citation_correct,
                             response["abstained"], "PASS" if passed else "FAIL", response["latency_ms"]["retrieval"], response["latency_ms"]["generation"], response["latency_ms"]["total"]])
        with open("evaluation_results.csv", "w", newline="", encoding="utf-8") as output:
            writer = csv.writer(output)
            writer.writerow(["generation_mode", "question", "expected_answer_or_behaviour", "actual_answer", "retrieved_source", "answer_correct", "citation_correct", "abstained", "pass_fail", "retrieval_latency_ms", "generation_latency_ms", "total_latency_ms"])
            writer.writerows(rows)
        assert len(rows) == 30
