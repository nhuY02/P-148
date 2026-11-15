"""Leads management routes with RBAC, PostgreSQL persistence, and input validation."""

import json
import re
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal
from uuid import NAMESPACE_URL, uuid4, uuid5

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.api.deps import get_current_user, get_db, require_staff, require_user
from app.api.notifications_routes import (
    manager,
    notif_to_dict,
)
from app.persistence import AuditLogRow, LeadRow, NotificationRow, UserRow
from app.tools.catalog import catalog
from app.tools.catalog import price as catalog_price
from app.input_validation import LIMITS, bounded_number, input_warnings

router = APIRouter(prefix="/leads", tags=["leads"])

ROOT = Path(__file__).resolve().parents[2]
PHONE_REGEX = re.compile(r"^(?:\+?84|0)(?:3|5|7|8|9)\d{8}$")
ALLOWED_STATUSES = {"pending_review", "approved", "rejected", "confirmed", "needs_info"}


@lru_cache(maxsize=1)
def get_valid_branch_ids() -> set[str]:
    valid = {"huy-hieu-long-bien", "huy_hieu_long_bien"}
    loc_file = ROOT / "data_v4" / "operational" / "dealer_locations.json"
    if loc_file.exists():
        try:
            data = json.loads(loc_file.read_text(encoding="utf-8"))
            for loc in data.get("locations", []):
                lid = loc.get("location_id")
                if lid:
                    valid.add(lid)
                    valid.add(lid.replace("_", "-"))
        except Exception:
            pass
    return valid


def validate_vietnamese_phone(phone: str | None) -> str:
    if not phone:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Số điện thoại là bắt buộc.",
        )
    cleaned = re.sub(r"[\s\.\-\(\)]", "", phone.strip())
    if not PHONE_REGEX.match(cleaned):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Số điện thoại không hợp lệ theo định dạng Việt Nam.",
        )
    return cleaned


def validate_vehicle_catalog(vehicle_id: str) -> None:
    vehicles = catalog()
    valid_ids = {v.get("vehicle_id") for v in vehicles if isinstance(v, dict)}
    if vehicle_id not in valid_ids:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Mẫu xe '{vehicle_id}' không tồn tại trong danh mục xe.",
        )


def validate_branch(branch_id: str | None) -> None:
    if branch_id and branch_id not in get_valid_branch_ids():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Điểm bán '{branch_id}' không hợp lệ hoặc không có trong hệ thống.",
        )


class LeadCreateBody(BaseModel):
    model_config = ConfigDict(extra="ignore", allow_inf_nan=False, strict=True)

    kind: Literal["purchase_advice", "deposit", "installment"] = "purchase_advice"
    vehicle_id: str = Field(min_length=1, max_length=100)
    preferred_branch_id: str | None = Field(default=None, max_length=100)
    customer_name: str | None = Field(default=None, max_length=255)
    customer_phone: str | None = Field(default=None, max_length=50)
    amount_vnd: float = Field(default=0, ge=0, le=LIMITS["vehicle_price_max"])
    months: int | None = Field(default=None, ge=LIMITS["months_min"], le=LIMITS["months_max"])
    estimated_monthly_payment_vnd: float | None = Field(default=None, gt=0, le=LIMITS["vehicle_price_max"])
    monthly_income_vnd: float | None = Field(default=None, gt=0, le=LIMITS["income_max"])
    conversation_summary: str | None = Field(default=None, max_length=2000)
    request_key: str | None = Field(default=None, min_length=1, max_length=100)


class LeadStatusBody(BaseModel):
    model_config = ConfigDict(extra="ignore")

    status: str
    review_note: str | None = Field(default=None, max_length=2000)


def validate_financial_lead(body: LeadCreateBody) -> None:
    if body.kind not in {"deposit", "installment"}:
        return
    row = next((r for r in catalog() if r.get("vehicle_id") == body.vehicle_id), None)
    price = catalog_price(row) if row else None
    try:
        bounded_number("Giá tham khảo trong danh mục xe (VND)", price, LIMITS["vehicle_price_max"])
    except ValueError:
        raise HTTPException(422, "Chưa có giá tham khảo trong danh mục xe hợp lệ để đối chiếu số tiền. Vui lòng gửi yêu cầu tư vấn để nhân viên xác nhận.") from None
    if body.kind == "deposit" and not 0 < body.amount_vnd <= price:
        raise HTTPException(422, "Tiền đặt cọc phải lớn hơn 0 và không vượt giá xe được ghi trong danh mục.")
    if body.kind == "installment":
        if body.amount_vnd >= price:
            raise HTTPException(422, "Tiền trả trước phải nhỏ hơn giá xe được ghi trong danh mục.")
        if body.months is None:
            raise HTTPException(422, "Vui lòng chọn kỳ hạn trả góp từ 6 đến 60 tháng.")
        if body.estimated_monthly_payment_vnd is not None and body.estimated_monthly_payment_vnd > price:
            raise HTTPException(422, "Khoản góp tháng ước tính không hợp lệ so với giá xe được ghi trong danh mục. Vui lòng tính lại.")


def lead_to_dict(row: LeadRow) -> dict:
    return {
        "lead_id": row.id,
        "kind": row.kind,
        "status": row.status,
        "vehicle_id": row.vehicle_id,
        "preferred_branch_id": row.preferred_branch_id,
        "customer_name": row.customer_name,
        "customer_phone": row.customer_phone,
        "amount_vnd": row.amount_vnd,
        "months": row.months,
        "estimated_monthly_payment_vnd": row.estimated_monthly_payment_vnd,
        "conversation_summary": row.conversation_summary,
        "review_note": row.review_note,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "reviewed_at": row.reviewed_at.isoformat() if row.reviewed_at else None,
    }


@router.post("", response_model=dict)
async def create_lead(
    body: LeadCreateBody,
    current_user: Annotated[UserRow, Depends(require_user)],
    db: Annotated[Session, Depends(get_db)],
):
    return await create_lead_record(body, current_user, db)


async def create_lead_record(body: LeadCreateBody, current_user: UserRow, db: Session):
    """One persistence/notification path for forms and confirmed AI requests."""
    lead_id = ("lead-" + uuid5(NAMESPACE_URL, current_user.id + ":" + body.request_key).hex
               if body.request_key else f"lead-{uuid4().hex[:8]}")
    existing = db.get(LeadRow, lead_id)
    if existing:
        return lead_to_dict(existing)
    cleaned_phone = validate_vietnamese_phone(body.customer_phone)
    validate_vehicle_catalog(body.vehicle_id)
    validate_branch(body.preferred_branch_id)
    validate_financial_lead(body)

    name = (body.customer_name or current_user.full_name or "Khách hàng").strip()
    if len(name) < 2:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Tên khách hàng phải có ít nhất 2 ký tự.",
        )

    now = datetime.now(UTC)

    lead = LeadRow(
        id=lead_id,
        user_id=current_user.id,
        kind=body.kind or "purchase_advice",
        status="pending_review",  # Server-enforced initial status
        vehicle_id=body.vehicle_id,
        preferred_branch_id=body.preferred_branch_id,
        customer_name=name,
        customer_phone=cleaned_phone,
        amount_vnd=body.amount_vnd,
        months=body.months,
        estimated_monthly_payment_vnd=body.estimated_monthly_payment_vnd,
        conversation_summary=body.conversation_summary,
        review_note=None,
        reviewed_by=None,
        reviewed_at=None,
        created_at=now,
        updated_at=now,
    )
    db.add(lead)
    db.add(AuditLogRow(id=f"audit-{uuid4().hex}", actor_user_id=current_user.id, action="lead_created",
                       target_type="lead", target_id=lead.id, details=f"{lead.kind} · {lead.vehicle_id}", created_at=now))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.get(LeadRow, lead_id) if body.request_key else None
        if existing:
            return lead_to_dict(existing)
        raise
    db.refresh(lead)

    staff_users = (
        db.query(UserRow)
        .filter(UserRow.role == "staff", UserRow.is_active.is_(True))
        .all()
    )
    kind_label = {
        "installment": "trả góp",
        "deposit": "đặt cọc",
        "purchase_advice": "tư vấn mua xe",
    }.get(lead.kind, "mới")
    staff_event = {
        "type": "notification",
        "data": {
            "id": f"lead-created-{lead.id}",
            "lead_id": lead.id,
            "title": "Có yêu cầu mới cần xử lý",
            "message": f"{name} vừa gửi yêu cầu {kind_label} cho xe {lead.vehicle_id} (mã {lead.id}).",
            "kind": "lead_created",
            "link": "/staff",
            "is_read": False,
            "created_at": now.isoformat(),
        },
    }
    for staff_user in staff_users:
        await manager.send_to_user(
            staff_user.id,
            {
                **staff_event,
                "data": {**staff_event["data"], "user_id": staff_user.id},
            },
        )

    return {**lead_to_dict(lead), "warnings": input_warnings(income=body.monthly_income_vnd)}


@router.get("/mine", response_model=dict)
def list_my_leads(
    current_user: Annotated[UserRow, Depends(require_user)],
    db: Annotated[Session, Depends(get_db)],
):
    rows = (
        db.query(LeadRow)
        .filter(LeadRow.user_id == current_user.id)
        .order_by(LeadRow.created_at.desc())
        .all()
    )
    items = [lead_to_dict(r) for r in rows]
    return {"items": items, "count": len(items)}


@router.get("", response_model=dict)
def list_staff_leads(
    _staff: Annotated[UserRow, Depends(require_staff)],
    db: Annotated[Session, Depends(get_db)],
    status_filter: Annotated[str | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    query = db.query(LeadRow)
    if status_filter:
        query = query.filter(LeadRow.status == status_filter)

    total = query.count()
    rows = query.order_by(LeadRow.created_at.desc()).offset(offset).limit(limit).all()
    items = [lead_to_dict(r) for r in rows]
    return {"items": items, "count": total}


@router.get("/{lead_id}", response_model=dict)
def get_lead_by_id(
    lead_id: str,
    current_user: Annotated[UserRow, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    lead = db.get(LeadRow, lead_id)
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy yêu cầu.")

    # Restrict to owner or staff
    if current_user.role != "staff" and lead.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy yêu cầu.")

    return lead_to_dict(lead)


@router.patch("/{lead_id}/status", response_model=dict)
async def update_lead_status(
    lead_id: str,
    body: LeadStatusBody,
    current_user: Annotated[UserRow, Depends(require_staff)],
    db: Annotated[Session, Depends(get_db)],
):
    if body.status not in ALLOWED_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Trạng thái không hợp lệ. Phải thuộc: {', '.join(sorted(ALLOWED_STATUSES))}",
        )

    lead = db.get(LeadRow, lead_id)
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy yêu cầu.")

    now = datetime.now(UTC)
    lead.status = body.status
    lead.review_note = body.review_note
    lead.reviewed_by = current_user.id
    lead.reviewed_at = now
    lead.updated_at = now
    db.add(AuditLogRow(id=f"audit-{uuid4().hex}", actor_user_id=current_user.id, action="lead_status_changed",
                       target_type="lead", target_id=lead.id, details=body.status, created_at=now))

    # Generate real-time notification for the user
    status_titles = {
        "approved": "Yêu cầu của bạn đã được duyệt",
        "confirmed": "Yêu cầu đã được xác nhận tiếp nhận",
        "rejected": "Yêu cầu đã bị từ chối",
        "needs_info": "Yêu cầu cần bổ sung thông tin",
    }
    title = status_titles.get(body.status, "Cập nhật trạng thái yêu cầu")

    status_labels = {
        "approved": "Đã duyệt",
        "confirmed": "Đã xác nhận tiếp nhận",
        "rejected": "Từ chối",
        "needs_info": "Cần bổ sung thông tin",
    }
    status_label = status_labels.get(body.status, body.status)
    kind_label = (
        "Trả góp"
        if lead.kind == "installment"
        else ("Đặt cọc" if lead.kind == "deposit" else "Tư vấn mua xe")
    )

    msg_parts = [
        f"Nhân viên đã cập nhật trạng thái yêu cầu {kind_label} (mã {lead.id[:12]}) sang: {status_label}."
    ]
    if body.review_note:
        msg_parts.append(f"Ghi chú: {body.review_note}")
    message = " ".join(msg_parts)

    notif = NotificationRow(
        id=f"notif-{uuid4().hex[:10]}",
        user_id=lead.user_id,
        lead_id=lead.id,
        title=title,
        message=message,
        kind="lead_status",
        link="/history",
        is_read=False,
        created_at=now,
    )
    db.add(notif)
    db.commit()
    db.refresh(lead)
    db.refresh(notif)

    # Real-time WebSocket push to the user
    try:
        notif_dict = notif_to_dict(notif)
        unread_count = (
            db.query(NotificationRow)
            .filter(NotificationRow.user_id == lead.user_id, NotificationRow.is_read.is_(False))
            .count()
        )
        await manager.send_to_user(
            lead.user_id,
            {
                "type": "notification",
                "data": notif_dict,
                "unread_count": unread_count,
            },
        )
    except Exception:
        pass

    return lead_to_dict(lead)
