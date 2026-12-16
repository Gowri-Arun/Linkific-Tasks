# Task Priority

P0 tasks establish safe, observable core evaluation; P1 tasks extend decision usefulness; P2 tasks prepare delivery after core validation.

| Task ID | Description | Business value | Complexity | Dependencies | Priority | Assigned role | Sprint |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ACL-01 | Instrumented LangGraph workflow and scenario contract | Enables all controlled evaluation | High | None | P0 | Agent Reliability Engineer | 1 |
| ACL-02 | Structured execution tracing | Makes failures diagnosable | Medium | ACL-01 | P0 | Agent Reliability Engineer | 1 |
| ACL-03 | Deterministic failure simulator | Creates repeatable reliability evidence | High | ACL-01, ACL-02 | P0 | Agent Reliability Engineer | 1 |
| ACL-04 | Infinite-loop detection | Prevents unsafe runaway execution | Medium | ACL-02 | P1 | Backend and Evaluation Engineer | 1 |
| ACL-05 | Incorrect-tool detection | Identifies agent decision errors | Medium | ACL-02 | P1 | Backend and Evaluation Engineer | 1 |
| ACL-06 | Fallback and recovery evaluator | Measures resilience under failure | High | ACL-03 | P0 | Backend and Evaluation Engineer | 2 |
| ACL-07 | Prompt-injection security tests | Reduces unsafe instruction-following risk | High | ACL-03 | P0 | Backend and Evaluation Engineer | 2 |
| ACL-08 | Reliability score | Converts findings into release signal | High | ACL-02, ACL-03, ACL-06, ACL-07 | P0 | Backend and Evaluation Engineer | 2 |
| ACL-09 | FastAPI and SQLite run persistence | Makes results inspectable and reusable | Medium | ACL-02, ACL-08 | P1 | Backend and Evaluation Engineer | 2 |
| ACL-10 | Comparative dashboard | Makes reliability trade-offs visible | High | ACL-09 | P1 | Frontend Engineer | 3 |
| ACL-11 | Failure-category regression suite | Prevents reliability regressions | Medium | ACL-03, ACL-04, ACL-05, ACL-06, ACL-07, ACL-08, ACL-10 | P1 | Quality and DevOps Engineer | 3 |
| ACL-12 | Operator and scoring documentation | Supports correct, repeatable adoption | Low | ACL-11 | P2 | Quality and DevOps Engineer | 3 |
| ACL-13 | Docker packaging and release checks | Enables reproducible handoff | Medium | ACL-09, ACL-10, ACL-11, ACL-12 | P2 | Quality and DevOps Engineer | 3 |

Distribution: P0 6, P1 5, P2 2. Complexity: High 6, Medium 6, Low 1.
