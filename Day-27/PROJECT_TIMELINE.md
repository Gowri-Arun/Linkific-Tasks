# Project Timeline

```mermaid
gantt
  title AgentCrashLab Proposed Three-Week Plan
  dateFormat  YYYY-MM-DD
  axisFormat  %b %d
  section Sprint 1
  Workflow and tracing (ACL-01, ACL-02) :s1a, 2026-12-21, 3d
  Failure simulation and detection (ACL-03--05) :s1b, after s1a, 4d
  Sprint 1 milestone :milestone, m1, 2026-12-27, 0d
  section Sprint 2
  Recovery and injection tests (ACL-06, ACL-07) :s2a, 2026-12-28, 3d
  Scoring and persistence (ACL-08, ACL-09) :s2b, after s2a, 4d
  Sprint 2 milestone :milestone, m2, 2027-01-03, 0d
  section Sprint 3
  Dashboard and regression suite (ACL-10, ACL-11) :s3a, 2027-01-04, 4d
  Docs and Docker release checks (ACL-12, ACL-13) :s3b, after s3a, 3d
  Sprint 3 milestone :milestone, m3, 2027-01-10, 0d
```

| Week | Milestone | Deliverables |
| --- | --- | --- |
| 1 | Observable failure harness | ACL-01 through ACL-05: workflow contract, traces, simulators, loop and tool-selection findings. |
| 2 | Evaluated and persisted reliability signal | ACL-06 through ACL-09: recovery/security evaluators, score definition, API and SQLite storage. |
| 3 | Reviewable release candidate | ACL-10 through ACL-13: dashboard, regression suite, documentation, Docker and release checks. |

## Major risks and mitigations
| Risk | Mitigation |
| --- | --- |
| Failure fixtures do not resemble target agents | Start with an explicit scenario contract; review fixtures with the project lead each sprint. |
| Scores hide important context | Publish score inputs and always link findings and traces beside aggregate scores. |
| Trace data exposes sensitive content | Use synthetic fixtures, redaction before persistence, and retention limits. |
| Three-week scope expands | Keep production replay and autonomous remediation out of scope; protect P0 work first. |
| Dashboard blocks evaluation delivery | Keep API/evaluator testable independently and use a narrow comparison view. |
