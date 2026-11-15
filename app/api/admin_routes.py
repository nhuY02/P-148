"""Restricted administration endpoints for system operators."""

import json
import re
from datetime import UTC, date, datetime
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_admin, require_user
from app.persistence import AuditLogRow, BugReportRow, LeadRow, UserRow
from app.services.auth import STRONG_PASSWORD_REGEX, hash_password

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/business-overview")
def business_overview(
    _admin: Annotated[UserRow, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    days: Literal["7", "30"] = "30",
    start_date: date | None = None,
    end_date: date | None = None,
):
    from app.services.business_analytics import business_overview as aggregate
    try:
        return aggregate(db, days=int(days), start_date=start_date, end_date=end_date)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


@router.get("/ai-monitoring")
async def ai_monitoring(_admin: Annotated[UserRow, Depends(require_admin)]):
    from app.observability import dashboard
    return await dashboard()


def _log(db: Session, actor: UserRow, action: str, target_type: str, target_id: str | None, details: str = "") -> None:
    db.add(AuditLogRow(id=f"audit-{uuid4().hex}", actor_user_id=actor.id, action=action,
                       target_type=target_type, target_id=target_id, details=details, created_at=datetime.now(UTC)))


@router.get("/overview")
def overview(_admin: Annotated[UserRow, Depends(require_admin)], db: Annotated[Session, Depends(get_db)]):
    return {
        "users": db.query(UserRow).count(),
        "staff": db.query(UserRow).filter(UserRow.role == "staff", UserRow.is_active.is_(True)).count(),
        "admins": db.query(UserRow).filter(UserRow.role == "admin", UserRow.is_active.is_(True)).count(),
        "leads_waiting": db.query(LeadRow).filter(LeadRow.status == "pending_review").count(),
        "bug_reports_open": db.query(BugReportRow).filter(BugReportRow.status != "resolved").count(),
    }


@router.get("/logs")
def list_logs(_admin: Annotated[UserRow, Depends(require_admin)], db: Annotated[Session, Depends(get_db)], limit: Annotated[int, Query(ge=1, le=200)] = 100):
    rows = db.query(AuditLogRow).order_by(AuditLogRow.created_at.desc()).limit(limit).all()
    return {"items": [{"id": r.id, "actor": (db.get(UserRow, r.actor_user_id).email if r.actor_user_id and db.get(UserRow, r.actor_user_id) else "Hệ thống"),
                       "action": r.action, "target_type": r.target_type, "target_id": r.target_id,
                       "details": r.details, "created_at": r.created_at.replace(tzinfo=UTC).isoformat()} for r in rows]}


class BugReportCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=5, max_length=5000)


class BugReportStatus(BaseModel):
    status: str


def _bug_dict(row: BugReportRow, db: Session) -> dict:
    reporter = db.get(UserRow, row.reporter_user_id)
    return {"id": row.id, "title": row.title, "description": row.description, "status": row.status,
            "reporter": reporter.email if reporter else "Tài khoản đã xóa", "created_at": row.created_at.isoformat(),
            "updated_at": row.updated_at.isoformat()}


@router.post("/bug-reports")
def create_bug_report(body: BugReportCreate, current: Annotated[UserRow, Depends(require_user)], db: Annotated[Session, Depends(get_db)]):
    row = BugReportRow(id=f"bug-{uuid4().hex[:12]}", reporter_user_id=current.id,
                       title=body.title.strip(), description=body.description.strip(), status="open",
                       created_at=datetime.now(UTC), updated_at=datetime.now(UTC))
    db.add(row)
    _log(db, current, "bug_report_created", "bug_report", row.id, row.title)
    db.commit()
    return _bug_dict(row, db)


@router.get("/bug-reports")
def list_bug_reports(_admin: Annotated[UserRow, Depends(require_admin)], db: Annotated[Session, Depends(get_db)], status_filter: Annotated[str | None, Query(alias="status")] = None):
    query = db.query(BugReportRow)
    if status_filter:
        query = query.filter(BugReportRow.status == status_filter)
    rows = query.order_by(BugReportRow.created_at.desc()).limit(300).all()
    return {"items": [_bug_dict(row, db) for row in rows]}


@router.patch("/bug-reports/{report_id}")
def update_bug_report(report_id: str, body: BugReportStatus, current: Annotated[UserRow, Depends(require_admin)], db: Annotated[Session, Depends(get_db)]):
    if body.status not in {"open", "in_progress", "resolved"}:
        raise HTTPException(422, "Trạng thái báo lỗi không hợp lệ.")
    row = db.get(BugReportRow, report_id)
    if row is None:
        raise HTTPException(404, "Không tìm thấy báo lỗi.")
    row.status = body.status
    row.updated_at = datetime.now(UTC)
    _log(db, current, "bug_report_status_changed", "bug_report", row.id, body.status)
    db.commit()
    return _bug_dict(row, db)


@router.get("/accounts")
def list_accounts(_admin: Annotated[UserRow, Depends(require_admin)], db: Annotated[Session, Depends(get_db)], limit: Annotated[int, Query(ge=1, le=300)] = 200):
    rows = db.query(UserRow).order_by(UserRow.created_at.desc()).limit(limit).all()
    return {"items": [{"id": r.id, "email": r.email, "full_name": r.full_name, "role": r.role,
                       "is_active": r.is_active, "created_at": r.created_at.isoformat()} for r in rows]}


class AccountUpdate(BaseModel):
    role: str | None = None
    is_active: bool | None = None


class AccountCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(max_length=255)
    full_name: str = Field(max_length=255)
    password: str = Field(repr=False)
    role: Literal["staff", "admin"] = "staff"


@router.post("/accounts", status_code=201)
def create_account(body: AccountCreate, current: Annotated[UserRow, Depends(require_admin)], db: Annotated[Session, Depends(get_db)]):
    email = body.email.strip().lower()
    name = body.full_name.strip()
    if not re.fullmatch(r"[a-z0-9.!#$%&'*+/=?^_`{|}~-]+@(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,63}", email):
        raise HTTPException(422, "Định dạng email không hợp lệ.")
    local, domain = email.split("@", 1)
    if len(local) > 64 or any(len(label) > 63 for label in domain.split(".")) or local.startswith(".") or ".." in local or local.endswith("."):
        raise HTTPException(422, "Định dạng email không hợp lệ.")
    if not name:
        raise HTTPException(422, "Vui lòng nhập họ và tên.")
    if not STRONG_PASSWORD_REGEX.fullmatch(body.password):
        raise HTTPException(422, "Mật khẩu cần dài 8–128 ký tự, có chữ hoa, chữ thường, số và ký tự đặc biệt.")
    if db.query(UserRow).filter(func.lower(UserRow.email) == email).first():
        raise HTTPException(409, "Email đã được sử dụng. Hãy quản lý tài khoản hiện có trong danh sách.")
    user = UserRow(id=str(uuid4()), email=email, full_name=name, role=body.role,
                   hashed_password=hash_password(body.password), is_active=True, must_change_password=True)
    db.add(user)
    _log(db, current, "account_created", "user", user.id, json.dumps({"role": user.role}, ensure_ascii=False))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        if db.query(UserRow).filter(func.lower(UserRow.email) == email).first():
            raise HTTPException(409, "Email đã được sử dụng. Hãy quản lý tài khoản hiện có trong danh sách.") from None
        raise
    return {"id": user.id, "email": user.email, "full_name": user.full_name, "role": user.role,
            "is_active": user.is_active, "created_at": user.created_at.isoformat()}


@router.patch("/accounts/{user_id}")
def update_account(user_id: str, body: AccountUpdate, current: Annotated[UserRow, Depends(require_admin)], db: Annotated[Session, Depends(get_db)]):
    target = db.get(UserRow, user_id)
    if target is None:
        raise HTTPException(404, "Không tìm thấy tài khoản.")
    if target.id == current.id and (body.role not in (None, "admin") or body.is_active is False):
        raise HTTPException(409, "Không thể tự hạ quyền hoặc vô hiệu hóa tài khoản admin đang đăng nhập.")
    if body.role is not None:
        if body.role not in {"customer", "staff", "admin"}:
            raise HTTPException(422, "Vai trò không hợp lệ.")
        if target.role == "admin" and (body.role != "admin" or body.is_active is False):
            remaining = db.query(UserRow).filter(UserRow.role == "admin", UserRow.is_active.is_(True), UserRow.id != target.id).count()
            if remaining == 0:
                raise HTTPException(409, "Hệ thống cần duy trì ít nhất một admin đang hoạt động.")
        target.role = body.role
    if body.is_active is not None:
        if not body.is_active and target.role == "admin":
            remaining = db.query(UserRow).filter(UserRow.role == "admin", UserRow.is_active.is_(True), UserRow.id != target.id).count()
            if remaining == 0:
                raise HTTPException(409, "Hệ thống cần duy trì ít nhất một admin đang hoạt động.")
        target.is_active = body.is_active
    target.updated_at = datetime.now(UTC)
    details = json.dumps({"role": target.role, "is_active": target.is_active}, ensure_ascii=False)
    _log(db, current, "account_permissions_changed", "user", target.id, details)
    db.commit()
    return {"id": target.id, "email": target.email, "role": target.role, "is_active": target.is_active}
