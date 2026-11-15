"""PostgreSQL persistence for chat sessions, redacted messages, tickets and cost telemetry."""

import json
import os
import re
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from sqlalchemy.pool import StaticPool

from app.config import get_settings

DATABASE_URL = os.getenv("DATABASE_URL") or get_settings().database_url
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)

is_memory_sqlite = DATABASE_URL in ("sqlite://", "sqlite:///:memory:")
engine_kwargs: dict = {
    "connect_args": {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
    "pool_pre_ping": True,
}
if is_memory_sqlite:
    engine_kwargs["poolclass"] = StaticPool

engine = create_engine(DATABASE_URL, **engine_kwargs)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class ModelQuotaRow(Base):
    __tablename__ = "model_quota_windows"
    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    known_cost: Mapped[float] = mapped_column(Float, default=0, nullable=False)
    unknown_cost_requests: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class ModelQuotaLeaseRow(Base):
    __tablename__ = "model_quota_leases"
    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    counter_id: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    remaining: Mapped[int] = mapped_column(Integer, nullable=False)
    expires_at: Mapped[float] = mapped_column(Float, index=True, nullable=False)


class SessionRow(Base):
    __tablename__ = "sessions"
    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    state: Mapped[dict] = mapped_column(JSON, default=dict)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC))


class RevokedAccessTokenRow(Base):
    __tablename__ = "revoked_access_tokens"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    expires_at: Mapped[float] = mapped_column(Float, index=True, nullable=False)


class AccessSessionRow(Base):
    __tablename__ = "access_sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    idle_expires_at: Mapped[float] = mapped_column(Float, nullable=False)
    idle_timeout_seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    expires_at: Mapped[float] = mapped_column(Float, index=True, nullable=False)


class ConversationRow(Base):
    __tablename__ = "conversations"
    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    status: Mapped[str] = mapped_column(String(20), default="active")
    owner_id: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    state_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC))
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC))


class MessageRow(Base):
    __tablename__ = "messages"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    # The existing PostgreSQL schema names this foreign key conversation_id.
    # Keep the session_id Python attribute used by the intent pipeline.
    session_id: Mapped[str] = mapped_column("conversation_id", String(100), index=True)
    role: Mapped[str] = mapped_column(String(20))
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC))


class HandoffRow(Base):
    __tablename__ = "handoffs"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    session_id: Mapped[str] = mapped_column(String(100), index=True)
    intent: Mapped[str] = mapped_column(String(40))
    reason: Mapped[str] = mapped_column(Text)
    summary: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class LLMCallRow(Base):
    __tablename__ = "llm_calls"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    session_id: Mapped[str] = mapped_column(String(100))
    model: Mapped[str] = mapped_column(String(100))
    input_tokens: Mapped[int] = mapped_column(default=0)
    output_tokens: Mapped[int] = mapped_column(default=0)
    cost_usd: Mapped[float] = mapped_column(Float, default=0)
    latency_ms: Mapped[float] = mapped_column(Float, default=0)
    intent: Mapped[str] = mapped_column(String(40))
    verifier_pass: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC))


class UserRow(Base):
    __tablename__ = "app_users"
    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    role: Mapped[str] = mapped_column(String(20), default="customer", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    must_change_password: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false", nullable=False)
    failed_login_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    failed_login_window_started_at: Mapped[float | None] = mapped_column(Float, nullable=True)
    login_locked_until: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC), nullable=False
    )

    __table_args__ = (
        CheckConstraint("role IN ('customer', 'staff', 'admin')", name="ck_app_users_role"),
    )


class LeadRow(Base):
    __tablename__ = "leads"
    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(100), ForeignKey("app_users.id"), nullable=False, index=True)
    conversation_id: Mapped[str | None] = mapped_column(String(100), ForeignKey("conversations.id"), nullable=True)
    kind: Mapped[str] = mapped_column(String(50), default="purchase_advice", nullable=False)
    vehicle_id: Mapped[str] = mapped_column(String(100), nullable=False)
    preferred_branch_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    customer_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    customer_phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    amount_vnd: Mapped[float] = mapped_column(Float, default=0, nullable=False)
    months: Mapped[int | None] = mapped_column(Integer, nullable=True)
    estimated_monthly_payment_vnd: Mapped[float | None] = mapped_column(Float, nullable=True)
    conversation_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    review_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="pending_review", nullable=False)
    reviewed_by: Mapped[str | None] = mapped_column(String(100), ForeignKey("app_users.id"), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC), nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('pending_review', 'approved', 'rejected', 'confirmed', 'needs_info')",
            name="ck_leads_status",
        ),
        Index("ix_leads_user_id_created_at", "user_id", "created_at"),
        Index("ix_leads_status_created_at", "status", "created_at"),
    )


class NotificationRow(Base):
    __tablename__ = "notifications"
    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(100), ForeignKey("app_users.id"), nullable=False, index=True)
    lead_id: Mapped[str | None] = mapped_column(String(100), ForeignKey("leads.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    kind: Mapped[str] = mapped_column(String(50), default="lead_status", nullable=False)
    link: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC), nullable=False)

    __table_args__ = (
        Index("ix_notifications_user_id_created_at", "user_id", "created_at"),
        Index("ix_notifications_user_id_is_read", "user_id", "is_read"),
    )


class BugReportRow(Base):
    __tablename__ = "bug_reports"
    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    reporter_user_id: Mapped[str] = mapped_column(String(100), ForeignKey("app_users.id"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="open", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC), nullable=False)

    __table_args__ = (CheckConstraint("status IN ('open', 'in_progress', 'resolved')", name="ck_bug_reports_status"),)


class TrialParticipantRow(Base):
    __tablename__ = "trial_participants"
    user_id: Mapped[str] = mapped_column(String(100), ForeignKey("app_users.id"), primary_key=True)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    enrolled_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=lambda: datetime.now(UTC))


class TrialEventRow(Base):
    __tablename__ = "trial_events"
    user_id: Mapped[str] = mapped_column(String(100), ForeignKey("trial_participants.user_id"), primary_key=True)
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(40), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=lambda: datetime.now(UTC))
    __table_args__ = (Index("ix_trial_events_time_user", "created_at", "user_id"),)


class TrialFeedbackRow(Base):
    __tablename__ = "trial_feedback"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(100), ForeignKey("trial_participants.user_id"), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(20), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="open")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=lambda: datetime.now(UTC))
    __table_args__ = (
        CheckConstraint("status IN ('open', 'in_progress', 'resolved')", name="ck_trial_feedback_status"),
        CheckConstraint("category IN ('feedback', 'bug')", name="ck_trial_feedback_category"),
        CheckConstraint("rating IS NULL OR (rating >= 1 AND rating <= 5)", name="ck_trial_feedback_rating"),
    )


class AuditLogRow(Base):
    __tablename__ = "audit_logs"
    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    actor_user_id: Mapped[str | None] = mapped_column(String(100), ForeignKey("app_users.id"), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    target_type: Mapped[str] = mapped_column(String(50), nullable=False)
    target_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC), nullable=False)


def redact(s: str) -> str:
    s = re.sub(r"(?<!\d)(?:\+?84|0)\d{8,10}(?!\d)", "[PHONE]", s)
    return re.sub(r"\b\d{9,12}\b", "[ID]", s)


def redact_state(state):
    state = dict(state)
    state["history"] = [{**turn, "content": redact(turn.get("content", ""))} for turn in state.get("history", [])]
    if state.get("slots"):
        state["slots"] = {k: (redact(v) if isinstance(v, str) else v) for k, v in state["slots"].items()}
    def redact_nested(value):
        if isinstance(value, str):
            return redact(value)
        if isinstance(value, dict):
            return {key: redact_nested(child) for key, child in value.items()}
        if isinstance(value, list):
            return [redact_nested(child) for child in value]
        return value
    if state.get("native_memory"):
        original_memory = state["native_memory"]
        state["native_memory"] = redact_nested(original_memory)
        # Operational contact data for an explicitly prepared lead is separate
        # from redacted conversation/logs. Retain only a validated phone field,
        # never arbitrary strings or unstructured summaries.
        contact = original_memory.get("finance_contact") or {}
        phone = contact.get("customer_phone")
        if isinstance(phone, str) and re.fullmatch(r"(?:\+?84|0)(?:3|5|7|8|9)\d{8}", phone):
            state["native_memory"]["finance_contact"]["customer_phone"] = phone
        pending = original_memory.get("pending_action") or {}
        phone = (pending.get("arguments") or {}).get("customer_phone")
        if (pending.get("tool_name") == "create_finance_request" and isinstance(phone, str)
                and re.fullmatch(r"(?:\+?84|0)(?:3|5|7|8|9)\d{8}", phone)):
            state["native_memory"]["pending_action"]["arguments"]["customer_phone"] = phone
    return state


def init_db():
    if DATABASE_URL in ("sqlite://", "sqlite:///:memory:"):
        Base.metadata.create_all(bind=engine)
        return
    from alembic import command
    from alembic.config import Config

    config = Config(str(Path(__file__).resolve().parent / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", DATABASE_URL.replace("%", "%%"))
    command.upgrade(config, "head")


def save_turn(session_id, state, message, reply, metrics, ticket=None, owner_id=None):
    # State, messages and telemetry are committed together. A retry with the
    # same resulting state is assigned the same row IDs, so it cannot duplicate
    # a completed turn's transcript or cost records.
    safe_state = redact_state(state)
    fingerprint = sha256(
        json.dumps(
            {"session_id": session_id, "state": safe_state},
            ensure_ascii=False,
            sort_keys=True,
            default=str,
        ).encode("utf-8")
    ).hexdigest()
    turn_id = uuid5(NAMESPACE_URL, f"vehicle-agent-turn:{session_id}:{fingerprint}")
    with SessionLocal.begin() as db:
        conversation = db.get(ConversationRow, session_id)
        if conversation is None:
            conversation = ConversationRow(id=session_id, status="active", owner_id=owner_id)
            db.add(conversation)
        elif owner_id is not None and conversation.owner_id != owner_id:
            raise PermissionError("Conversation owner mismatch")
        conversation.state_json = safe_state
        conversation.updated_at = datetime.now(UTC)
        row = db.get(SessionRow, session_id) or SessionRow(id=session_id)
        row.state = safe_state
        row.updated_at = datetime.now(UTC)
        db.add(row)
        for role, content in (("user", message), ("assistant", reply)):
            message_id = str(uuid5(NAMESPACE_URL, f"{turn_id}:{role}"))
            if not db.get(MessageRow, message_id):
                db.add(
                    MessageRow(
                        id=message_id,
                        session_id=session_id,
                        role=role,
                        content=redact(content),
                    )
                )
        # Persist only calls with provider-reported usage and configured pricing.
        # Unknown usage/cost remains unavailable; never manufacture a zero-cost row.
        calls = [call for call in (metrics.get("llm_calls") or []) if call.get("cost_usd") is not None]
        for index, call in enumerate(calls):
            call_id = str(uuid5(NAMESPACE_URL, f"{turn_id}:call:{index}"))
            if db.get(LLMCallRow, call_id):
                continue
            db.add(
                LLMCallRow(
                    id=call_id,
                    session_id=session_id,
                    model=call["model"],
                    input_tokens=call["input_tokens"],
                    output_tokens=call["output_tokens"],
                    cost_usd=call["cost_usd"],
                    latency_ms=metrics["latency_ms"],
                    intent=metrics["intent"],
                    verifier_pass=metrics.get("verifier_pass", True),
                )
            )
        if ticket and not db.get(HandoffRow, ticket["id"]):
            db.add(
                HandoffRow(
                    id=ticket["id"],
                    session_id=session_id,
                    intent=ticket["intent"],
                    reason=ticket["reason"],
                    summary=redact(ticket["summary"]),
                )
            )


def get_session(session_id):
    with SessionLocal() as db:
        row = db.get(SessionRow, session_id)
        if not row:
            return None
        data = dict(row.state)
        data["history"] = [{**turn, "content": redact(turn.get("content", ""))} for turn in data.get("history", [])]
        return data
