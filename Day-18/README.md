# Day 18: Agentic AI Concepts & Architecture

## Objectives

- Design a bounded Agentic Research Assistant that produces evidence-backed answers.
- Combine Plan-Execute deliberation with a ReAct execution loop.
- Define tool controls, memory/state, verification, citations, and human escalation.

## Deliverables

- `agent_architecture.drawio`: editable diagrams.net source.
- `agent_architecture.svg`: standalone rendered architecture view.
- `project_proposal.md`: workflow, concrete trace, and proposed evaluation targets.
- `research_notes.md`: core concepts and authoritative references.

## Architecture summary

The request guard sends unclear requests to a human and otherwise routes them to a Planner. The Planner builds a bounded plan; the ReAct executor performs structured calls to web search, document retrieval, and calculator tools. Working memory records the evidence ledger, while execution state tracks retries, deadlines, budget, and status. Evidence verification gates citation generation and can request a bounded re-plan. A termination controller stops on completion, timeout, exhausted retries, or a block.

## Key learnings

- Planning and reactive execution solve different parts of multi-step research work.
- Tool outputs require schema validation and evidence verification; search discovery alone is not support.
- Memory records task knowledge, while execution state records operational control.
- Explicit timeouts, retry ceilings, terminal states, and human clarification make autonomy bounded and auditable.
- Evaluation targets must be labeled proposed until measured on a defined benchmark.

## Validation scope

The deliverables describe an architecture only. No agent is implemented, no frameworks are installed, no paid APIs are called, and no performance or research findings are claimed.
