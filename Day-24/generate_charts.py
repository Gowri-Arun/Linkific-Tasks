"""Render charts from the verified readiness and benchmark summary values."""
from pathlib import Path

import matplotlib.pyplot as plt


OUTPUT = Path(__file__).parent / "screenshots"


def main() -> None:
    plt.figure(figsize=(6, 4))
    bars = plt.bar(["Baseline", "Enhanced"], [50.0, 100.0], color=["#8c564b", "#2ca02c"])
    plt.ylim(0, 100)
    plt.ylabel("Checklist readiness score (%)")
    plt.title("Day-24 Readiness Comparison")
    for bar, value in zip(bars, [50.0, 100.0]):
        plt.text(bar.get_x() + bar.get_width() / 2, value + 2, f"{value:.1f}%", ha="center")
    plt.tight_layout()
    plt.savefig(OUTPUT / "readiness_comparison.png", dpi=150)
    plt.close()

    plt.figure(figsize=(6, 4))
    bars = plt.bar(["Median", "p95"], [39.835, 140.718], color=["#1f77b4", "#ff7f0e"])
    plt.ylabel("Latency (ms)")
    plt.title("Day-24 Local API Latency (20 requests)")
    for bar, value in zip(bars, [39.835, 140.718]):
        plt.text(bar.get_x() + bar.get_width() / 2, value + 3, f"{value:.3f}", ha="center")
    plt.tight_layout()
    plt.savefig(OUTPUT / "api_latency.png", dpi=150)


if __name__ == "__main__":
    main()
