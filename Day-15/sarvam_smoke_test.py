import sys
import time
from pathlib import Path

from sarvamai import SarvamAI

sys.stdout.reconfigure(encoding="utf-8")


def api_key():
    for line in (Path(__file__).resolve().parents[1] / ".env").read_text().splitlines():
        name, separator, value = line.partition("=")
        if separator and name.strip() == "SARVAM_API_KEY":
            return value.strip().strip('"').strip("'")
    raise RuntimeError("SARVAM_API_KEY is missing from .env")


client = SarvamAI(api_subscription_key=api_key())

for label, request, result in (
    (
        "Chat",
        lambda: client.chat.completions(
            model="sarvam-105b",
            messages=[{"role": "user", "content": "Reply with exactly: smoke test passed"}],
            reasoning_effort=None,
            max_tokens=64,
        ),
        lambda response: response.choices[0].message.content,
    ),
    (
        "Transliteration",
        lambda: client.text.transliterate(
            input="mjhe ye movie psnd nhi aayi",
            source_language_code="en-IN",
            target_language_code="hi-IN",
        ),
        lambda response: response.transliterated_text,
    ),
):
    started = time.perf_counter()
    try:
        print(f"{label}: {result(request())}")
    except Exception as error:
        print(f"{label} error: {type(error).__name__}: {error}")
    print(f"{label} latency: {time.perf_counter() - started:.2f}s")
