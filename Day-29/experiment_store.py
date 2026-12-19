"""SQLite persistence for AgentCrashLab experiments."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "agentcrashlab.db"


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS experiments (
            experiment_id TEXT PRIMARY KEY,
            created_at TEXT NOT NULL,
            config_json TEXT NOT NULL,
            baseline_json TEXT NOT NULL,
            safeguarded_json TEXT NOT NULL,
            diagnostics_json TEXT NOT NULL
        )
        """
    )
    return conn


def save_experiment(
    experiment_id: str,
    config: dict,
    baseline: dict,
    safeguarded: dict,
    diagnostics: dict,
) -> dict:
    """Persist an experiment record to SQLite."""
    created_at = datetime.now(timezone.utc).isoformat()
    with _connect() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO experiments
            (experiment_id, created_at, config_json, baseline_json, safeguarded_json, diagnostics_json)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                experiment_id,
                created_at,
                json.dumps(config),
                json.dumps(baseline),
                json.dumps(safeguarded),
                json.dumps(diagnostics),
            ),
        )
    return {
        "experiment_id": experiment_id,
        "created_at": created_at,
        "config": config,
        "baseline": baseline,
        "safeguarded": safeguarded,
        "diagnostics": diagnostics,
    }


def get_experiment(experiment_id: str) -> dict | None:
    """Retrieve a single experiment by ID."""
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM experiments WHERE experiment_id = ?", (experiment_id,)
        ).fetchone()
    if row is None:
        return None
    return {
        "experiment_id": row["experiment_id"],
        "created_at": row["created_at"],
        "config": json.loads(row["config_json"]),
        "baseline": json.loads(row["baseline_json"]),
        "safeguarded": json.loads(row["safeguarded_json"]),
        "diagnostics": json.loads(row["diagnostics_json"]),
    }


def list_experiments(limit: int = 20) -> list[dict]:
    """List recent experiments with summary metadata."""
    with _connect() as conn:
        rows = conn.execute(
            "SELECT experiment_id, created_at, config_json, baseline_json, safeguarded_json "
            "FROM experiments ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
    summaries = []
    for row in rows:
        cfg = json.loads(row["config_json"])
        base = json.loads(row["baseline_json"])
        safe = json.loads(row["safeguarded_json"])
        summaries.append(
            {
                "experiment_id": row["experiment_id"],
                "created_at": row["created_at"],
                "query": cfg.get("query", ""),
                "target_node": cfg.get("target_node", ""),
                "failure_type": cfg.get("failure_type", ""),
                "baseline_status": base.get("status", ""),
                "safeguarded_status": safe.get("status", ""),
            }
        )
    return summaries
