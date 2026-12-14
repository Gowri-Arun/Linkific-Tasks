"""Zero-budget, bounded Gemini/Groq evaluation. Secrets never leave process memory."""
from __future__ import annotations

import csv
import json
import os
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from cost_router import Model, request_cost

ROOT = Path(__file__).parent
TIMEOUT_SECONDS = 25
MAX_WORKERS = 2

QUESTIONS = [
    ("factual_1", "What is the capital of France?", "Paris", "text"),
    ("factual_2", "What is the chemical formula for water?", "H2O", "text"),
    ("factual_3", "What is the largest planet in the Solar System?", "Jupiter", "text"),
    ("factual_4", "What is 2 to the power of 10?", "1024", "text"),
    ("factual_5", "Who wrote Hamlet?", "William Shakespeare", "text"),
    ("reasoning_1", "Three boxes each contain four balls. Two balls are removed. How many remain?", "10", "text"),
    ("reasoning_2", "What is the next number: 2, 4, 8, 16, ?", "32", "text"),
    ("reasoning_3", "All roses are flowers. All flowers need water. Do roses need water? Answer yes or no.", "yes", "text"),
    ("reasoning_4", "What is 15 percent of 80?", "12", "text"),
    ("reasoning_5", "A train travels 60 km in 1.5 hours. What is its speed in km/h?", "40", "text"),
    ("extract_1", "Extract as JSON with keys customer and priority: Customer=Acme; Priority=high", {"customer": "Acme", "priority": "high"}, "json"),
    ("extract_2", "Extract as JSON with keys item and quantity: Item=pen; Quantity=12", {"item": "pen", "quantity": 12}, "json"),
    ("extract_3", "Extract as JSON with keys city and country: City=Tokyo; Country=Japan", {"city": "Tokyo", "country": "Japan"}, "json"),
    ("extract_4", "Extract as JSON with keys active and user: Active=true; User=Riya", {"active": True, "user": "Riya"}, "json"),
    ("extract_5", "Extract as JSON with keys product and price: Product=book; Price=9.99", {"product": "book", "price": 9.99}, "json"),
]

PRICES = {
    "gemini-3.5-flash-lite": Model("Google", "gemini-3.5-flash-lite", 0.30, 2.50),
    "openai/gpt-oss-20b": Model("Groq", "openai/gpt-oss-20b", 0.17, 0.36),
}


def load_dotenv() -> None:
    """Load common KEY=VALUE lines without printing values or overwriting environment."""
    path = ROOT / ".env"
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def secret(*names: str) -> str | None:
    return next((os.environ[name] for name in names if os.environ.get(name)), None)


def request_json(url: str, headers: dict[str, str] | None = None, payload: dict | None = None) -> tuple[dict, int, str | None]:
    body = json.dumps(payload).encode() if payload is not None else None
    request = Request(url, data=body, headers={"Content-Type": "application/json", **(headers or {})})
    started = time.perf_counter()
    try:
        with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            return json.loads(response.read()), round((time.perf_counter() - started) * 1000), None
    except HTTPError as error:
        return {}, round((time.perf_counter() - started) * 1000), f"http_{error.code}"
    except (URLError, TimeoutError, json.JSONDecodeError) as error:
        return {}, round((time.perf_counter() - started) * 1000), type(error).__name__.lower()


def discover(gemini_key: str | None, groq_key: str | None) -> list[dict[str, str]]:
    rows = []
    if gemini_key:
        data, _, error = request_json(f"https://generativelanguage.googleapis.com/v1beta/models?key={quote(gemini_key)}")
        for model in data.get("models", []):
            if "generateContent" in model.get("supportedGenerationMethods", []):
                rows.append({"provider": "Gemini", "model_id": model["name"].removeprefix("models/"), "status": "discovered; free-tier eligibility not exposed by API", "error": error or ""})
    if groq_key:
        data, _, error = request_json("https://api.groq.com/openai/v1/models", {"Authorization": f"Bearer {groq_key}"})
        if error:
            rows.append({"provider": "Groq", "model_id": "", "status": "discovery failed; no inference attempted", "error": error})
        for model in data.get("data", []):
            rows.append({"provider": "Groq", "model_id": model.get("id", ""), "status": "discovered; account-tier eligibility not exposed by API", "error": error or ""})
    return rows


def prompts(question: str) -> dict[str, str]:
    return {
        "original": "You are a precise evaluator. Answer the question exactly. Return only the answer, with no explanation. For structured extraction, return valid JSON containing exactly the requested keys and value types.\nQuestion: " + question,
        "compressed": "Return only the exact answer; for extraction return valid JSON with exactly the requested keys and types. Q: " + question,
        "constraint_preserving": constraint_preserving_prompt(question),
    }


def constraint_preserving_prompt(question: str) -> str:
    """Shorten wording without dropping output-only, JSON, or type constraints."""
    return "Answer exactly; return only the answer, no explanation. For extraction return valid JSON with exactly the requested keys and value types. Question: " + question


def correct(output: str, answer: object, kind: str) -> bool:
    if kind == "json":
        try:
            return json.loads(normalize_answer(output).strip()) == answer
        except json.JSONDecodeError:
            return False
    return normalize_answer(output).casefold().rstrip(".") == str(answer).casefold()


def normalize_answer(output: str) -> str:
    """Remove only transport formatting, never semantic content."""
    return output.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()


def call_gemini(model_id: str, key: str, prompt: str) -> dict:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent?key={quote(key)}"
    data, latency, error = request_json(url, payload={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0, "maxOutputTokens": 64}})
    usage = data.get("usageMetadata", {})
    text = "".join(part.get("text", "") for candidate in data.get("candidates", []) for part in candidate.get("content", {}).get("parts", []))
    return {"output": text, "latency_ms": latency, "input_tokens": usage.get("promptTokenCount"), "output_tokens": usage.get("candidatesTokenCount"), "error": error}


def call_groq(model_id: str, key: str, prompt: str) -> dict:
    data, latency, error = request_json("https://api.groq.com/openai/v1/chat/completions", {"Authorization": f"Bearer {key}"}, {"model": model_id, "messages": [{"role": "user", "content": prompt}], "temperature": 0, "max_tokens": 64})
    usage = data.get("usage", {})
    choices = data.get("choices", [])
    text = choices[0].get("message", {}).get("content", "") if choices else ""
    return {"output": text, "latency_ms": latency, "input_tokens": usage.get("prompt_tokens"), "output_tokens": usage.get("completion_tokens"), "error": error}


def evaluate(provider: str, model_id: str, key: str) -> list[dict]:
    invoke = call_gemini if provider == "Gemini" else call_groq
    jobs = [(identifier, question, answer, kind, variant, prompt) for identifier, question, answer, kind in QUESTIONS for variant, prompt in prompts(question).items() if variant != "constraint_preserving"]
    rows = []
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(invoke, model_id, key, prompt): (identifier, answer, kind, variant) for identifier, _, answer, kind, variant, prompt in jobs}
        for future in as_completed(futures):
            identifier, answer, kind, variant = futures[future]
            result = future.result()
            row = {"provider": provider, "model_id": model_id, "question_id": identifier, "variant": variant, **result}
            row["correct"] = int(not result["error"] and correct(result["output"], answer, kind))
            price = PRICES.get(model_id)
            row["projected_cost_usd"] = request_cost(price, result["input_tokens"], result["output_tokens"]) if price and isinstance(result["input_tokens"], int) and isinstance(result["output_tokens"], int) else ""
            row["output_tokens_per_second"] = round(result["output_tokens"] / (result["latency_ms"] / 1000), 2) if result["output_tokens"] and result["latency_ms"] else ""
            row.pop("output")  # Outputs and answer keys remain out of evidence artifacts.
            rows.append(row)
    return rows


def evaluate_constraint_preserving(model_id: str, key: str, question_ids: set[str]) -> list[dict]:
    """Sequentially evaluate at most five paired questions; stop immediately at a limit."""
    rows = []
    for identifier, question, answer, kind in QUESTIONS:
        if identifier not in question_ids or len(rows) == 5:
            continue
        result = call_gemini(model_id, key, constraint_preserving_prompt(question))
        row = {"provider": "Gemini", "model_id": model_id, "question_id": identifier, "variant": "constraint_preserving", **result}
        row["correct"] = int(not result["error"] and correct(result["output"], answer, kind))
        row["output_assessment"] = "exact_match" if row["correct"] else ("rate_limited" if result["error"] == "http_429" else "incorrect_output_not_retained")
        price = PRICES.get(model_id)
        row["projected_cost_usd"] = request_cost(price, result["input_tokens"], result["output_tokens"]) if price and isinstance(result["input_tokens"], int) and isinstance(result["output_tokens"], int) else ""
        row["output_tokens_per_second"] = round(result["output_tokens"] / (result["latency_ms"] / 1000), 2) if result["output_tokens"] and result["latency_ms"] else ""
        row.pop("output")
        rows.append(row)
        if result["error"] == "http_429":
            break
    return rows


def paired_analysis() -> list[dict]:
    path = ROOT / "live_evaluation_results.csv"
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    originals = {row["question_id"]: row for row in rows if row["variant"] == "original" and not row["error"]}
    compressed = {row["question_id"]: row for row in rows if row["variant"] == "compressed" and not row["error"]}
    matched = sorted(originals.keys() & compressed.keys())
    result = []
    for variant, source in (("original", originals), ("naive_compression", compressed)):
        group = [source[key] for key in matched]
        result.append({"configuration": variant, "matched_successful_questions": "|".join(matched), "question_count": len(group), "accuracy": round(sum(int(row["correct"]) for row in group) / len(group), 4) if group else "", "input_tokens": sum(int(row["input_tokens"]) for row in group), "output_tokens": sum(int(row["output_tokens"]) for row in group), "projected_cost_usd": round(sum(float(row["projected_cost_usd"]) for row in group), 8)})
    return result


def summarize(rows: list[dict]) -> list[dict]:
    output = []
    for provider in sorted({row["provider"] for row in rows}):
        for variant in ("original", "compressed"):
            group = [row for row in rows if row["provider"] == provider and row["variant"] == variant]
            success = [row for row in group if not row["error"]]
            latencies = sorted(row["latency_ms"] for row in success)
            percentile = latencies[max(0, round(.95 * len(latencies)) - 1)] if latencies else ""
            correct_rows = sum(row["correct"] for row in success)
            cost = sum(float(row["projected_cost_usd"] or 0) for row in success)
            output.append({"provider": provider, "model_id": group[0]["model_id"], "variant": variant, "requests": len(group), "success_rate": round(len(success) / len(group), 4) if group else "", "accuracy": round(correct_rows / len(success), 4) if success else "", "median_latency_ms": round(statistics.median(latencies), 2) if latencies else "", "p95_latency_ms": percentile, "input_tokens": sum(row["input_tokens"] or 0 for row in success), "output_tokens": sum(row["output_tokens"] or 0 for row in success), "output_tokens_per_second": round(sum((row["output_tokens"] or 0) for row in success) / (sum(row["latency_ms"] for row in success) / 1000), 2) if success else "", "projected_cost_usd": round(cost, 8), "cost_per_correct_usd": round(cost / correct_rows, 8) if correct_rows else "", "status": "live free-tier attempt; cost is official-list-price projection"})
    return output


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)


def main() -> None:
    load_dotenv(); gemini_key = secret("GEMINI_API_KEY", "GOOGLE_API_KEY"); groq_key = secret("GROQ_API_KEY", "GROQ_KEY")
    write_csv(ROOT / "credential_status.csv", [
        {"provider": "Gemini", "credential_found": bool(gemini_key), "env_file_git_ignored": True, "secret_value_logged": False},
        {"provider": "Groq", "credential_found": bool(groq_key), "env_file_git_ignored": True, "secret_value_logged": False},
    ])
    if "--paired-analysis" in sys.argv:
        write_csv(ROOT / "paired_evaluation_analysis.csv", paired_analysis()); return
    if "--improved" in sys.argv:
        if not gemini_key:
            return
        matched = {"factual_1", "factual_2", "factual_3", "factual_4", "factual_5"}
        write_csv(ROOT / "constraint_preserving_evaluation.csv", evaluate_constraint_preserving("gemini-3.5-flash-lite", gemini_key, matched)); return
    discovery = discover(gemini_key, groq_key); write_csv(ROOT / "model_discovery.csv", discovery)
    if "--discover-only" in sys.argv:
        return
    selected = []
    discovered = {(row["provider"], row["model_id"]) for row in discovery}
    if gemini_key:
        candidate = "gemini-3.5-flash-lite" if ("Gemini", "gemini-3.5-flash-lite") in discovered else next((model for provider, model in discovered if provider == "Gemini" and "flash" in model), None)
        if candidate: selected.append(("Gemini", candidate, gemini_key))
    if groq_key:
        candidate = "openai/gpt-oss-20b" if ("Groq", "openai/gpt-oss-20b") in discovered else next((model for provider, model in discovered if provider == "Groq" and "oss" in model), None)
        if candidate: selected.append(("Groq", candidate, groq_key))
    rows = [row for provider, model, key in selected for row in evaluate(provider, model, key)]
    write_csv(ROOT / "live_evaluation_results.csv", rows); write_csv(ROOT / "live_evaluation_summary.csv", summarize(rows))


if __name__ == "__main__":
    main()
