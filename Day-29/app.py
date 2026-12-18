"""AgentCrashLab demo API backed by the Day-28 deterministic simulator."""
from __future__ import annotations

import csv
import io
import json
import sys
import time
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, StrictBool

DAY28 = Path(__file__).resolve().parent.parent / "Day-28"
sys.path.insert(0, str(DAY28))
from evaluate import evaluate_implementations, metrics  # noqa: E402
from failure_simulator import FailureSimulator, FailureType, Scenario  # noqa: E402
from failure_simulator_v1 import FailureSimulatorV1  # noqa: E402

app = FastAPI(title="AgentCrashLab", version="0.1.0")
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
recent_runs: list[dict] = []


@app.middleware("http")
async def prevent_stale_demo_responses(request, call_next):
    """The dashboard must always execute and display the current local fixture."""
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


def run_simulation(request: SimulationRequest) -> dict:
    failure_type = FailureType(request.failure_type)
    failures = 0 if failure_type == FailureType.SUCCESS else (1 if request.recoverable else request.max_retries + 1)
    # Day-28 represents a persistent malformed response with zero injected successes.
    if failure_type == FailureType.INVALID_RESPONSE and not request.recoverable:
        failures = 0
    started = time.perf_counter()
    result = FailureSimulator().run(Scenario(request.name, failure_type, failures, request.max_retries)).as_dict()
    duration_ms = round((time.perf_counter() - started) * 1000, 3)
    payload = {**result, "duration_ms": duration_ms, "failure_type": request.failure_type,
               "recoverable": request.recoverable, "max_retries": request.max_retries}
    recent_runs.insert(0, {key: payload[key] for key in ("status", "attempts", "duration_ms", "failure_type", "recoverable")})
    del recent_runs[8:]
    return payload


def evaluation_payload() -> dict:
    rows = evaluate_implementations()
    return {"rows": rows, "baseline": metrics(rows, "v1"), "enhanced": metrics(rows, "reviewed"), "scenario_count": len(rows) // 2}


def run_workflow_mode(request: WorkflowRequest) -> dict:
    stages = ["Understand user request", "Plan research tasks", "Retrieve financial information", "Validate retrieved information", "Generate final report"]
    failure = request.failure_type
    if not request.safeguards:
        failures = 1 if failure in ("api_timeout", "tool_failure") else 0
        result = FailureSimulatorV1().run({"failure_type": failure, "failures_before_success": failures, "max_retries": 0})
        invalid_accepted = failure == "invalid_response" and result["status"] == "success"
        status = "invalid" if invalid_accepted else result["status"]
        completed = 3 if invalid_accepted else (2 if result["status"] == "failed" else 5)
        return {"mode": "baseline", "status": status, "attempts": result["attempts"], "logs": result["logs"], "stages": stages[:completed], "detected_failures": [] if invalid_accepted else ([failure] if failure != "success" else []), "report": "Invalid response was accepted without validation." if invalid_accepted else ("Workflow stopped at financial retrieval." if status == "failed" else "Synthetic report: Acme revenue was $12.4M; operating margin was 18.2%."), "reason": result.get("reason")}
    result = run_simulation(SimulationRequest(name="workflow-demo", failure_type=failure, recoverable=failure == "api_timeout", max_retries=2))
    status = result["status"]
    return {"mode": "safeguarded", "status": status, "attempts": result["attempts"], "logs": result["logs"], "stages": stages if status == "success" else stages[:2], "detected_failures": [] if failure == "success" else [failure], "report": "Synthetic report: Acme revenue was $12.4M; operating margin was 18.2%." if status == "success" else "Recovery was exhausted; no report was generated.", "reason": result.get("reason")}


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(Path(__file__).parent / "static" / "index.html")


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "engine": "Day-28 reviewed FailureSimulator"}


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
        return Response(json.dumps(data, indent=2), media_type="application/json", headers={"Content-Disposition": "attachment; filename=agentcrashlab-evaluation.json"})
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=data["rows"][0].keys())
    writer.writeheader(); writer.writerows(data["rows"])
    return Response(output.getvalue(), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=agentcrashlab-evaluation.csv"})


@app.get("/api/dashboard")
def dashboard() -> dict:
    data = evaluation_payload()
    distribution: dict[str, int] = {}
    for row in data["rows"]:
        if row["implementation"] == "reviewed":
            distribution[row["failure_type"]] = distribution.get(row["failure_type"], 0) + 1
    return {**data, "distribution": distribution, "recent_runs": recent_runs}
