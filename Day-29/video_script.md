# 2-3 Minute Demo Script

"AgentCrashLab is a local reliability evaluation lab for an AI agent's tool workflow. The dashboard is intentionally connected to the deterministic Day-28 simulator, rather than a mocked success response."

"At the top, the overview displays results from the 16-scenario controlled evaluation. The reviewed simulator reaches 100 percent on correctness, recovery and graceful termination for this fixture suite; that is not a claim about real production uptime."

"In the failure playground, I can select a simulated timeout, mark it recoverable, and allow one retry. When I run it, the backend invokes the Day-28 simulator. The response shows the actual attempt count and measured local duration."

"The trace viewer now shows the event sequence: workflow start, tool invocation, failure detection, retry, tool result and completion. The expanded panel contains the exact structured log returned by the API."

"Now I switch to tool failure, mark it unrecoverable, and run it. The simulator makes the allowed attempts and safely terminates with retries exhausted. That lets us distinguish a controlled failure from a false success."

"Finally, the evaluation lab runs the baseline and reviewed implementations on the same 16 scenarios. I can filter outcomes and download the live results as CSV or JSON. The architecture view identifies the implemented local pipeline and the proposed production additions, such as durable trace storage."
