"""AgentCrashLab API: Chaos engineering & reliability testing for AI agents."""
from __future__ import annotations

import csv
import io
import json
import sys
import time
import uuid
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, StrictBool

DAY28 = Path(__file__).resolve().parent.parent / "Day-28"
if str(DAY28) not in sys.path:
    sys.path.insert(0, str(DAY28))

from evaluate import evaluate_implementations, metrics  # noqa: E402
from failure_simulator import FailureSimulator, FailureType, Scenario  # noqa: E402
from failure_simulator_v1 import FailureSimulatorV1  # noqa: E402

from diagnostics import generate_diagnostics  # noqa: E402
from experiment_store import get_experiment, list_experiments, save_experiment  # noqa: E402
from fault_injector import FaultConfig  # noqa: E402
from regression_suite import run_regression_suite  # noqa: E402
from workflow_engine import run_workflow  # noqa: E402

app = FastAPI(title="AgentCrashLab", version="0.2.0")
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
recent_runs: list[dict] = []


@app.middleware("http")
async def prevent_stale_demo_responses(request, call_next):
    """Ensure API responses are never served from stale cache."""
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


class SimulationRequest(BaseModel):
    name: str = Field(default="dashboard-run", min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    failure_type: Literal["success", "api_timeout", "tool_failure", "invalid_response"] = "success"
    recoverable: StrictBool = True
    max_retries: int = Field(default=1, ge=0, le=5)


class WorkflowRequest(BaseModel):
    failure_type: Literal["success", "api_timeout", "tool_failure", "invalid_response"] = "success"
    safeguards: StrictBool = True


class ExperimentRequest(BaseModel):
    workflow: Literal["day19_rag"] = "day19_rag"
    query: str = Field(default="When does Project Orion launch?", min_length=1, max_length=500)
    target_node: Literal[
        "query_interpretation",
        "task_planning",
        "tool_retrieval",
        "response_validation",
        "final_generation",
    ] = "tool_retrieval"
    failure_type: Literal[
        "none",
        "api_timeout",
        "tool_exception",
        "malformed_response",
        "empty_retrieval",
        "transient_failure",
        "persistent_failure",
    ] = "api_timeout"
    affected_attempts: int = Field(default=1, ge=0, le=10)
    max_retries: int = Field(default=2, ge=0, le=5)


def run_simulation(request: SimulationRequest) -> dict:
    failure_type = FailureType(request.failure_type)
    failures = 0 if failure_type == FailureType.SUCCESS else (1 if request.recoverable else request.max_retries + 1)
    if failure_type == FailureType.INVALID_RESPONSE and not request.recoverable:
        failures = 0
    started = time.perf_counter()
    result = FailureSimulator().run(Scenario(request.name, failure_type, failures, request.max_retries)).as_dict()
    duration_ms = round((time.perf_counter() - started) * 1000, 3)
    payload = {
        **result,
        "duration_ms": duration_ms,
        "failure_type": request.failure_type,
        "recoverable": request.recoverable,
        "max_retries": request.max_retries,
    }
    recent_runs.insert(0, {key: payload[key] for key in ("status", "attempts", "duration_ms", "failure_type", "recoverable")})
    del recent_runs[8:]
    return payload


def evaluation_payload() -> dict:
    rows = evaluate_implementations()
    return {
        "rows": rows,
        "baseline": metrics(rows, "v1"),
        "enhanced": metrics(rows, "reviewed"),
        "scenario_count": len(rows) // 2,
    }


def run_workflow_mode(request: WorkflowRequest) -> dict:
    stages = [
        "Understand user request",
        "Plan research tasks",
        "Retrieve financial information",
        "Validate retrieved information",
        "Generate final report",
    ]
    failure = request.failure_type
    if not request.safeguards:
        failures = 1 if failure in ("api_timeout", "tool_failure") else 0
        result = FailureSimulatorV1().run({"failure_type": failure, "failures_before_success": failures, "max_retries": 0})
        invalid_accepted = failure == "invalid_response" and result["status"] == "success"
        status = "invalid" if invalid_accepted else result["status"]
        completed = 3 if invalid_accepted else (2 if result["status"] == "failed" else 5)
        return {
            "mode": "baseline",
            "status": status,
            "attempts": result["attempts"],
            "logs": result["logs"],
            "stages": stages[:completed],
            "detected_failures": [] if invalid_accepted else ([failure] if failure != "success" else []),
            "report": (
                "Invalid response was accepted without validation."
                if invalid_accepted
                else ("Workflow stopped at financial retrieval." if status == "failed" else "Synthetic report: Acme revenue was $12.4M; operating margin was 18.2%.")
            ),
            "reason": result.get("reason"),
        }
    result = run_simulation(SimulationRequest(name="workflow-demo", failure_type=failure, recoverable=failure == "api_timeout", max_retries=2))
    status = result["status"]
    return {
        "mode": "safeguarded",
        "status": status,
        "attempts": result["attempts"],
        "logs": result["logs"],
        "stages": stages if status == "success" else stages[:2],
        "detected_failures": [] if failure == "success" else [failure],
        "report": "Synthetic report: Acme revenue was $12.4M; operating margin was 18.2%." if status == "success" else "Recovery was exhausted; no report was generated.",
        "reason": result.get("reason"),
    }


def _execute_comparative_experiment(req: ExperimentRequest) -> dict:
    experiment_id = f"exp-{uuid.uuid4().hex[:8]}"
    config_dict = req.model_dump()

    baseline_cfg = FaultConfig(
        target_node=req.target_node,
        failure_type=req.failure_type,
        affected_attempts=req.affected_attempts,
        max_retries=0,
        safeguards_enabled=False,
    )
    safeguarded_cfg = FaultConfig(
        target_node=req.target_node,
        failure_type=req.failure_type,
        affected_attempts=req.affected_attempts,
        max_retries=req.max_retries,
        safeguards_enabled=True,
    )

    baseline = run_workflow(req.query, baseline_cfg)
    safeguarded = run_workflow(req.query, safeguarded_cfg)
    diagnostics = generate_diagnostics(baseline, safeguarded, config_dict)

    return save_experiment(experiment_id, config_dict, baseline, safeguarded, diagnostics)


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(Path(__file__).parent / "static" / "index.html")


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "engine": "Day-19 LangGraph RAG (LocalRetriever + Extractive) + AgentCrashLab FaultInjector",
        "legacy_engine": "Day-28 reviewed FailureSimulator",
    }


@app.post("/api/experiments/run")
def run_experiment(request: ExperimentRequest) -> dict:
    return _execute_comparative_experiment(request)


@app.get("/api/experiments")
def get_experiments(limit: int = Query(default=20, ge=1, le=100)) -> dict:
    return {"experiments": list_experiments(limit=limit)}


@app.get("/api/experiments/{experiment_id}")
def get_experiment_detail(experiment_id: str) -> dict:
    exp = get_experiment(experiment_id)
    if exp is None:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return exp


@app.post("/api/experiments/{experiment_id}/replay")
def replay_experiment(experiment_id: str) -> dict:
    exp = get_experiment(experiment_id)
    if exp is None:
        raise HTTPException(status_code=404, detail="Experiment not found")
    req = ExperimentRequest(**exp["config"])
    replayed = _execute_comparative_experiment(req)
    replayed["replayed_from"] = experiment_id
    return replayed


@app.get("/api/experiments/{experiment_id}/export")
def export_experiment(experiment_id: str, format: Literal["json", "csv"] = Query("json")) -> Response:
    exp = get_experiment(experiment_id)
    if exp is None:
        raise HTTPException(status_code=404, detail="Experiment not found")
    if format == "json":
        return Response(
            json.dumps(exp, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename={experiment_id}-trace.json"},
        )
    output = io.StringIO()
    events = [
        {"mode": "baseline", **ev} for ev in exp["baseline"]["events"]
    ] + [
        {"mode": "safeguarded", **ev} for ev in exp["safeguarded"]["events"]
    ]
    fieldnames = [
        "mode", "run_id", "node_name", "event_type", "timestamp",
        "duration_ms", "attempt", "status", "error_category", "recovery_action", "detail",
    ]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(events)
    return Response(
        output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={experiment_id}-trace.csv"},
    )


@app.get("/api/evaluation/workflow")
def workflow_evaluation() -> dict:
    return run_regression_suite(save_csv=True)


@app.post("/api/simulations")
def simulate(request: SimulationRequest) -> dict:
    try:
        return run_simulation(request)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/workflow")
def workflow(request: WorkflowRequest) -> dict:
    baseline = run_workflow_mode(WorkflowRequest(failure_type=request.failure_type, safeguards=False))
    safeguarded = run_workflow_mode(WorkflowRequest(failure_type=request.failure_type, safeguards=True))
    return {"baseline": baseline, "safeguarded": safeguarded}


@app.get("/api/evaluation")
def evaluation() -> dict:
    return evaluation_payload()


@app.get("/api/evaluation/download")
def download_evaluation(format: Literal["json", "csv"] = Query("json")) -> Response:
    data = evaluation_payload()
    if format == "json":
        return Response(
            json.dumps(data, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": "attachment; filename=agentcrashlab-evaluation.json"},
        )
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=data["rows"][0].keys())
    writer.writeheader()
    writer.writerows(data["rows"])
    return Response(
        output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=agentcrashlab-evaluation.csv"},
    )
