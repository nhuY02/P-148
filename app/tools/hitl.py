from datetime import UTC, datetime
from uuid import uuid4


class HandoffStore:
    """Runtime store is replaced by SQL persistence in app.persistence; interface stays typed."""

    def __init__(self):
        self.items = []

    def create(
        self,
        reason: str,
        summary: str,
        intent: str,
        session_id: str,
        model: str | None = None,
        problem: str | None = None,
    ):
        existing = next(
            (
                row for row in self.items
                if row["status"] == "pending"
                and row["session_id"] == session_id
                and row["intent"] == intent
                and row["reason"] == reason
                and row["summary"] == summary
                and row.get("model") == model
            ),
            None,
        )
        if existing:
            return existing
        row = {
            "id": str(uuid4()),
            "reason": reason,
            "summary": summary,
            "intent": intent,
            "session_id": session_id,
            "model": model,
            "problem": problem,
            "status": "pending",
            "created_at": datetime.now(UTC).isoformat(),
        }
        self.items.append(row)
        return row


def handoff_to_human(store, reason, summary, intent, session_id, model=None):
    return store.create(reason, summary, intent, session_id, model)


def create_complaint_ticket(store, model, problem, summary, session_id):
    return store.create("complaint", summary, "complaint", session_id, model, problem)
