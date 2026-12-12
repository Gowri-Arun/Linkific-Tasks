import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parents[0] / "Day-23"))

from config import Settings
from multi_agent import ABSTENTION, LocalDocumentRetriever, run_traced_research
from project_integration import CompanyResearchAgent


def test_agents_share_state_and_finish_report():
    result, trace = run_traced_research("When does Project Orion launch?")
    assert [item["agent"] for item in trace] == ["coordinator", "researcher", "analyzer", "critic", "writer"]
    assert trace[1]["input_state"]["research_plan"]
    assert "15 October 2026" in result["final_report"]


def test_retry_is_bounded_and_abstains():
    query = "When does Project Orion launch?"
    result, trace = run_traced_research(query, LocalDocumentRetriever(failures={query.lower(): 3}))
    assert result["attempt_counter"] == 3
    assert trace[-1]["agent"] == "fallback"
    assert ABSTENTION in result["final_report"]


def test_adapter_rejects_missing_query():
    assert CompanyResearchAgent().answer({})["ok"] is False


def test_defaults_disable_external_llm(monkeypatch):
    monkeypatch.delenv("EXTERNAL_LLM_ENABLED", raising=False)
    assert Settings.from_env().external_llm_enabled is False


def test_invalid_boolean_configuration(monkeypatch):
    monkeypatch.setenv("EXTERNAL_LLM_ENABLED", "maybe")
    with pytest.raises(ValueError, match="true or false"):
        Settings.from_env()


def test_invalid_length_configuration(monkeypatch):
    monkeypatch.setenv("MAX_QUERY_LENGTH", "0")
    with pytest.raises(ValueError, match="at least 1"):
        Settings.from_env()


def test_no_secret_is_in_example_configuration():
    assert "KEY=" not in (ROOT / ".env.example").read_text(encoding="utf-8")


def test_gitignore_excludes_env_file():
    assert ".env" in (ROOT / ".gitignore").read_text(encoding="utf-8")
