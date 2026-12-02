"""Bounded Sarvam transliteration probe for Romanized Hindi abbreviations."""

import csv
import json
import time
from pathlib import Path

from sarvamai import SarvamAI


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = Path(__file__).with_name("abbreviation_probe.csv")
BASE_PARAMETERS = {
    "source_language_code": "en-IN",
    "target_language_code": "hi-IN",
    "numerals_format": "international",
    "spoken_form_numerals_language": "native",
}
FIELDS = [
    "test_group",
    "case",
    "input",
    "parameters",
    "exact_unicode_output",
    "request_id",
    "latency_seconds",
    "expected_meaning",
    "expected_output_contains",
    "review_flag",
    "error",
]


def api_key():
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        name, separator, value = line.partition("=")
        if separator and name.strip() == "SARVAM_API_KEY":
            return value.strip().strip('"').strip("'")
    raise RuntimeError("SARVAM_API_KEY is missing from .env")


def cases():
    rows = []
    for token in ("mtlb", "MTLB", "Mtlb"):
        rows.append(("capitalization", token, f"iska {token} kya hai", "मतलब (meaning)", "मतलब", False))
    for label, text in (
        ("standalone", "mtlb"),
        ("question", "mtlb kya hai"),
        ("possessive_question", "iska mtlb kya hai"),
        ("mixed_script_question", "इसका mtlb क्या है"),
    ):
        rows.append(("context", label, text, "मतलब (meaning)", "मतलब", False))
    for token in ("mtlb", "matlb", "matlab"):
        rows.append(("vowel_restoration", token, f"iska {token} kya hai", "मतलब (meaning)", "मतलब", False))
    for token, meaning, expected in (
        ("API", "application programming interface", "एपीआई"),
        ("api", "application programming interface", "एपीआई"),
        ("OTP", "one-time password", "ओटीपी"),
        ("otp", "one-time password", "ओटीपी"),
    ):
        rows.append(("acronym_control", token, f"Maine {token} ka use kiya hai", meaning, expected, False))
    for token, meaning, expected in (
        ("mtlb", "मतलब (meaning)", "मतलब"),
        ("glt", "गलत (wrong)", "गलत"),
        ("psnd", "पसंद (like)", "पसंद"),
        ("zrr", "ज़रूर (certainly)", "ज़रूर"),
    ):
        for spoken_form in (False, True):
            rows.append(("spoken_form", f"{token}_{str(spoken_form).lower()}", f"iska {token} kya hai", meaning, expected, spoken_form))
    return rows


def load_cache():
    if not OUTPUT.exists():
        return {}
    with OUTPUT.open("r", encoding="utf-8", newline="") as file:
        return {
            (row["input"], row["parameters"]): row
            for row in csv.DictReader(file)
            if not row.get("error")
        }


def main():
    client = SarvamAI(api_subscription_key=api_key())
    cache = load_cache()
    results = []
    for group, label, text, meaning, expected, spoken_form in cases():
        parameters = {**BASE_PARAMETERS, "spoken_form": spoken_form}
        parameter_text = json.dumps(parameters, ensure_ascii=False, sort_keys=True)
        cached = cache.get((text, parameter_text))
        if cached:
            row = {field: cached.get(field, "") for field in FIELDS}
            row.update({"test_group": group, "case": label, "expected_meaning": meaning, "expected_output_contains": expected})
            results.append(row)
            continue
        started = time.perf_counter()
        try:
            response = client.text.transliterate(input=text, **parameters)
            output = response.transliterated_text
            row = {
                "test_group": group, "case": label, "input": text, "parameters": parameter_text,
                "exact_unicode_output": output, "request_id": response.request_id or "",
                "latency_seconds": f"{time.perf_counter() - started:.3f}", "expected_meaning": meaning,
                "expected_output_contains": expected,
                "review_flag": "review" if expected not in output else "",
                "error": "",
            }
        except Exception as error:
            row = {
                "test_group": group, "case": label, "input": text, "parameters": parameter_text,
                "exact_unicode_output": "", "request_id": "", "latency_seconds": f"{time.perf_counter() - started:.3f}",
                "expected_meaning": meaning, "expected_output_contains": expected, "review_flag": "review",
                "error": f"{type(error).__name__}: {error}",
            }
        if not row["error"]:
            cache[(text, parameter_text)] = row
        results.append(row)
    with OUTPUT.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(results)


if __name__ == "__main__":
    main()
