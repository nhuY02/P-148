"""Trial monitoring: explicit enrollment, bounded events, admin-only reports."""
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_admin, require_user
from app.api.admin_routes import _log
from app.persistence import LeadRow, TrialEventRow, TrialFeedbackRow, TrialParticipantRow, UserRow

router = APIRouter(tags=["trial"])
Db = Annotated[Session, Depends(get_db)]
Admin = Annotated[UserRow, Depends(require_admin)]
Customer = Annotated[UserRow, Depends(require_user)]
EventName = Literal["home_view", "advisor_view", "vehicles_view", "vehicle_view", "cost_view",
                    "installment_view", "stores_view", "deposit_view", "compare_view",
                    "chat_completed", "chat_failed", "cost_completed", "cost_failed",
                    "installment_completed", "installment_failed"]
Status = Literal["open", "in_progress", "resolved"]


class StrictBody(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Enrollment(StrictBody):
    email: str = Field(min_length=3, max_length=255)
    active: bool = True


class Activity(StrictBody):
    id: UUID
    name: EventName


class Feedback(StrictBody):
    id: UUID
    category: Literal["feedback", "bug"]
    message: str = Field(min_length=5, max_length=3000)
    rating: int | None = Field(default=None, ge=1, le=5, strict=True)

    @field_validator("message")
    @classmethod
    def trim_message(cls, value):
        if len(value.strip()) < 5:
            raise ValueError("Vui lòng mô tả ít nhất 5 ký tự.")
        return value.strip()


class FeedbackStatus(StrictBody):
    status: Status


def _participant(user, db):
    row = db.get(TrialParticipantRow, user.id)
    if user.role != "customer" or not row or not row.active:
        raise HTTPException(403, "Tài khoản chưa tham gia hoặc đã tạm dừng dùng thử.")
    return row


def _iso(value):
    return value.replace(tzinfo=UTC).isoformat() if value else None


@router.get("/trial/status")
def trial_status(user: Customer, db: Db):
    row = db.get(TrialParticipantRow, user.id)
    return {"active": bool(user.role == "customer" and row and row.active)}


@router.post("/trial/events")
def record_event(body: Activity, user: Customer, db: Db):
    _participant(user, db)
    identity = (user.id, str(body.id))
    if db.get(TrialEventRow, identity):
        return {"recorded": False}
    now = datetime.now(UTC)
    # Bound storage per enrolled account without accepting arbitrary payloads.
    if db.query(TrialEventRow).filter(TrialEventRow.user_id == user.id,
                                    TrialEventRow.created_at >= now - timedelta(days=1)).count() >= 2000:
        raise HTTPException(429, "Đã đạt giới hạn ghi nhận hoạt động trong ngày.")
    db.add(TrialEventRow(user_id=user.id, id=str(body.id), name=body.name, created_at=now))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        if db.get(TrialEventRow, identity):
            return {"recorded": False}
        raise
    return {"recorded": True}


@router.post("/trial/feedback", status_code=201)
def submit_feedback(body: Feedback, user: Customer, db: Db):
    _participant(user, db)
    existing = db.get(TrialFeedbackRow, str(body.id))
    if existing:
        if existing.user_id != user.id:
            raise HTTPException(409, "Mã phản hồi đã được sử dụng.")
        return {"id": existing.id}
    if db.query(TrialFeedbackRow).filter(TrialFeedbackRow.user_id == user.id,
        TrialFeedbackRow.created_at >= datetime.now(UTC) - timedelta(days=1)).count() >= 50:
        raise HTTPException(429, "Đã đạt giới hạn phản hồi trong ngày.")
    row = TrialFeedbackRow(id=str(body.id), user_id=user.id, category=body.category,
                           message=body.message, rating=body.rating)
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.get(TrialFeedbackRow, str(body.id))
        if existing and existing.user_id == user.id:
            return {"id": existing.id}
        raise HTTPException(409, "Mã phản hồi đã được sử dụng.") from None
    return {"id": row.id}


@router.post("/admin/trial/participants")
def enroll(body: Enrollment, admin: Admin, db: Db):
    user = db.query(UserRow).filter(func.lower(UserRow.email) == body.email.strip().lower()).first()
    if not user or user.role != "customer" or not user.is_active:
        raise HTTPException(422, "Email phải thuộc một tài khoản khách hàng đang hoạt động.")
    row = db.get(TrialParticipantRow, user.id)
    if not row:
        if not body.active:
            raise HTTPException(404, "Tài khoản chưa có trong nhóm dùng thử.")
        row = TrialParticipantRow(user_id=user.id, active=True)
        db.add(row)
    else:
        row.active = body.active
    _log(db, admin, "trial_enrollment_changed", "user", user.id, "active" if body.active else "paused")
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Danh sách đã thay đổi. Vui lòng tải lại và thử lại.") from None
    return {"user_id": user.id, "active": row.active}


@router.get("/admin/trial/report")
def report(admin: Admin, db: Db, days: Annotated[int, Query(ge=1, le=90)] = 7,
           page: Annotated[int, Query(ge=1, le=10000)] = 1):
    now = datetime.now(UTC)
    start = now - timedelta(days=days)
    cohort = db.query(TrialParticipantRow).join(UserRow, UserRow.id == TrialParticipantRow.user_id).filter(UserRow.role == "customer")
    ids = cohort.with_entities(TrialParticipantRow.user_id)
    events = db.query(TrialEventRow).filter(TrialEventRow.user_id.in_(ids),
        TrialEventRow.created_at >= start, TrialEventRow.created_at <= now)
    activity = events.with_entities(TrialEventRow.user_id, func.count(), func.min(TrialEventRow.created_at),
        func.max(TrialEventRow.created_at), func.count(func.distinct(func.date(TrialEventRow.created_at)))).group_by(TrialEventRow.user_id).all()
    by_user = {r[0]: r for r in activity}
    breakdown = events.with_entities(TrialEventRow.name, func.count(), func.count(func.distinct(TrialEventRow.user_id))).group_by(TrialEventRow.name).all()
    leads = db.query(LeadRow.user_id, func.count()).join(TrialParticipantRow, TrialParticipantRow.user_id == LeadRow.user_id).filter(
        LeadRow.user_id.in_(ids), LeadRow.created_at >= start, LeadRow.created_at >= TrialParticipantRow.enrolled_at,
        LeadRow.created_at <= now).group_by(LeadRow.user_id).all()
    lead_counts = dict(leads)
    feedback = db.query(TrialFeedbackRow).filter(TrialFeedbackRow.user_id.in_(ids),
        TrialFeedbackRow.created_at >= start, TrialFeedbackRow.created_at <= now)
    total_feedback, avg_rating = feedback.with_entities(func.count(), func.avg(TrialFeedbackRow.rating)).one()
    items = []
    for participant, user in cohort.with_entities(TrialParticipantRow, UserRow).order_by(TrialParticipantRow.enrolled_at.desc(), TrialParticipantRow.user_id).offset((page-1)*20).limit(20).all():
        act = by_user.get(user.id)
        items.append({"user_id": user.id, "email": user.email, "name": user.full_name,
            "active": participant.active, "enrolled_at": _iso(participant.enrolled_at),
            "events": act[1] if act else 0, "last_seen": _iso(act[3]) if act else None,
            "active_days": act[4] if act else 0, "requests": lead_counts.get(user.id, 0)})
    return {"start": _iso(start), "end": _iso(now), "page": page, "page_size": 20, "total": cohort.count(),
        "summary": {"enrolled": cohort.count(), "tracking": cohort.filter(TrialParticipantRow.active.is_(True)).count(),
                    "used": len(activity), "returned": sum(1 for r in activity if r[4] >= 2),
                    "requests": sum(lead_counts.values()), "feedback": total_feedback,
                    "open_feedback": feedback.filter(TrialFeedbackRow.status != "resolved").count(),
                    "average_rating": round(avg_rating, 2) if avg_rating is not None else None},
        "features": [{"name": r[0], "events": r[1], "users": r[2]} for r in breakdown], "participants": items}


@router.get("/admin/trial/participants/{user_id}")
def participant_detail(user_id: str, admin: Admin, db: Db,
                       days: Annotated[int, Query(ge=1, le=90)] = 7):
    if not db.get(TrialParticipantRow, user_id):
        raise HTTPException(404, "Không tìm thấy người dùng thử.")
    start = datetime.now(UTC) - timedelta(days=days)
    events = db.query(TrialEventRow).filter(TrialEventRow.user_id == user_id, TrialEventRow.created_at >= start)
    return {"total": events.count(), "limit": 50, "items": [{"id": r.id, "name": r.name, "created_at": _iso(r.created_at)}
        for r in events.order_by(TrialEventRow.created_at.desc()).limit(50).all()]}


@router.get("/admin/trial/feedback")
def feedback_list(admin: Admin, db: Db, days: Annotated[int, Query(ge=1, le=90)] = 7,
                  page: Annotated[int, Query(ge=1, le=10000)] = 1):
    query = db.query(TrialFeedbackRow, UserRow.email).join(UserRow, UserRow.id == TrialFeedbackRow.user_id).filter(
        TrialFeedbackRow.created_at >= datetime.now(UTC) - timedelta(days=days))
    return {"total": query.count(), "page": page, "page_size": 20,
        "items": [{"id": r.id, "email": email, "category": r.category, "message": r.message, "rating": r.rating,
                   "status": r.status, "created_at": _iso(r.created_at)}
                  for r, email in query.order_by(TrialFeedbackRow.created_at.desc(), TrialFeedbackRow.id).offset((page-1)*20).limit(20).all()]}


@router.patch("/admin/trial/feedback/{feedback_id}")
def set_feedback_status(feedback_id: str, body: FeedbackStatus, admin: Admin, db: Db):
    row = db.get(TrialFeedbackRow, feedback_id)
    if not row:
        raise HTTPException(404, "Không tìm thấy phản hồi.")
    row.status = body.status
    _log(db, admin, "trial_feedback_status_changed", "trial_feedback", row.id, body.status)
    db.commit()
    return {"id": row.id, "status": row.status}
