from rag_graph import ABSTENTION, LocalRetriever, build_graph, invoke


def test_transient_failure_is_recovered_within_two_retries():
    question = "Who manages Project Orion?"
    graph = build_graph(LocalRetriever(failures={question.lower(): 1}))
    result = invoke(graph, question, "recovery")
    assert result["answer"] == "Maya Chen manages Project Orion."
    assert result["attempts"] == 2
    assert result["retries"] == 1


def test_retry_exhaustion_abstains_after_three_attempts():
    question = "When does Project Orion launch?"
    graph = build_graph(LocalRetriever(failures={question.lower(): 3}))
    result = invoke(graph, question, "exhaustion")
    assert result["answer"] == ABSTENTION
    assert result["attempts"] == 3
    assert result["retries"] == 2


def test_checkpoint_memory_is_thread_isolated():
    graph = build_graph()
    invoke(graph, "When does Project Orion launch?", "alice")
    result = invoke(graph, "What date is it?", "bob")
    assert result["answer"] == ABSTENTION


def test_new_turn_resets_retry_counter_and_error():
    question = "Who manages Project Orion?"
    graph = build_graph(LocalRetriever(failures={question.lower(): 1}))
    first = invoke(graph, question, "same-thread")
    second = invoke(graph, "What are the support desk hours?", "same-thread")
    assert first["retries"] == 1
    assert (second["attempts"], second["retries"], second["error"]) == (1, 0, "")
