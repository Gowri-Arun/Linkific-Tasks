"""Opt-in, offline-only demonstration of the cached Day 17 model workflow."""
from rag_graph import invoke, local_model_workflow


if __name__ == "__main__":
    graph, modes = local_model_workflow()
    result = invoke(graph, "When does Project Orion launch?", "model-demo")
    print(f"modes={modes}")
    print(f"reported={result['retrieval_mode']} + {result['generation_mode']}")
    print(f"answer={result['answer']}")
