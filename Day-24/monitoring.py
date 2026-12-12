"""Small thread-safe in-process request metrics."""
from __future__ import annotations

from threading import Lock


class Metrics:
    def __init__(self) -> None:
        self._lock = Lock()
        self.requests = 0
        self.errors = 0
        self.total_latency_ms = 0.0

    def record(self, latency_ms: float, failed: bool) -> None:
        with self._lock:
            self.requests += 1
            self.errors += int(failed)
            self.total_latency_ms += latency_ms

    def snapshot(self) -> dict[str, float | int]:
        with self._lock:
            return {"request_count": self.requests, "error_count": self.errors,
                    "average_latency_ms": round(self.total_latency_ms / self.requests, 3) if self.requests else 0.0}


metrics = Metrics()
