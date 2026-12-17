# Simulated Pull Request: ACL-03 Failure Simulation and Recovery Module

## Feature summary

Adds a standard-library-only, deterministic local simulator for a small AI-agent tool workflow. It injects API timeout, tool execution failure, and invalid-response fixtures, applies bounded retries, produces structured execution logs, and stops gracefully after retry exhaustion.

This document is a simulated pull-request artifact for the Day-28 exercise. No pull request was opened, reviewed, approved, or merged.

## Changes

- Added the initial working baseline in `failure_simulator_v1.py`.
- Added the self-reviewed implementation in `failure_simulator.py` with typed scenario inputs and lifecycle traces.
- Added an agent integration demonstration, deterministic 16-scenario evaluator, unit tests, CSV result report, and generated SVG evidence.
- Kept all artifacts local to `Day-28/`; no external APIs, model downloads, or dependencies are used.

## Testing evidence

- `python -m unittest -v test_failure_simulator` runs seven deterministic unit tests.
- `python evaluate.py` evaluates 16 scenarios per implementation and writes `evaluation_results.csv`.
- `python integration_demo.py` demonstrates recovery after a synthetic timeout.
- `python generate_evidence.py` regenerates all SVG evidence from local execution.

## Integration considerations

- This is a lightweight simulated workflow, not LangGraph/FastAPI/SQLite integration from the longer-term Day-27 proposal.
- Timeout simulation emits an outcome immediately; it intentionally does not sleep or cancel live requests.
- Production integration would need a real tool adapter interface, correlation IDs, policy-specific retry rules, redaction, persistence, and approved observability controls.
