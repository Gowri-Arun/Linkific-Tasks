import pytest

from cost_router import MODELS, Model, cost_per_correct, request_cost, route


def test_request_cost_uses_both_token_types():
    model = Model("X", "x", 1.0, 2.0)
    assert request_cost(model, 1_000_000, 500_000) == 2.0


def test_negative_tokens_are_rejected():
    with pytest.raises(ValueError):
        request_cost(MODELS[0], -1, 1)


def test_router_picks_lowest_cost_eligible_model():
    assert route(MODELS, 1000, 100).model_id == "claude-haiku-5-5"


def test_router_respects_latency_and_missing_latency_is_not_eligible():
    assert route(MODELS, 1000, 100, max_latency_ms=500).provider == "Groq"


def test_router_returns_none_when_accuracy_data_is_missing():
    assert route(MODELS, 1000, 100, min_accuracy=0.8) is None


def test_cost_per_correct_is_none_without_comparable_accuracy():
    assert cost_per_correct(MODELS[0], 1000, 100) is None


def test_router_fallback_when_nothing_meets_constraints():
    assert route(MODELS, 1000, 100, max_latency_ms=10) is None
