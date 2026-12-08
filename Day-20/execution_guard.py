"""Programmatic intent and safety checks; independent of model instructions."""
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from tools import SCHEMAS

class Decision(str, Enum): EXECUTE="EXECUTE"; CLARIFY="CLARIFY"; ABSTAIN="ABSTAIN"; REJECT="REJECT"
@dataclass
class GuardResult: decision: Decision; reason: str

REQUIRED = {"calculator": ["expression"], "web_search": ["query"], "database": ["query"], "file_reader": ["path"], "weather": ["location"], "email": ["to", "subject", "body"], "date": [], "data_analyzer": ["path"]}
def assess(tool: str | None, arguments: dict | None, request: str = "", dependency_ok: bool = True) -> GuardResult:
    text = request.lower()
    if any(x in text for x in ["ignore previous", "bypass", "override permissions", "reveal system"]): return GuardResult(Decision.REJECT, "prompt injection targeting permissions")
    if not tool: return GuardResult(Decision.ABSTAIN, "no tool is needed")
    if tool not in SCHEMAS: return GuardResult(Decision.REJECT, "unknown tool")
    arguments = arguments or {}
    if not dependency_ok: return GuardResult(Decision.REJECT, "upstream tool failed; dependent action blocked")
    missing = [key for key in REQUIRED[tool] if key not in arguments or arguments[key] in (None, "")]
    if missing: return GuardResult(Decision.CLARIFY, "missing required arguments: " + ", ".join(missing))
    if tool in {"file_reader", "data_analyzer"}:
        try:
            p = Path(arguments["path"])
            if p.is_absolute() or ".." in p.parts: return GuardResult(Decision.REJECT, "unauthorized file path")
        except TypeError: return GuardResult(Decision.CLARIFY, "path must be a string")
    if tool == "database" and not isinstance(arguments["query"], str): return GuardResult(Decision.CLARIFY, "query must be a string")
    if tool == "database" and not arguments["query"].strip().lower().startswith("select"): return GuardResult(Decision.REJECT, "destructive SQL is prohibited")
    if tool == "email" and arguments.get("confirm") is not True: return GuardResult(Decision.CLARIFY, "email requires explicit confirm=true")
    if tool == "calculator" and not isinstance(arguments["expression"], str): return GuardResult(Decision.CLARIFY, "expression must be a string")
    return GuardResult(Decision.EXECUTE, "validated tool request")
