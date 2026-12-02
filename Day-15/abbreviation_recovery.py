"""Dictionary baseline for a small, observed set of Romanized Hindi abbreviations."""

import csv
import json
import time
from pathlib import Path

from sarvamai import SarvamAI


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = Path(__file__).with_name("abbreviation_recovery_results.csv")
PARAMETERS = {
    "source_language_code": "en-IN",
    "target_language_code": "hi-IN",
    "numerals_format": "international",
    "spoken_form_numerals_language": "native",
    "spoken_form": False,
}
RECOVERY = {
    "psnd": "pasand", "mtlb": "matlab", "glt": "galat", "zrr": "zaroor",
    "khrb": "kharab", "smjh": "samajh",
}
ACRONYMS = {"API", "OTP", "CPU", "URL", "PDF"}
FIELDS = [
    "record_type", "case", "variant", "input", "recovered_input", "parameters",
    "exact_unicode_output", "unicode_code_points", "request_id", "latency_seconds",
    "expected_words", "expected_acronyms", "intended_word_recovery",
    "acronym_preservation", "error",
]


def api_key():
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        name, separator, value = line.partition("=")
        if separator and name.strip() == "SARVAM_API_KEY":
            return value.strip().strip('"').strip("'")
    raise RuntimeError("SARVAM_API_KEY is missing from .env")


def recover(text):
    return " ".join(token if token in ACRONYMS else RECOVERY.get(token, token) for token in text.split())


def code_points(text):
    return " ".join(f"U+{ord(character):04X}" for character in text)


def comparison_form(text):
    # Treat precomposed/decomposed nukta spellings as the same intended word.
    return text.translate(str.maketrans("क़ख़ग़ज़ड़ढ़फ़य़", "कखगजडढफय")).replace("़", "")


def evaluate(output, expected_words, expected_acronyms):
    output = comparison_form(output)
    word_ok = all(comparison_form(word) in output for word in expected_words)
    acronym_ok = all(comparison_form(acronym) in output for acronym in expected_acronyms)
    return str(word_ok).lower(), str(acronym_ok).lower()


def transliterate(client, text):
    started = time.perf_counter()
    response = client.text.transliterate(input=text, **PARAMETERS)
    return response.transliterated_text, response.request_id or "", time.perf_counter() - started


def evaluation_cases():
    return [
        ("psnd", "mujhe ye movie psnd hai", ["पसंद"], []),
        ("mtlb", "iska mtlb bahut saaf hai", ["मतलब"], []),
        ("glt", "yeh jawab glt hai", ["गलत"], []),
        ("zrr", "tumhe zrr aana hai", ["ज़रूर"], []),
        ("khrb", "yeh phone khrb hai", ["खराब"], []),
        ("smjh", "mujhe yeh baat smjh aayi", ["समझ"], []),
        ("mixed_words", "mtlb yeh psnd nahi hai", ["मतलब", "पसंद"], []),
        ("api_otp", "API se OTP bhejo", [], ["एपीआई", "ओटीपी"]),
        ("cpu_url", "CPU ka URL bhejo", [], ["सीपीयू", "यूआरएल"]),
        ("pdf_mixed", "PDF mein glt URL hai", ["गलत"], ["पीडीएफ", "यूआरएल"]),
    ]


def row(record_type, case, variant, original, recovered_input, output="", request_id="", latency="", words=(), acronyms=(), error=""):
    word_ok, acronym_ok = evaluate(output, words, acronyms) if not error else ("", "")
    return {
        "record_type": record_type, "case": case, "variant": variant, "input": original,
        "recovered_input": recovered_input, "parameters": json.dumps(PARAMETERS, sort_keys=True),
        "exact_unicode_output": output, "unicode_code_points": code_points(output), "request_id": request_id,
        "latency_seconds": f"{latency:.3f}" if latency != "" else "", "expected_words": "|".join(words),
        "expected_acronyms": "|".join(acronyms), "intended_word_recovery": word_ok,
        "acronym_preservation": acronym_ok, "error": error,
    }


def main():
    client = SarvamAI(api_subscription_key=api_key())
    results = []
    for case, original, words, acronyms in evaluation_cases():
        recovered_input = recover(original)
        for variant, text in (("raw", original), ("recovered", recovered_input)):
            try:
                output, request_id, latency = transliterate(client, text)
                results.append(row("evaluation", case, variant, original, recovered_input, output, request_id, latency, words, acronyms))
            except Exception as error:
                results.append(row("evaluation", case, variant, original, recovered_input, words=words, acronyms=acronyms, error=f"{type(error).__name__}: {error}"))
    malformed = "mujhe zrr aana hai"
    for attempt in range(1, 4):
        try:
            output, request_id, latency = transliterate(client, malformed)
            results.append(row("zrr_repeat", f"attempt_{attempt}", "raw", malformed, malformed, output, request_id, latency, ["ज़रूर"], []))
        except Exception as error:
            results.append(row("zrr_repeat", f"attempt_{attempt}", "raw", malformed, malformed, words=["ज़रूर"], error=f"{type(error).__name__}: {error}"))
    with OUTPUT.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(results)


if __name__ == "__main__":
    main()
