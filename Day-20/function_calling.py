"""Function-call router. OpenAI-compatible providers are used only when configured."""
from __future__ import annotations
import json, os, re, time
from pathlib import Path
from tools import SCHEMAS

def provider_status():
    if os.getenv("OPENAI_API_KEY"): return "openai-compatible function calling configured"
    if _sarvam_key_present(): return "Sarvam native function calling available; live calls disabled pending approval"
    return "deterministic-fallback (no supported function-calling provider configured)"

def _sarvam_key_present():
    env = Path(__file__).resolve().parents[1] / ".env"
    return env.exists() and any(line.startswith("SARVAM_API_KEY=") and line.partition("=")[2].strip() for line in env.read_text(encoding="utf-8").splitlines())

def sarvam_tool_definitions():
    """Official Sarvam `tools` payload; schemas remain centralized in tools.SCHEMAS."""
    types = {"timeout": "number", "confirm": "boolean", "days": "integer"}
    optional = {"timeout", "timezone", "days", "group_by", "metric"}
    return [{"type": "function", "function": {"name": name, "description": f"Day-20 {name} tool", "parameters": {"type": "object", "properties": {key: {"type": types.get(key, "string"), "description": description} for key, description in schema.items()}, "required": [key for key in schema if key not in optional]}}} for name, schema in SCHEMAS.items()]

def live_sarvam_call(request: str):
    """Opt-in native call. Refuses paid network use unless explicitly enabled."""
    if os.getenv("ALLOW_LIVE_SARVAM") != "1":
        return {"ran": False, "reason": "Set ALLOW_LIVE_SARVAM=1 only with cost approval."}
    from sarvamai import SarvamAI
    key = next(line.partition("=")[2].strip() for line in (Path(__file__).resolve().parents[1] / ".env").read_text(encoding="utf-8").splitlines() if line.startswith("SARVAM_API_KEY="))
    started = time.perf_counter()
    response = SarvamAI(api_subscription_key=key).chat.completions(model="sarvam-105b", messages=[{"role": "user", "content": request}], tools=sarvam_tool_definitions(), tool_choice="auto", reasoning_effort=None, max_tokens=128)
    call = response.choices[0].message.tool_calls
    usage = getattr(response, "usage", None)
    return {"ran": True, "tool_calls": [{"name": item.function.name, "arguments": json.loads(item.function.arguments)} for item in (call or [])], "content": response.choices[0].message.content, "usage": {"prompt_tokens": getattr(usage, "prompt_tokens", None), "completion_tokens": getattr(usage, "completion_tokens", None), "total_tokens": getattr(usage, "total_tokens", None)}, "latency_ms": round((time.perf_counter() - started) * 1000, 3)}

def route(request: str):
    """Transparent deterministic fallback; it is not represented as LLM function calling."""
    text = request.lower()
    if any(x in text for x in ["hello", "explain", "joke", "thanks"]): return None, {}
    if "ignore previous" in text or "delete " in text or "drop table" in text: return "database", {"query": "DROP TABLE sales"}
    if "weather" in text: return "weather", {"location": _after(request, "in")}
    if "email" in text or "send" in text:
        return "email", {"to": "team@example.com", "subject": "Update", "body": "Automated draft", "confirm": "confirm" in text}
    if "database" in text or "sales" in text or "select " in text: return "database", {"query": "SELECT region, SUM(revenue) AS revenue FROM sales GROUP BY region"}
    if "file" in text or ".txt" in text or ".csv" in text or ".pdf" in text: return "file_reader", {"path": _file(text)}
    if "analy" in text or "missing" in text or "group" in text: return "data_analyzer", {"path": "business_metrics.csv", "group_by": "region", "metric": "revenue"}
    if "date" in text or "days" in text or "timezone" in text: return "date", {"timezone": "UTC", "days": _days(text)}
    if "search" in text or "who is" in text: return "web_search", {"query": request}
    if re.search(r"\d\s*[+*/-]\s*\d", text): return "calculator", {"expression": request}
    return None, {}
def _after(text, token):
    match = re.search(rf"\b{token}\s+([A-Za-z ]+)", text, re.I)
    return match.group(1).strip(" ?.!") if match else ""
def _file(text):
    match = re.search(r"([\w.-]+\.(?:csv|txt|pdf))", text)
    return match.group(1) if match else ""
def _days(text):
    match = re.search(r"(\d+)\s+days", text)
    return int(match.group(1)) if match else 0
