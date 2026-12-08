# Workflow Notes

`workflow.run_steps` bounds every chain to three tools and records tool, validated arguments, decision, status, reason, and latency. It stops immediately after a rejected guard decision or failed tool output.

Demonstrated chains:

- `database_to_calculator`: read-only sales query then arithmetic.
- `file_to_analyzer_to_email`: allowed CSV read, analysis, explicitly confirmed simulated email.
- `weather_to_email`: resolved Open-Meteo location then explicitly confirmed simulated email.

When weather or file reading fails, `dependency_ok` becomes false and the following email is rejected with `upstream tool failed; dependent action blocked`. This is measured as **failure containment**, not failure propagation: the metric counts successful prevention of a downstream action. The company practical permits grouping numeric measures by categorical columns (for example, `revenue` by `region`) and rejects aggregating non-numeric columns such as `owner` with `mean`.
