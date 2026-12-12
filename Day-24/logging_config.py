"""JSON logging setup used by the HTTP middleware."""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone


logger = logging.getLogger("day24")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
logger.setLevel(logging.INFO)
logger.propagate = False


def log_request(request_id: str, method: str, path: str, status: int, duration_ms: float) -> None:
    logger.info(json.dumps({"timestamp": datetime.now(timezone.utc).isoformat(), "severity": "INFO",
                           "request_id": request_id, "method": method, "path": path,
                           "status": status, "duration_ms": round(duration_ms, 3)}))
