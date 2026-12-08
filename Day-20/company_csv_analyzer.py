"""Schema-aware analytical CSV interface used by the company practical."""
from __future__ import annotations
import csv, statistics
from pathlib import Path
from tools import safe_path, result

def analyze(path: str, operation: str = "profile", column: str | None = None, group_by: str | None = None, aggregation: str = "mean"):
    try:
        target = safe_path(path)
        with target.open(encoding="utf-8", newline="") as handle: rows = list(csv.DictReader(handle))
        if not rows: return result(False, error="empty CSV")
        columns = list(rows[0])
        numeric = [c for c in columns if all(not r[c] or _numeric(r[c]) for r in rows)]
        schema = {c: ("number" if c in numeric else "string") for c in columns}
        suggestions = lambda value: sorted(columns, key=lambda c: _distance(value, c))[:3]
        if column and column not in columns: return result(False, error=f"unknown column '{column}'", suggestions=suggestions(column), schema=schema)
        if group_by and group_by not in columns: return result(False, error=f"unknown group column '{group_by}'", suggestions=suggestions(group_by), schema=schema)
        base = {"dimensions": {"rows": len(rows), "columns": len(columns)}, "schema": schema, "missing": {c: sum(not r[c] for r in rows) for c in columns}}
        if operation == "profile": return result(True, base)
        if operation == "describe":
            if column not in numeric: return result(False, error=f"'{column}' is not numeric", schema=schema)
            values = [float(r[column]) for r in rows if r[column]]
            return result(True, {**base, "statistics": {"column": column, "count": len(values), "mean": statistics.mean(values), "min": min(values), "max": max(values)}})
        if operation == "group":
            if column not in numeric: return result(False, error=f"aggregation '{aggregation}' requires numeric column '{column}'", schema=schema)
            if aggregation not in {"mean", "sum", "count"}: return result(False, error="aggregation must be mean, sum, or count")
            groups = {}
            for row in rows:
                if row[column]: groups.setdefault(row[group_by], []).append(float(row[column]))
            reduce = {"mean": statistics.mean, "sum": sum, "count": len}[aggregation]
            return result(True, {**base, "grouped": [{group_by: key, aggregation: reduce(values)} for key, values in groups.items()]})
        return result(False, error="operation must be profile, describe, or group")
    except (OSError, PermissionError) as exc: return result(False, error=str(exc))

def _numeric(value):
    try: float(value); return True
    except ValueError: return False
def _distance(a, b):
    return abs(len(a) - len(b)) + sum(x != y for x, y in zip(a, b))
