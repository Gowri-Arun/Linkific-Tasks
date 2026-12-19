# AgentCrashLab — 70-Second CTO Demonstration Script

## Startup Command
```powershell
uvicorn app:app --host 127.0.0.1 --port 8000 --app-dir Day-29
```
Open `http://127.0.0.1:8000` in your browser.

---

## 0:00 – 0:15 | Platform Overview
- Point out the **Experiment Lab** 3-panel engineering workspace:
  - Left: Fault Configuration & CTO Demo Presets
  - Center: Interactive 5-stage **Day-19 LangGraph RAG** workflow graph & Baseline vs Safeguarded comparison
  - Right: Root Cause Diagnosis, Node Inspector, and Execution Timeline

## 0:15 – 0:40 | Scenario 1: Transient Timeout Recovery
1. Click **"1. Transient Timeout Recovery"** in the left panel.
2. Explain what just ran:
   - **Baseline (Safeguards Off)**: `tool_retrieval` failed on attempt 1 due to an injected `api_timeout`, halting the workflow at 2/5 stages.
   - **Safeguarded (Retries + Validation)**: Detected the timeout, retried within `max_retries=2`, recovered on attempt 2, validated the retrieved evidence, and generated the grounded answer (`Project Orion launches on 15 October 2026.`).
3. Click **`tool_retrieval`** in the workflow graph to show the **Node Inspector** (inputs, outputs, error details, retry history, and recovery decision).

## 0:40 – 0:55 | Scenario 2: Persistent Failure Containment
1. Click **"2. Persistent Failure Containment"**.
2. Show that when `persistent_failure` occurs across all attempts, **Safeguarded** mode exhausts its 2 retries and **terminates gracefully** (`graceful_termination`) instead of emitting a fabricated or invalid response.

## 0:55 – 1:10 | Reproducibility & Evaluation
1. Click **Export JSON** or **Replay** in the top bar to demonstrate deterministic reproducibility.
2. Switch to the **Evaluation** tab in the left sidebar to show the 7-scenario Day-19 LangGraph regression suite (100% safeguarded execution correctness, separated from historical Day-28 simulator metrics).
