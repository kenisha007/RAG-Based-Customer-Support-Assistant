from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4


@dataclass
class EscalationTicket:
    ticket_id: str
    query: str
    reason: str
    context_preview: str
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    status: str = "open"


def create_ticket(query: str, reason: str, context: str) -> EscalationTicket:
    """Create an in-memory HITL escalation ticket."""
    preview = context[:700].replace("\n", " ")
    return EscalationTicket(
        ticket_id=f"HITL-{uuid4().hex[:8].upper()}",
        query=query,
        reason=reason,
        context_preview=preview,
    )

