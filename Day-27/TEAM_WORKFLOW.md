# Team Workflow

## Proposed roles
| Role | Responsibilities |
| --- | --- |
| Agent Reliability Engineer | LangGraph integration, scenario contracts, trace instrumentation. |
| Backend and Evaluation Engineer | FastAPI, SQLite schema, recovery/security evaluators, scoring. |
| Frontend Engineer | React dashboard, run comparison, accessibility and UX. |
| Quality and DevOps Engineer | pytest strategy, regression fixtures, Docker, CI and release documentation. |

## Agile approach
Use Scrum with three one-week sprints. Hold sprint planning (60 minutes), daily stand-up (15 minutes), backlog refinement mid-sprint (30 minutes), demo (30 minutes), and retrospective (30 minutes). The Product/Project Lead prioritizes the backlog; the team estimates and commits based on capacity.

## Git collaboration
- Protect `main`; use short-lived `feature/ACL-xx-topic`, `fix/ACL-xx-topic`, or `docs/ACL-xx-topic` branches.
- Rebase or merge current `main` before requesting review; keep commits focused and link the task ID.
- Do not commit secrets, production traces, or customer data. Use synthetic fixtures only.

## Pull requests and merge workflow
- Open a PR with purpose, linked task ID, test evidence, risks, and screenshots for UI changes.
- Require one approving reviewer; require the relevant owner for workflow, evaluator, or deployment changes.
- Automated checks must pass. Resolve review threads, then squash merge to `main`.
- Urgent fixes still require a tracked PR and post-merge regression coverage.

## Definition of Done
- Acceptance criteria met and task ID linked.
- Unit/integration tests added or explicitly justified; relevant checks pass.
- Trace/storage output is redacted and deterministic fixtures are documented.
- API/UI contracts and operational documentation are updated when affected.
- PR reviewed, approved, merged, and no known P0 defect remains.
