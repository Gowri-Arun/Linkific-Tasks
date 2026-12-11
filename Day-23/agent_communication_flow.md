# Agent Communication Flow

Actual successful execution request: `When does Project Orion launch?`

| Step | Sender | Receiver | Input / message | Output / shared-state change |
| ---: | --- | --- | --- | --- |
| 1 | User | Coordinator | Original query | Adds plan, retrieval query, attempt `0`, offline mode |
| 2 | Coordinator | Research Agent | Query and plan | Adds cited Orion passages as `evidence` |
| 3 | Research Agent | Analyzer | Evidence and original query | Adds coverage analysis |
| 4 | Analyzer | Critic | Analysis plus citations | Adds `approved` verdict and feedback |
| 5 | Critic | Writer | Approved state, evidence, analysis | Adds grounded final report |

The generated `agent_communication_log.json` contains the actual state snapshot before every node, its LangGraph output delta, and the reducer-aware state after the node. On critic rejection, conditional routing returns to Research Agent. The retry counter permits three failed critic evaluations total, then routes to Fallback.
