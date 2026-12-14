from cost_router import Model, request_cost
from live_evaluation import constraint_preserving_prompt, correct, normalize_answer


def test_constraint_preserving_prompt_keeps_required_instructions():
    prompt = constraint_preserving_prompt("Extract customer=x")
    assert "only the answer" in prompt
    assert "no explanation" in prompt
    assert "valid JSON" in prompt
    assert "exactly the requested keys and value types" in prompt
    assert "Extract customer=x" in prompt


def test_answer_normalization_only_removes_code_fences():
    assert normalize_answer("```json\n{\"x\": 1}\n```") == '{"x": 1}'
    assert correct("```json\n{\"x\": 1}\n```", {"x": 1}, "json")


def test_cost_calculation_is_deterministic():
    assert request_cost(Model("x", "x", 0.1, 0.5), 1000, 100) == 0.00015
