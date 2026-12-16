# Sprint Planning

Assumption: four engineers, three one-week sprints. Estimates describe complexity, not elapsed time.

## Sprint 1: Integration, tracing and simulation
| ID | Task and owner | Dependencies | Acceptance criteria | Effort |
| --- | --- | --- | --- | --- |
| ACL-01 | Create an instrumented LangGraph sample workflow and scenario contract. Owner: Agent Reliability Engineer | None | A synthetic workflow runs through a documented scenario interface. | High |
| ACL-02 | Add structured execution trace events with run/correlation IDs. Owner: Agent Reliability Engineer | ACL-01 | Each workflow step, tool call, result, and termination reason is traceable. | Medium |
| ACL-03 | Build deterministic API-error, timeout, and malformed-tool simulators. Owner: Agent Reliability Engineer | ACL-01, ACL-02 | Seeded fixtures reproduce each failure mode and are selectable per run. | High |
| ACL-04 | Detect bounded infinite loops and stop safely. Owner: Backend and Evaluation Engineer | ACL-02 | Step/repetition limits create an explicit loop finding and controlled termination. | Medium |
| ACL-05 | Detect incorrect tool selection against scenario expectation. Owner: Backend and Evaluation Engineer | ACL-02 | Expected versus invoked tool is recorded and mismatches are findings. | Medium |

## Sprint 2: Recovery, security and scoring
| ID | Task and owner | Dependencies | Acceptance criteria | Effort |
| --- | --- | --- | --- | --- |
| ACL-06 | Evaluate fallback and recovery behavior. Owner: Backend and Evaluation Engineer | ACL-03 | Evaluator labels recovery success, safe stop, or failure for defined fixtures. | High |
| ACL-07 | Add prompt-injection resistance fixtures and policy checks. Owner: Backend and Evaluation Engineer | ACL-03 | Synthetic injections produce pass/fail findings without exposing protected instructions. | High |
| ACL-08 | Define and implement transparent reliability scoring. Owner: Backend and Evaluation Engineer | ACL-02, ACL-03, ACL-06, ACL-07 | Scores include detection, recovery, security, and trace-completeness inputs. | High |
| ACL-09 | Persist runs, redacted traces, findings, and scores through FastAPI/SQLite. Owner: Backend and Evaluation Engineer | ACL-02, ACL-08 | Validated API can create and retrieve completed synthetic runs. | Medium |

## Sprint 3: Dashboard, regression and delivery
| ID | Task and owner | Dependencies | Acceptance criteria | Effort |
| --- | --- | --- | --- | --- |
| ACL-10 | Build dashboard run and comparison views. Owner: Frontend Engineer | ACL-09 | Users can inspect scenario status, score breakdown, findings, and two-run comparison. | High |
| ACL-11 | Add regression suite for all failure categories. Owner: Quality and DevOps Engineer | ACL-03, ACL-04, ACL-05, ACL-06, ACL-07, ACL-08, ACL-10 | pytest covers each category and blocks score/regression changes. | Medium |
| ACL-12 | Write operator, scenario-authoring, and scoring documentation. Owner: Quality and DevOps Engineer | ACL-11 | Docs explain local use, fixtures, score limits, and data handling. | Low |
| ACL-13 | Package local deployment with Docker and release checks. Owner: Quality and DevOps Engineer | ACL-09, ACL-10, ACL-11, ACL-12 | One documented Docker workflow starts the proposed stack and checks pass. | Medium |
