import json
from pathlib import Path

from multi_agent import ABSTENTION, LocalDocumentRetriever, run_traced_research, write_communication_log
from project_integration import CompanyResearchAgent


def test_five_agents_communicate_through_shared_state():
    result, communication = run_traced_research("When does Project Orion launch?")
    assert [event["agent"] for event in communication] == ["coordinator", "researcher", "analyzer", "critic", "writer"]
    assert "15 October 2026" in result["final_report"]
    assert communication[1]["input_state"]["research_plan"]
    assert communication[3]["output_delta"]["critic_verdict"] == "approved"
    assert communication[-1]["state_after"]["final_report"] == result["final_report"]


def test_bounded_retry_routes_to_fallback():
    question = "When does Project Orion launch?"
    result, communication = run_traced_research(question, LocalDocumentRetriever(failures={question.lower(): 3}))
    assert result["abstained"] and result["attempt_counter"] == 3
    assert [event["agent"] for event in communication][-1] == "fallback"
    assert ABSTENTION in result["final_report"]


def test_log_records_actual_final_response(tmp_path: Path):
    path = tmp_path / "trace.json"
    record = write_communication_log(path, "Who leads Aurora?")
    persisted = json.loads(path.read_text(encoding="utf-8"))
    assert persisted["final_response"] == record["final_response"]
    assert persisted["run_metadata"]["communication_steps"] == 5


def test_reusable_company_adapter_validates_and_answers():
    service = CompanyResearchAgent()
    assert service.answer({}) == {"ok": False, "error": "request.query must be a non-empty string"}
    response = service.answer({"query": "Who leads Aurora?"})
    assert response["ok"] and "Leo Martinez" in response["answer"] and len(response["trace"]) == 5
