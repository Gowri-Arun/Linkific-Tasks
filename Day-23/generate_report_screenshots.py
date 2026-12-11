"""Render report-ready PNG evidence from the real Day-23 run and pytest output."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import matplotlib.pyplot as plt

HERE = Path(__file__).parent
ROOT = HERE.parent
SCREENSHOTS = HERE / "screenshots"
NAVY = "#0f2747"
TEXT = "#1f2937"


def render(path: Path, heading: str, lines: list[str], height: float) -> None:
    """Use a wide, high-DPI white canvas with wrapping-free monospace evidence."""
    figure, axis = plt.subplots(figsize=(18, height), facecolor="white")
    axis.axis("off")
    axis.text(0.025, 0.965, heading, va="top", color=NAVY, fontsize=21, fontweight="bold")
    axis.text(0.025, 0.89, "\n".join(lines), va="top", color=TEXT, fontsize=10.5, family="monospace", linespacing=1.45)
    figure.savefig(path, dpi=180, facecolor="white", bbox_inches="tight", pad_inches=0.35)
    plt.close(figure)


def state_lines(record: dict) -> list[str]:
    final = record["final_state"]
    lines = [
        f"User query: {record['run_metadata']['query']}",
        f"Execution mode: {record['run_metadata']['execution_mode']}",
        f"Actual sequence ({record['run_metadata']['communication_steps']} steps): "
        + " -> ".join(item["agent"] for item in record["communications"]),
        "",
        "NODE STATE TRANSITIONS (input fields -> output delta / key resulting state)",
    ]
    for event in record["communications"]:
        before = event["input_state"]
        delta = event["output_delta"]
        after = event["state_after"]
        input_keys = ", ".join(before.keys())
        delta_keys = ", ".join(delta.keys())
        evidence_count = len(after.get("evidence", []))
        key = f"attempt={after.get('attempt_counter', '-')}, evidence={evidence_count}"
        if "critic_verdict" in after:
            key += f", verdict={after['critic_verdict']}"
        if "analysis" in delta:
            key += f", analysis={delta['analysis']}"
        if "final_report" in delta:
            key += ", final_report=written"
        lines.extend([
            f"{event['step']}. {event['agent'].upper()}",
            f"   input state:  {input_keys}",
            f"   output delta: {delta_keys}",
            f"   state after:  {key}",
        ])
    lines.extend([
        "",
        "FINAL RESPONSE",
        final["final_report"].replace("\n", " | "),
        f"Wall-clock execution: {record['run_metadata']['wall_clock_ms']} ms",
    ])
    return lines


def run_tests(label: str, command: list[str], cwd: Path) -> tuple[str, subprocess.CompletedProcess[str]]:
    completed = subprocess.run(command, cwd=cwd, text=True, capture_output=True, check=False)
    output = (completed.stdout + completed.stderr).strip() or "(pytest produced no output)"
    return label, completed, output


def main() -> None:
    SCREENSHOTS.mkdir(exist_ok=True)
    record = json.loads((HERE / "agent_communication_log.json").read_text(encoding="utf-8"))
    render(SCREENSHOTS / "communication_state_transitions.png", "Day-23: Actual Agent Communication and State Transitions", state_lines(record), 12.5)

    results = [
        run_tests("Day-23 tests", [sys.executable, "-m", "pytest", "-q", "test_system.py"], HERE),
        run_tests("Day-22 regression tests", [sys.executable, "-m", "pytest", "-q", "test_multi_agent.py"], ROOT / "Day-22"),
    ]
    total_exit = sum(item[1].returncode for item in results)
    lines = ["Captured commands ran during this report generation:", ""]
    for label, completed, output in results:
        lines.extend([f"{label}  | exit code: {completed.returncode}", output, ""])
    lines.append(f"COMBINED SUMMARY: {'PASS' if total_exit == 0 else 'FAIL'} | suites: {len(results)} | exit-code sum: {total_exit}")
    render(SCREENSHOTS / "automated_test_results.png", "Automated Test Results: Day-23 and Day-22 Regression", lines, 7.2)
    if total_exit:
        raise SystemExit(total_exit)


if __name__ == "__main__":
    main()
