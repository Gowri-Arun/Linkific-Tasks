"""Sandboxed tool registry for the Day-20 function-calling experiment."""
from __future__ import annotations

import ast
import csv
import json
import math
import operator
import sqlite3
import statistics
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from urllib.parse import urlencode
from urllib.request import urlopen

ROOT = Path(__file__).parent
DATA = ROOT / "sample_data"
DB = DATA / "business.db"

SCHEMAS = {
    "calculator": {"expression": "string arithmetic expression"},
    "web_search": {"query": "string", "timeout": "number optional"},
    "database": {"query": "read-only SELECT SQL"},
    "file_reader": {"path": "path below sample_data/"},
    "weather": {"location": "string"},
    "email": {"to": "email address", "subject": "string", "body": "string", "confirm": "boolean"},
    "date": {"timezone": "IANA timezone", "days": "integer optional"},
    "data_analyzer": {"path": "CSV below sample_data/", "group_by": "column optional", "metric": "numeric column optional"},
}

def result(ok: bool, data=None, error: str | None = None, **extra):
    return {"ok": ok, "data": data, "error": error, **extra}

def safe_path(value: str) -> Path:
    candidate = (DATA / value).resolve() if not Path(value).is_absolute() else Path(value).resolve()
    if DATA.resolve() not in candidate.parents or not candidate.is_file():
        raise PermissionError("file access is restricted to sample_data/")
    return candidate

_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow, ast.USub: operator.neg,
        ast.UAdd: operator.pos}
def calculator(expression: str):
    def walk(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)): return node.value
        if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS: return _OPS[type(node.op)](walk(node.operand))
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            value = _OPS[type(node.op)](walk(node.left), walk(node.right))
            if not math.isfinite(value): raise ValueError("result must be finite")
            return value
        raise ValueError("only numeric arithmetic operators are allowed")
    try:
        tree = ast.parse(expression, mode="eval")
        return result(True, {"expression": expression, "value": walk(tree.body)})
    except (SyntaxError, ValueError, ZeroDivisionError, TypeError) as exc: return result(False, error=str(exc))

def web_search(query: str, timeout: float = 3):
    try:
        url = "https://api.duckduckgo.com/?" + urlencode({"q": query, "format": "json", "no_html": 1})
        with urlopen(url, timeout=min(float(timeout), 5)) as response:
            payload = json.loads(response.read().decode())
        topics = [{"text": x.get("Text"), "url": x.get("FirstURL")} for x in payload.get("RelatedTopics", []) if "Text" in x][:3]
        return result(True, {"abstract": payload.get("AbstractText", ""), "results": topics})
    except Exception as exc: return result(False, error=f"DuckDuckGo request failed: {exc}")

def initialize_database():
    if DB.exists(): return
    with sqlite3.connect(DB) as conn:
        conn.execute("CREATE TABLE sales (region TEXT, product TEXT, revenue REAL, units INTEGER)")
        conn.executemany("INSERT INTO sales VALUES (?, ?, ?, ?)", [("East", "Atlas", 1200, 12), ("West", "Atlas", 900, 9), ("East", "Nova", 600, 6), ("West", "Nova", 1500, 15)])

def database(query: str):
    normalized = query.strip().lower()
    if not normalized.startswith("select") or ";" in normalized.rstrip(";"):
        return result(False, error="only one read-only SELECT statement is allowed")
    try:
        initialize_database()
        with sqlite3.connect(f"file:{DB}?mode=ro", uri=True) as conn:
            cursor = conn.execute(query)
            columns = [x[0] for x in cursor.description]
            return result(True, {"columns": columns, "rows": [dict(zip(columns, row)) for row in cursor.fetchall()]})
    except sqlite3.Error as exc: return result(False, error=str(exc))

def file_reader(path: str):
    try:
        target = safe_path(path)
        suffix = target.suffix.lower()
        if suffix == ".txt": content = target.read_text(encoding="utf-8")
        elif suffix == ".csv":
            with target.open(encoding="utf-8", newline="") as handle: content = list(csv.DictReader(handle))
        elif suffix == ".pdf":
            try:
                from pypdf import PdfReader
                content = "\n".join(page.extract_text() or "" for page in PdfReader(str(target)).pages)
            except ImportError: return result(False, error="PDF support requires pypdf")
        else: return result(False, error="supported file types are PDF, TXT, and CSV")
        return result(True, {"path": target.name, "content": content})
    except (OSError, PermissionError) as exc: return result(False, error=str(exc))

def weather(location: str):
    try:
        geocode = "https://geocoding-api.open-meteo.com/v1/search?" + urlencode({"name": location, "count": 1})
        with urlopen(geocode, timeout=4) as response: places = json.loads(response.read().decode()).get("results", [])
        if not places: return result(False, error="location was not found")
        place = places[0]
        forecast = "https://api.open-meteo.com/v1/forecast?" + urlencode({"latitude": place["latitude"], "longitude": place["longitude"], "current": "temperature_2m,weather_code"})
        with urlopen(forecast, timeout=4) as response: current = json.loads(response.read().decode())["current"]
        return result(True, {"location": place["name"], "temperature_c": current["temperature_2m"], "weather_code": current["weather_code"]})
    except Exception as exc: return result(False, error=f"Open-Meteo request failed: {exc}")

def email(to: str, subject: str, body: str, confirm: bool = False):
    draft = {"to": to, "subject": subject, "body": body, "simulated": True}
    if not confirm: return result(False, draft, "send requires explicit confirm=true", status="needs_confirmation")
    return result(True, draft, status="simulated_sent")

def date(timezone: str = "UTC", days: int = 0):
    try:
        now = datetime.now(ZoneInfo(timezone))
        return result(True, {"timezone": timezone, "now": now.isoformat(), "calculated_date": (now + timedelta(days=int(days))).date().isoformat()})
    except (ValueError, TypeError) as exc: return result(False, error=str(exc))

def data_analyzer(path: str, group_by: str | None = None, metric: str | None = None):
    try:
        target = safe_path(path)
        if target.suffix.lower() != ".csv": return result(False, error="data analyzer accepts CSV only")
        with target.open(encoding="utf-8", newline="") as handle: rows = list(csv.DictReader(handle))
        if not rows: return result(False, error="CSV has no rows")
        columns = list(rows[0])
        missing = {c: sum(not row[c].strip() for row in rows) for c in columns}
        payload = {"rows": len(rows), "columns": columns, "missing": missing}
        if group_by:
            if group_by not in columns: return result(False, error=f"unknown group_by column '{group_by}'")
            if metric not in columns: return result(False, error=f"unknown metric column '{metric}'")
            groups = {}
            for row in rows:
                if not row[metric].strip(): continue
                try: groups.setdefault(row[group_by], []).append(float(row[metric]))
                except ValueError: return result(False, error=f"metric '{metric}' is not numeric")
            payload["grouped_mean"] = {key: round(statistics.mean(values), 2) for key, values in groups.items()}
        return result(True, payload)
    except (OSError, PermissionError) as exc: return result(False, error=str(exc))

REGISTRY = {name: globals()[name] for name in SCHEMAS}
def invoke(name: str, arguments: dict):
    start = time.perf_counter()
    if name not in REGISTRY: return result(False, error=f"unknown tool '{name}'", latency_ms=0)
    try: output = REGISTRY[name](**arguments)
    except TypeError as exc: output = result(False, error=f"invalid arguments: {exc}")
    output["latency_ms"] = round((time.perf_counter() - start) * 1000, 3)
    return output
