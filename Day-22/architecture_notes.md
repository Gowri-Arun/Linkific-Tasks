# Architecture Notes

## Agents versus functions

An ordinary function has a fixed input/output path. An AI agent has a role, observes shared context, selects a constrained next action, and can change the workflow based on results. In this project the five nodes are ordinary Python functions for reproducibility, but they behave as agents because LangGraph gives each one a separate responsibility, shared state, tools, and conditional routing. The default mode is explicitly `offline-deterministic-extractive (no LLM inference)`: prompts are represented by role boundaries and structured instructions, not claimed live LLM calls.

If an API-backed model were added, each role would receive a different system prompt: Coordinator plans, Researcher asks for source-preserving tool use, Analyzer compares evidence, Critic emits a schema-validated verdict, and Writer is forbidden to add facts. The fallback has no model dependency, so lack of credits or network cannot prevent grounded abstention.

Day-22 includes that optional path through Day-20's Sarvam adapter. It runs only with `DAY22_ENABLE_LIVE_LLM=1` plus Day-20's separate cost-approval flag. The adapter parses JSON and checks required field types before use. No live request was made for this submission, so the recorded mode is `not_run`. A live critic can reject an answer but cannot approve missing citations; a live writer cannot add a source label and its answer text is accepted only if it is already present in a retrieved excerpt.

## Communication and state

`ResearchState` is a TypedDict passed by LangGraph between nodes. Nodes return small updates rather than mutate globals. `execution_trace` and `errors` use append reducers; evidence, analysis, verdict, and report are structured fields. This makes it possible to inspect what each role read and wrote. The local retriever returns the same fields used by Day-17 citations: document id/name, chunk id, excerpt, and relevance.

## Planning, routing, and termination

Coordinator initializes a plan. Researcher gets cited passages. Analyzer calculates lexical coverage and flags ambiguity or malformed tool output. Critic approves only evidence with complete references and sufficient coverage. On rejection it adds concrete feedback and increments `attempt_counter`; Researcher records a revised retrieval query on retry. LangGraph routes approved work to Writer, retries only while the counter is at most two, and otherwise routes to Fallback. Thus the initial attempt plus two retries is the maximum; all routes terminate at `END`.

## Concrete execution trace

For `Who manages Project Orion?` with one injected retrieval failure:

1. Coordinator writes the plan, query, mode, and attempt `0`.
2. Research Agent catches `injected retrieval failure`, writes empty evidence and an error trace.
3. Analyzer writes `No supporting passages were retrieved.`
4. Critic rejects, writes feedback and attempt `1`.
5. Research Agent receives the feedback, records a revised `... evidence` query, and returns Orion citations.
6. Analyzer writes coverage `1.00`.
7. Critic approves valid citations.
8. Writer writes an extractive answer and source labels. The trace records each role and latency.

## Trade-offs and production work

A single-agent flow is cheaper and faster because it has fewer calls, but it cannot independently challenge weak retrieval. The multi-agent flow adds latency and, with live LLMs, token cost, but the critic improves reliability through validation and recovery. This evaluation measures deterministic fixture behavior, not LLM quality. Production improvements include real Chroma retrieval from tenant-isolated documents, structured LLM output validation, persistent checkpoints, concurrent-safe stores, observability, evaluation against larger held-out corpora, and human review for high-impact reports.
