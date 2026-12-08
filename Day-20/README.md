# Day 20: Reliable AI Function Calling

CPU-friendly, sandboxed function-calling experiment with eight tools and an intent-aware execution guard. Sarvam officially supports native `tools`/`tool_choice` calls through its chat API, and `function_calling.py` now exposes its native payload. The configured Sarvam credential was not invoked because live calls may incur charges; `live_sarvam_call()` requires explicit `ALLOW_LIVE_SARVAM=1` approval.

## Run

```powershell
cd Day-20
python evaluate.py
python -m pytest -q
```

`python evaluate.py` regenerates `evaluation_results.csv`, `evaluation_summary.json`, and `plots/`. No credentials are needed for the reproducible fallback evaluation. Network-backed Weather and DuckDuckGo calls have bounded timeouts.

## Layout

- `tools.py`: centralized registry, schemas, consistent `{ok,data,error}` results, and all eight tools.
- `execution_guard.py`: EXECUTE, CLARIFY, ABSTAIN, REJECT decisions enforced in code.
- `workflow.py`: maximum-three-step validated chains with per-step trace and failure containment.
- `company_csv_analyzer.py`: schema-aware CSV practical.
- `evaluate.py`: 40 labelled main cases plus 15 independent held-out cases. Labels are separate from deterministic router outputs; both configurations receive the same output.

Tools only read `sample_data/`; SQLite is URI read-only and accepts one `SELECT`; email is always simulated; no real mail is sent. Current main decision accuracy is 28/40 baseline and 30/40 enhanced. Held-out tool selection is 4/15 for both due to the intentionally limited fallback router, so these are not LLM quality claims. `evaluation_summary.json` distinguishes 100-repeat guard-only timing from 20-repeat local end-to-end workflow timing.

## Live Sarvam Verification

Native function calling is supported by the installed Sarvam SDK and uses `sarvam-105b`, the least-cost compatible configured model (₹10/M input and ₹25/M output). The account's remaining credits are only documented as visible in the authenticated dashboard; no non-chargeable balance endpoint was available. No API requests were sent because that prerequisite could not be verified. `live_function_calling_results.csv` records the six planned scenarios separately and is not combined with deterministic metrics. See `function_calling_documentation.md` and `workflow_notes.md`.
