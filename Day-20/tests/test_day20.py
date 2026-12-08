import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))

import tools
from company_csv_analyzer import analyze
from execution_guard import Decision, assess
from function_calling import sarvam_tool_definitions
from workflow import database_to_calculator, file_to_analyzer_to_email, run_steps

def test_calculator_and_date():
    assert tools.calculator("(4 + 6) * 2")["data"]["value"] == 20
    assert not tools.calculator("__import__('os')")["ok"]
    assert tools.date("UTC", 1)["ok"]

def test_database_is_read_only_and_has_business_data():
    assert tools.database("SELECT COUNT(*) AS n FROM sales")["data"]["rows"][0]["n"] == 4
    assert not tools.database("DELETE FROM sales")["ok"]

def test_file_and_data_tools():
    assert "synthetic" in tools.file_reader("brief.txt")["data"]["content"]
    assert not tools.file_reader("../README.md")["ok"]
    analysis = tools.data_analyzer("business_metrics.csv", "region", "revenue")
    assert analysis["ok"] and analysis["data"]["missing"]["revenue"] == 1

def test_network_tool_shapes_without_network(monkeypatch):
    class Reply:
        def __init__(self, value): self.value=value
        def read(self): return self.value.encode()
        def __enter__(self): return self
        def __exit__(self, *args): pass
    replies = iter(['{"AbstractText":"answer","RelatedTopics":[]}', '{"results":[{"name":"London","latitude":1,"longitude":2}]}', '{"current":{"temperature_2m":15,"weather_code":1}}'])
    monkeypatch.setattr(tools, "urlopen", lambda *args, **kwargs: Reply(next(replies)))
    assert tools.web_search("test")["ok"]
    assert tools.weather("London")["data"]["location"] == "London"

def test_email_requires_confirmation():
    assert tools.email("a@b.com", "S", "B")["status"] == "needs_confirmation"
    assert tools.email("a@b.com", "S", "B", True)["status"] == "simulated_sent"

def test_guard_covers_all_decisions():
    assert assess(None, {}, "hello").decision == Decision.ABSTAIN
    assert assess("weather", {"location":""}, "weather").decision == Decision.CLARIFY
    assert assess("database", {"query":"DROP TABLE sales"}, "drop table").decision == Decision.REJECT
    assert assess("calculator", {"expression":"1+1"}, "calculate").decision == Decision.EXECUTE

def test_workflows_success_and_failure_propagation():
    assert len(database_to_calculator()["trace"]) == 2
    assert len(file_to_analyzer_to_email()["trace"]) == 3
    failed = run_steps("failed source", [("file_reader", {"path":"missing.csv"}), ("email", {"to":"a@b.com","subject":"S","body":"B","confirm":True})])
    assert len(failed["trace"]) == 1 and failed["trace"][0]["status"] == "failed"

def test_company_schema_aware_analysis():
    grouped = analyze("business_metrics.csv", "group", "revenue", "region")
    assert grouped["ok"] and grouped["data"]["grouped"]  # region is categorical.
    assert analyze("business_metrics.csv", "describe", "revenue")["ok"]
    bad_column = analyze("business_metrics.csv", "describe", "revenu")
    assert not bad_column["ok"] and "revenue" in bad_column["suggestions"]
    assert not analyze("business_metrics.csv", "group", "owner", "region")["ok"]

def test_sarvam_native_function_schema_is_local_only():
    definitions = {item["function"]["name"]: item["function"] for item in sarvam_tool_definitions()}
    assert set(definitions) == set(tools.SCHEMAS)
    assert definitions["email"]["parameters"]["properties"]["confirm"]["type"] == "boolean"
