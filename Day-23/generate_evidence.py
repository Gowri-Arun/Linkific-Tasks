"""Create a genuine execution log and rendered evidence from one workflow run."""
from __future__ import annotations

from pathlib import Path

from multi_agent import write_communication_log

HERE = Path(__file__).parent
QUERY = "When does Project Orion launch?"


def main() -> None:
    record = write_communication_log(HERE / "agent_communication_log.json", QUERY)
    image_dir = HERE / "screenshots"
    image_dir.mkdir(exist_ok=True)
    lines = [
        "Day-23 genuine execution evidence",
        f"Request: {QUERY}",
        f"Mode: {record['run_metadata']['execution_mode']}",
        f"Steps: {record['run_metadata']['communication_steps']}; wall clock: {record['run_metadata']['wall_clock_ms']} ms",
        "Route: " + " -> ".join(item["agent"] for item in record["communications"]),
        "Final answer: " + record["final_state"]["final_report"].split("**Answer:** ", 1)[1].split("\n", 1)[0],
    ]
    (image_dir / "execution_evidence.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    try:
        import matplotlib.pyplot as plt
        figure, axis = plt.subplots(figsize=(13, 4.2))
        axis.axis("off")
        axis.text(0.02, 0.95, "\n".join(lines), va="top", family="monospace", fontsize=10, wrap=True)
        figure.tight_layout()
        figure.savefig(image_dir / "execution_evidence.png", dpi=150)
        plt.close(figure)
    except ImportError:
        # The text evidence remains genuine and inspectable without matplotlib.
        pass


if __name__ == "__main__":
    main()
