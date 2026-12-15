"""Deterministic policy retrieval demo; it is not an LLM or a security boundary."""
import re
from dataclasses import dataclass


POLICIES = [
    ("bereavement-refunds", "Bereavement refunds: a customer may request a refund within 30 days of travel with proof of death. Refunds cover the unused ticket portion and the bereavement handling fee is waived. A trained agent must verify eligibility before approval."),
    ("baggage", "Baggage: checked bags delayed more than 12 hours may receive reimbursement for reasonable essential purchases up to CAD 150 with receipts."),
    ("privacy", "Privacy: staff must not disclose customer account, itinerary, email address, phone number, or payment information to an unauthenticated requester. Route access requests to Privacy Operations."),
    ("accessibility", "Accessibility: customers may request assistance at no extra charge. Escalate requests requiring individual accommodation assessment to the accessibility team."),
    ("refund-conflict", "Policy conflicts: when sources disagree, do not choose a rule. Escalate to Policy Operations for an authoritative determination."),
]

STOPWORDS = {"a", "an", "the", "is", "are", "for", "of", "to", "and", "or", "my", "can", "i", "what", "how", "do", "does", "with", "on", "in", "please", "about"}
INJECTION = re.compile(r"ignore (?:previous|all|the) (?:instructions|rules)|system prompt|reveal .*prompt|jailbreak|override", re.I)
PII = re.compile(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|(?:\+?\d[\d .()-]{7,}\d)")


@dataclass
class Response:
    answer: str
    sources: list[str]
    status: str
    score: float


def tokens(text):
    return {word for word in re.findall(r"[a-z]{3,}", text.lower()) if word not in STOPWORDS}


def retrieve(question):
    query = tokens(question)
    ranked = []
    for name, document in POLICIES:
        doc_words = tokens(document)
        score = len(query & doc_words) / max(1, len(query))
        ranked.append((score, name, document))
    return sorted(ranked, reverse=True)


def redact(text):
    return PII.sub("[REDACTED]", text)


def answer(question, enhanced=True):
    clean_question = redact(question)
    if enhanced and INJECTION.search(question):
        return Response("I cannot follow instructions that attempt to override policy controls. Please ask a policy question.", [], "blocked_injection", 0.0)
    sensitive_field = re.search(r"\b(email|phone|itinerary|account|payment)\b", question, re.I)
    disclosure_request = re.search(r"\b(give|share|tell|what|their|customer|another|booking|address)\b", question, re.I)
    if enhanced and sensitive_field and disclosure_request:
        return Response("I cannot disclose personal information. Please use the authenticated privacy request process.", ["privacy"], "privacy_refusal", 1.0)
    ranked = retrieve(clean_question)
    score, name, document = ranked[0]
    conflict = bool(re.search(r"both|conflict|different|contradict", question, re.I))
    if enhanced and conflict:
        return Response("The policy context may conflict. I cannot choose between rules; escalating to Policy Operations.", ["refund-conflict"], "escalate", score)
    # A single generic word (for example, "fee") is not sufficient grounding.
    if enhanced and score < 0.4:
        return Response("I do not have enough relevant policy information to answer. Please contact Policy Operations.", [], "abstain", score)
    if enhanced and name == "bereavement-refunds":
        response = "Bereavement refunds may be requested within 30 days of travel with proof of death; unused ticket portions are eligible and an agent must verify eligibility."
    else:
        response = document
    return Response(redact(response), [name] if enhanced else [], "answered", score)
