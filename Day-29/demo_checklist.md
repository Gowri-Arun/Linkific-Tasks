# Demo Checklist

## Before

- Run `python -m pytest tests -q` from `Day-29`.
- Run `python -m unittest -v test_failure_simulator; python evaluate.py` from `Day-28`.
- Start `python -m uvicorn app:app --reload --port 8000` from `Day-29`.
- Open `http://127.0.0.1:8000` and confirm `Local engine online`.
- Keep the terminal visible for the API evidence if helpful.

## During

- Show the overview and state that metrics are deterministic controlled-fixture results.
- Run normal execution.
- Run a recoverable timeout with one retry and inspect its trace.
- Run unrecoverable tool failure with one retry and show `retries_exhausted`.
- Re-run the evaluation and apply a failure-type filter.
- Download CSV or JSON and identify the baseline/reviewed rows.

## Fallback

- If the UI cannot start, run `python Day-28/integration_demo.py` and `python Day-28/evaluate.py` from the repository root.
- If browser capture is unavailable, take manual screenshots after each named section: Overview, Failure Playground, Execution Trace, Evaluation Lab, Architecture, terminal test output.
- Do not present the evaluation as production reliability data.
