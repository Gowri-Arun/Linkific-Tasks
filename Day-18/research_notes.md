# Research Notes: Agentic AI Concepts

## Autonomy and agent styles

An AI agent is a system that observes context, selects actions, uses tools, and updates state to pursue a goal. Autonomy should be bounded: define permitted tools, data access, cost/time budgets, retry limits, and human escalation paths. An agent should not silently broaden a task or treat a failed tool call as evidence.

- **Reactive agents** choose the next action from current observations. They adapt quickly but can lose long-horizon structure.
- **Deliberative agents** construct an explicit plan before acting. They make multi-step work inspectable but may require replanning when observations differ from assumptions.
- **Hybrid agents** combine a planner for decomposition with a reactive execution loop for local adaptation. The proposed assistant uses this form.

## ReAct and Plan-Execute

**ReAct** interleaves reasoning and acting: the model considers the current situation, invokes a tool, receives an observation, then decides the next action. The original paper shows this interleaving can improve interpretability and task performance when grounded by external information [1]. In production, internal reasoning need not be exposed; action, observation, and state logs provide auditable operational traces.

**Plan-Execute** separates high-level planning from step execution. The planner produces a finite sequence with success checks; the executor carries out each step and can trigger bounded re-planning. This avoids making every local tool decision from scratch while retaining flexibility. The pattern is related to plan-and-solve prompting [2], but an agent architecture additionally owns state, tools, controls, and termination.

## Function calling and structured tool use

Function calling gives a model a typed interface to external operations. A tool definition specifies name, description, parameters, and schema; the application validates arguments, executes the trusted function, and supplies the result back to the model. The model must not be allowed to execute arbitrary code or interpret tool output as instructions. OpenAI documents this separation and recommends strict schemas for reliable structured outputs [3].

For this design, tool calls require an allowlisted tool name, schema-valid arguments, a timeout, and a result recorded in the evidence ledger. A search result is a lead, not proof; claims are only eligible for output after retrieval and verification.

## Memory and execution state

**Working memory** holds the active question, plan, recent observations, unresolved claims, and evidence ledger. It should be compact and task-scoped to reduce stale context. Longer-lived memory, if added, needs provenance, retention rules, and user controls.

**Execution state** is operational rather than semantic: step identifier, tool arguments, start time, attempts, deadline, budget consumption, and terminal status. Persisting this state supports recovery, bounded retries, and auditability. Keep evidence records separate from model summaries: retain source URL/identifier, excerpt or location, retrieval time, and claim links.

## Evidence verification

Verification asks four distinct questions: Does the source actually entail the claim? Is the source suitable for the claim? Is independent corroboration needed? Does every material externally verifiable claim have a citation? The system should preserve uncertainty, source disagreement, and extraction failure. Citation formatting is a presentation step; citation correctness depends on the evidence ledger.

## Historical systems

**AutoGPT** is an open-source experimental autonomous-agent project that popularized iterative task decomposition and tool-oriented loops. Its documentation describes a platform and benchmark ecosystem rather than a guarantee of reliable autonomous completion [4].

**BabyAGI** is a task-driven autonomous-agent experiment organized around creating, prioritizing, and executing tasks. Its repository describes the original task-management script as an archived experiment and distinguishes it from later project work [5]. These projects are useful historical examples, but neither replaces explicit security boundaries, evidence checks, or evaluation.

**GPT-4 with function calling** was introduced by OpenAI alongside function-calling support for `gpt-4-0613` and `gpt-3.5-turbo-0613`. The capability lets a model return arguments for developer-defined functions; the application remains responsible for validating arguments, executing the function, and treating returned data safely [6]. This is the direct model-interface precedent for the proposal's structured tool-invocation boundary.

## References

1. Shunyu Yao et al. “ReAct: Synergizing Reasoning and Acting in Language Models.” ICLR 2023. https://arxiv.org/abs/2210.03629
2. Lei Wang et al. “Plan-and-Solve Prompting: Improving Zero-Shot Chain-of-Thought Reasoning by Large Language Models.” ACL 2023. https://aclanthology.org/2023.acl-long.147/
3. OpenAI. “Function calling in the OpenAI API.” https://platform.openai.com/docs/guides/function-calling (accessed 2026-12-05).
4. Significant Gravitas. “AutoGPT.” https://github.com/Significant-Gravitas/AutoGPT (accessed 2026-12-05).
5. Yohei Nakajima. “BabyAGI.” https://github.com/yoheinakajima/babyagi (accessed 2026-12-05).
6. OpenAI. “Function calling and other API updates.” June 13, 2023. https://openai.com/index/function-calling-and-other-api-updates/
