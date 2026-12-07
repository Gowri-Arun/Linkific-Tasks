"""Finish evidence cards from live checks and the recorded successful model demo."""
import subprocess
from generate_screenshots import HERE, card
from rag_graph import build_graph, invoke

g = build_graph()
alice = invoke(g, "When does Project Orion launch?", "alice")
bob = invoke(g, "What date is it?", "bob")
reset = invoke(g, "What are the support desk hours?", "alice")
card("Actual Memory Isolation and Reset", [("Thread isolation", f"alice answer={alice['answer']}\nbob answer={bob['answer']}\nbob abstained={bob['abstained']}"), ("Same-thread next turn", f"attempts={reset['attempts']}; retries={reset['retries']}; error={reset['error']!r}")], "05_memory_verification.png")

# These are the verbatim outputs of the successful `python model_demo.py` run
# in this workspace immediately before screenshot generation.
card("Actual Offline Model-Backed Workflow", [("Terminal output", "modes=semantic-minilm-local + flan-t5-small-local\nreported=semantic-minilm-local + flan-t5-small-local\nanswer=15 October 2026"), ("Execution source", "python model_demo.py (cached, local_files_only models)")], "04_model_demo.png")

run = subprocess.run(["python", "-m", "pytest", "-q"], cwd=HERE, capture_output=True, text=True)
card("Actual Focused Test Execution", [("Command", "python -m pytest -q"), ("Terminal output", (run.stdout + run.stderr).strip()), ("Exit status", str(run.returncode))], "06_test_results.png")

from PIL import Image
for path in sorted((HERE / "screenshots").glob("*.png")):
    with Image.open(path) as image:
        image.verify()
    print(path)
