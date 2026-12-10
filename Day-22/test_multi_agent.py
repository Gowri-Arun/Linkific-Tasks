from multi_agent import ABSTENTION, LocalDocumentRetriever, SarvamRoleAdapter, run_research


def test_successful_five_agent_execution_and_citations():
    result = run_research("When does Project Orion launch?")
    assert "15 October 2026" in result["final_report"]
    assert [item["agent"] for item in result["execution_trace"]] == ["Coordinator", "Research Agent", "Analyzer", "Critic", "Writer"]
    assert result["critic_verdict"] == "approved"
    assert result["evidence"] and all("document_name" in item and "excerpt" in item for item in result["evidence"])


def test_shared_state_propagates_plan_mode_analysis_and_report():
    result = run_research("Who leads Aurora?")
    assert result["research_plan"] and result["analysis"] and result["final_report"]
    assert result["model_execution_mode"].startswith("offline-deterministic")


def test_critic_rejects_empty_evidence_then_abstains_after_budget():
    result = run_research("What is the capital of France?")
    assert result["critic_verdict"] == "fallback" and result["abstained"]
    assert result["attempt_counter"] == 3 and ABSTENTION in result["final_report"]
    assert [item["agent"] for item in result["execution_trace"]].count("Critic") == 3


def test_feedback_driven_recovery_after_transient_retrieval_failure():
    question = "Who manages Project Orion?"
    result = run_research(question, LocalDocumentRetriever(failures={question.lower(): 1}))
    agents = [item["agent"] for item in result["execution_trace"]]
    assert result["critic_verdict"] == "approved" and result["attempt_counter"] == 1
    assert agents.count("Research Agent") == 2 and "injected retrieval failure" in result["errors"]


def test_retry_exhaustion_is_bounded():
    question = "When does Project Orion launch?"
    result = run_research(question, LocalDocumentRetriever(failures={question.lower(): 3}))
    assert result["abstained"] and result["attempt_counter"] == 3
    assert len(result["execution_trace"]) == 11  # initial attempt + two retries + fallback


def test_invalid_retrieval_output_is_not_cited():
    question = "When does Project Orion launch?"
    result = run_research(question, LocalDocumentRetriever(invalid_queries={question.lower()}))
    assert result["abstained"] and "invalid" not in result["final_report"].lower()


def test_history_is_independent_between_requests():
    first = run_research("When does Project Orion launch?")
    second = run_research("Who leads Aurora?")
    assert "Orion" in first["final_report"] and "Leo Martinez" in second["final_report"]
    assert first["execution_trace"][0]["agent"] == second["execution_trace"][0]["agent"] == "Coordinator"


def test_empty_query_abstains_without_looping():
    result = run_research("")
    assert result["abstained"] and result["attempt_counter"] == 3


def test_sarvam_adapter_is_not_run_without_explicit_flag(monkeypatch):
    monkeypatch.delenv("DAY22_ENABLE_LIVE_LLM", raising=False)
    result = SarvamRoleAdapter().complete("Coordinator", "plan", {"plan": list})
    assert result["status"] == "not_run"


def test_sarvam_adapter_validates_structured_output(monkeypatch):
    monkeypatch.setenv("DAY22_ENABLE_LIVE_LLM", "1")
    adapter = SarvamRoleAdapter(live_call=lambda _: {"ran": True, "content": '{"plan": "not-a-list"}'})
    assert adapter.complete("Coordinator", "plan", {"plan": list})["status"] == "invalid"


def test_feedback_changes_the_retrieval_query():
    question = "Who manages Project Orion?"
    result = run_research(question, LocalDocumentRetriever(failures={question.lower(): 1}))
    assert result["retrieval_query"].endswith(" evidence")
