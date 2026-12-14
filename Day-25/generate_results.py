"""Generate CSV evidence and PNG charts without API calls or credentials."""
from __future__ import annotations

import csv
from pathlib import Path

from cost_router import MODELS, estimate_tokens, request_cost, route

ROOT = Path(__file__).parent
SOURCES = {
    "OpenAI": "https://platform.openai.com/docs/pricing",
    "Anthropic": "https://platform.claude.com/docs/en/about-claude/pricing",
    "Google": "https://ai.google.dev/gemini-api/docs/pricing",
    "Groq": "https://console.groq.com/docs/model/openai/gpt-oss-20b",
}
BENCHMARKS = {
    "OpenAI": ("unavailable", "No numeric speed or accuracy result recorded here; provider price-list review only."),
    "Anthropic": ("unavailable", "No numeric, reproducible speed or accuracy result recorded here; provider price-list review only."),
    "Google": ("unavailable", "No numeric, reproducible speed or accuracy result recorded here; provider model/pricing-page review only."),
    "Groq": ("MMLU 85.3%; SWE-Bench Verified 60.7%; AIME 2025 with tools 98.7%; MMMLU 75.7%",
             "Provider-published results; benchmark protocols and configurations are not controlled against other rows."),
}


def write_provider_csv() -> None:
    with (ROOT / "provider_comparison.csv").open("w", newline="", encoding="ascii") as file:
        writer = csv.DictWriter(file, fieldnames=["provider", "model_id", "input_usd_per_mtok", "output_usd_per_mtok", "speed", "speed_status", "accuracy", "accuracy_status", "benchmark_methodology", "source", "accessed"])
        writer.writeheader()
        for model in MODELS:
            speed = "1000 output tok/s" if model.provider == "Groq" else "not published in a common method"
            writer.writerow({"provider": model.provider, "model_id": model.model_id,
                             "input_usd_per_mtok": model.input_per_mtok, "output_usd_per_mtok": model.output_per_mtok,
                             "speed": speed, "speed_status": "published" if model.provider == "Groq" else "unavailable/non-comparable",
                             "accuracy": BENCHMARKS[model.provider][0], "accuracy_status": "published/non-comparable" if model.provider == "Groq" else "unavailable",
                             "benchmark_methodology": BENCHMARKS[model.provider][1] + " No live API benchmark. Groq speed is provider-published output throughput, not end-to-end latency.",
                             "source": SOURCES[model.provider], "accessed": "2026-12-14"})


def write_optimization_csv() -> list[dict[str, object]]:
    prompt = "Please summarize the following customer issue, identify the root cause, and propose two safe next actions with concise rationale. " * 18
    compressed = "Summarize the customer issue, identify the root cause, and propose two safe next actions with concise rationale."
    original_tokens, original_method = estimate_tokens(prompt)
    compressed_tokens, compressed_method = estimate_tokens(compressed)
    workloads = [(f"workload_{number:02d}", 120 + number * 40, 60 + (number % 4) * 20) for number in range(1, 11)]
    rows = []
    for name, input_tokens, output_tokens in workloads:
        max_latency = 500 if int(name[-2:]) % 3 == 0 else None
        selected = route(MODELS, input_tokens, output_tokens, max_latency_ms=max_latency)
        original_cost = request_cost(selected, input_tokens, output_tokens) if selected else None
        reduced_input = round(input_tokens * compressed_tokens / original_tokens)
        compressed_cost = request_cost(selected, reduced_input, output_tokens) if selected else None
        rows.append({"workload": name, "input_tokens": input_tokens, "output_tokens": output_tokens,
                     "max_latency_ms": max_latency or "", "selected_model": selected.model_id if selected else "no eligible model",
                     "request_cost_usd": f"{original_cost:.8f}" if original_cost is not None else "",
                     "compressed_input_tokens": reduced_input, "compressed_cost_usd": f"{compressed_cost:.8f}" if compressed_cost is not None else "",
                     "projected_savings_usd": f"{original_cost - compressed_cost:.8f}" if compressed_cost is not None else "",
                     "projected_original_usd_1k": f"{original_cost * 1_000:.4f}" if original_cost is not None else "",
                     "projected_original_usd_10k": f"{original_cost * 10_000:.4f}" if original_cost is not None else "",
                     "projected_original_usd_100k": f"{original_cost * 100_000:.4f}" if original_cost is not None else "",
                     "projected_compressed_usd_1k": f"{compressed_cost * 1_000:.4f}" if compressed_cost is not None else "",
                     "projected_compressed_usd_10k": f"{compressed_cost * 10_000:.4f}" if compressed_cost is not None else "",
                     "projected_compressed_usd_100k": f"{compressed_cost * 100_000:.4f}" if compressed_cost is not None else "",
                     "token_method": f"original {original_method}; compressed {compressed_method}",
                     "evidence_status": "projected; no API calls or quality experiment"})
    with (ROOT / "optimization_results.csv").open("w", newline="", encoding="ascii") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)
    return rows


def charts(rows: list[dict[str, object]]) -> None:
    import matplotlib.pyplot as plt
    destination = ROOT / "screenshots"; destination.mkdir(exist_ok=True)
    names = [model.provider for model in MODELS]
    costs = [request_cost(model, 1_000, 200) * 1000 for model in MODELS]
    plt.figure(figsize=(8, 4)); plt.bar(names, costs); plt.ylabel("USD per 1K requests (1K in / 200 out)"); plt.title("Provider comparison: published list-price projection"); plt.tight_layout(); plt.savefig(destination / "provider_comparison.png", dpi=160); plt.close()
    plt.figure(figsize=(8, 4)); plt.bar(names, costs); plt.ylabel("USD per 1K requests"); plt.title("Pricing trade-off (accuracy unavailable/non-comparable)"); plt.tight_layout(); plt.savefig(destination / "cost_accuracy_tradeoff.png", dpi=160); plt.close()
    labels = [str(row["workload"]) for row in rows]; base = [float(row["request_cost_usd"]) * 1000 for row in rows]; reduced = [float(row["compressed_cost_usd"]) * 1000 for row in rows]
    x = range(len(labels)); plt.figure(figsize=(10, 4)); plt.bar([i - .2 for i in x], base, .4, label="original"); plt.bar([i + .2 for i in x], reduced, .4, label="compressed"); plt.xticks(list(x), labels, rotation=35, ha="right"); plt.ylabel("USD per 1K requests"); plt.title("Projected prompt-compression savings"); plt.legend(); plt.tight_layout(); plt.savefig(destination / "optimization_comparison.png", dpi=160); plt.close()
    paired_path = ROOT / "paired_evaluation_analysis.csv"
    strict_path = ROOT / "constraint_preserving_evaluation.csv"
    if paired_path.exists() and strict_path.exists():
        with paired_path.open(newline="", encoding="utf-8") as file:
            paired = list(csv.DictReader(file))
        with strict_path.open(newline="", encoding="utf-8") as file:
            strict = list(csv.DictReader(file))
        labels = ["original\n(8 paired)", "naive\n(8 paired)", "constraint-preserving\n(5 separate)"]
        accuracy = [float(paired[0]["accuracy"]), float(paired[1]["accuracy"]), sum(int(row["correct"]) for row in strict) / len(strict)]
        plt.figure(figsize=(8, 4)); plt.bar(labels, accuracy); plt.ylim(0, 1); plt.ylabel("exact-match accuracy"); plt.title("Live prompt configurations (different denominators labelled)"); plt.tight_layout(); plt.savefig(destination / "live_prompt_configurations.png", dpi=160); plt.close()


if __name__ == "__main__":
    write_provider_csv(); charts(write_optimization_csv())
