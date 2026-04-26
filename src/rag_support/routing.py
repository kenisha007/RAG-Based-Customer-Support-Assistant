from dataclasses import dataclass
from enum import StrEnum

from .config import settings


class Intent(StrEnum):
    GENERAL_SUPPORT = "general_support"
    ACCOUNT = "account"
    BILLING = "billing"
    TECHNICAL = "technical"
    COMPLAINT = "complaint"
    HUMAN_REQUEST = "human_request"


ESCALATION_TERMS = {
    "human",
    "agent",
    "manager",
    "refund",
    "legal",
    "complaint",
    "angry",
    "cancel",
    "escalate",
}


@dataclass(frozen=True)
class RouteDecision:
    intent: Intent
    should_escalate: bool
    reason: str
    confidence: float


def detect_intent(query: str) -> Intent:
    text = query.lower()
    if any(word in text for word in ["invoice", "payment", "refund", "charge", "billing"]):
        return Intent.BILLING
    if any(word in text for word in ["password", "login", "account", "profile"]):
        return Intent.ACCOUNT
    if any(word in text for word in ["error", "bug", "not working", "failed", "technical"]):
        return Intent.TECHNICAL
    if any(word in text for word in ["complaint", "angry", "unhappy"]):
        return Intent.COMPLAINT
    if any(word in text for word in ["human", "agent", "representative", "manager"]):
        return Intent.HUMAN_REQUEST
    return Intent.GENERAL_SUPPORT


def decide_route(query: str, retrieval_scores: list[float]) -> RouteDecision:
    intent = detect_intent(query)
    best_confidence = max(retrieval_scores, default=0.0)
    confidence_threshold = 0.12 if settings.rag_mode == "local" else settings.confidence_threshold
    text = query.lower()
    explicit_escalation = any(term in text for term in ESCALATION_TERMS)
    low_confidence = best_confidence < confidence_threshold
    complex_query = len(query.split()) > 45
    should_escalate = explicit_escalation or low_confidence or complex_query

    if explicit_escalation:
        reason = "User requested or implied human support."
    elif low_confidence:
        reason = "Retrieved context confidence is below threshold."
    elif complex_query:
        reason = "Query appears complex and may need human judgement."
    else:
        reason = "Sufficient context found for automated answer."

    return RouteDecision(intent, should_escalate, reason, best_confidence)
