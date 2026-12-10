# Day 22 - Multi-Agent Document Research Assistant

An offline-first extension of the Day-17 document RAG concept. Five LangGraph agents collaborate over typed shared state to research fixture documents, critique source quality, retry bounded failures, and write only evidence-grounded reports.

## Setup and Run

```bash
cd Day-22
python -m pip install -r requirements.txt
python -m pytest -q
python evaluate.py
python -m jupyter nbconvert --to notebook --execute multi_agent_workflow.ipynb --inplace
```

Example:

```bash
python -c "from multi_agent import run_research; print(run_research('When does Project Orion launch?')['final_report'])"
```

## Architecture

`Coordinator -> Research Agent -> Analyzer -> Critic` is the standard path. Critic approval routes to Writer. Rejection feeds its structured feedback to Research Agent; after two retries, Fallback returns a cited-evidence-free abstention. See `workflow_diagram.mmd`, `responsibility_matrix.md`, and `architecture_notes.md`.

The default model mode is `offline-deterministic-extractive (live Sarvam not_run)`. It uses the reproducible `sample_data/` fixture and preserves Day-17-compatible source references. This is simulated reasoning/routing, not evidence that a live LLM reasoned. A real production version can replace `LocalDocumentRetriever` with Day-17's Chroma retriever while retaining the same state and citation contract.

### Optional Sarvam Roles

Day-22 optionally calls Day-20's cost-gated `live_sarvam_call` for Coordinator planning, Analyzer commentary, Critic rejection, and Writer wording. It is disabled unless **both** flags are explicitly set: `DAY22_ENABLE_LIVE_LLM=1` and Day-20's `ALLOW_LIVE_SARVAM=1`, with a configured Sarvam key. Role replies must be JSON matching a role-specific schema; malformed replies are ignored. The current verified execution was offline: live inference is **not_run**, not a claimed result. Writer still owns source labels and accepts model wording only when it appears verbatim in retrieved evidence.

## Evaluation

`evaluation_results.csv` contains 12 cases for each workflow: six supported questions, ambiguous/insufficient questions, a recoverable tool failure, retry exhaustion, and invalid retrieval output. Actual current results from `python evaluate.py`:

| Workflow | Correctness | Citation validity | Abstention correctness | Recoverable failure recovered | Retry exhaustion correct | Median latency | Average agent executions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Linear | 83.3% | 100.0% | 83.3% | False | False | 1.021 ms | 1.00 |
| Multi-agent | 100.0% | 100.0% | 100.0% | True | True | 38.965 ms | 7.75 |

Recovery and intentional retry exhaustion are reported separately: recovery must answer after one transient failure; exhaustion must abstain after three failures. Timings vary by machine. The dataset intentionally does not claim live-model quality.

## Limitations

- The fixture retriever is lexical and small; it is not a full Chroma benchmark.
- The shared workflow has no persistent checkpoints or user authentication.
- An LLM integration requires output schemas, cost limits, safety review, and production monitoring.
