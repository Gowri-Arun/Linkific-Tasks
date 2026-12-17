"""Simulated AI-agent workflow integration for the reviewed simulator."""

from pathlib import Path
from failure_simulator import FailureSimulator, FailureType, Scenario


def run_agent_workflow() -> dict:
    """A planner invokes a knowledge tool; one timeout is recovered locally."""
    scenario = Scenario("agent-knowledge-lookup", FailureType.API_TIMEOUT, 1, 2)
    result = FailureSimulator().run(scenario)
    return {"agent_status": result.status, "answer": result.response, "trace": result.logs}


def write_demo_svg(result: dict) -> None:
    events = ", ".join(event["event"] for event in result["trace"])
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="260">
<rect width="100%" height="100%" fill="#f8fafc"/><text x="35" y="50" font-family="Arial" font-size="25" fill="#0f172a">AgentCrashLab: timeout recovery demonstration</text>
<text x="35" y="100" font-family="Arial" font-size="18" fill="#334155">Planner → knowledge tool → synthetic API timeout → bounded retry → completed</text>
<text x="35" y="145" font-family="Arial" font-size="18" fill="#166534">Status: {result["agent_status"]}; attempts: 2; answer: synthetic answer</text>
<text x="35" y="195" font-family="Arial" font-size="15" fill="#475569">Trace: {events}</text></svg>'''
    path = Path(__file__).parent / "screenshots" / "feature_execution_recovery.svg"
    path.parent.mkdir(exist_ok=True)
    path.write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    demo = run_agent_workflow()
    write_demo_svg(demo)
    print(f"Agent workflow: {demo['agent_status']} after {len([e for e in demo['trace'] if e['event'] == 'tool_call'])} attempts")
