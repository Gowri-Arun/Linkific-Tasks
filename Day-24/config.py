"""Validated environment configuration for the offline API."""
from __future__ import annotations

import os
from dataclasses import dataclass


def _positive_int(name: str, default: int) -> int:
    value = os.getenv(name, str(default))
    try:
        parsed = int(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer") from exc
    if parsed < 1:
        raise ValueError(f"{name} must be at least 1")
    return parsed


@dataclass(frozen=True)
class Settings:
    service_name: str = "day-24-multi-agent-api"
    max_query_length: int = 500
    external_llm_enabled: bool = False

    @classmethod
    def from_env(cls) -> "Settings":
        enabled = os.getenv("EXTERNAL_LLM_ENABLED", "false").lower()
        if enabled not in {"true", "false"}:
            raise ValueError("EXTERNAL_LLM_ENABLED must be true or false")
        return cls(
            service_name=os.getenv("SERVICE_NAME", cls.service_name),
            max_query_length=_positive_int("MAX_QUERY_LENGTH", 500),
            external_llm_enabled=enabled == "true",
        )
