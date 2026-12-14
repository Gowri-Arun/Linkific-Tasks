"""Reproducible token-cost estimates and constraint-based model routing."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class Model:
    provider: str
    model_id: str
    input_per_mtok: float
    output_per_mtok: float
    accuracy: float | None = None
    latency_ms: float | None = None
    metric_status: str = "published"


MODELS = (
    Model("OpenAI", "gpt-5.4-mini", 0.75, 4.50),
    Model("Anthropic", "claude-haiku-5-5", 0.10, 0.50),
    Model("Google", "gemini-3.5-flash-lite", 0.30, 2.50),
    # 1,000 published output tokens/second; 200 ms is derived for 200 output tokens.
    Model("Groq", "openai/gpt-oss-20b", 0.17, 0.36, latency_ms=200.0,
          metric_status="published pricing; latency derived from published throughput"),
)


def request_cost(model: Model, input_tokens: int, output_tokens: int) -> float:
    """Return USD token cost; negative token counts are invalid."""
    if input_tokens < 0 or output_tokens < 0:
        raise ValueError("token counts must be non-negative")
    return (input_tokens * model.input_per_mtok + output_tokens * model.output_per_mtok) / 1_000_000


def estimate_tokens(text: str) -> tuple[int, str]:
    """Use tiktoken if installed, otherwise a transparent whitespace approximation."""
    try:
        import tiktoken  # type: ignore
        return len(tiktoken.get_encoding("o200k_base").encode(text)), "measured: o200k_base"
    except ImportError:
        return max(1, round(len(text.split()) * 1.3)), "estimated: 1.3 tokens/whitespace word"


def route(models: Iterable[Model], input_tokens: int, output_tokens: int,
          min_accuracy: float | None = None, max_latency_ms: float | None = None) -> Model | None:
    """Choose the least expensive model satisfying every supplied, known constraint."""
    eligible = []
    for model in models:
        if min_accuracy is not None and (model.accuracy is None or model.accuracy < min_accuracy):
            continue
        if max_latency_ms is not None and (model.latency_ms is None or model.latency_ms > max_latency_ms):
            continue
        eligible.append(model)
    return min(eligible, key=lambda item: request_cost(item, input_tokens, output_tokens), default=None)


def cost_per_correct(model: Model, input_tokens: int, output_tokens: int) -> float | None:
    """Only defined when accuracy comes from a compatible evaluation."""
    if model.accuracy is None or model.accuracy <= 0:
        return None
    return request_cost(model, input_tokens, output_tokens) / model.accuracy
