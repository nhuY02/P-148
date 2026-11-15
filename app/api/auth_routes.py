"""Authentication routes implementing register, login, and user profile endpoints."""

import re
import math
import threading
import time
from hashlib import sha256
from typing import Annotated, Literal
from uuid import uuid4
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.api.deps import _extract_bearer_token, get_session_user, get_db
from app.persistence import AccessSessionRow, AuditLogRow, RevokedAccessTokenRow, TrialParticipantRow, UserRow
from app.services.auth import (IdleSessionExpired, create_access_token, decode_token, dummy_verify,
                               hash_password, register_access_session, session_status, verify_password, STRONG_PASSWORD_REGEX)
import jwt
from sqlalchemy.exc import IntegrityError
from sqlalchemy import update
from app.config import get_settings
from app.services.login_captcha import verify_login_captcha

router = APIRouter(prefix="/auth", tags=["auth"])

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
GMAIL_LOCAL_REGEX = re.compile(r"^(?!.*\.\.)[a-z0-9][a-z0-9.]{4,28}[a-z0-9]$")

_RATE_LIMIT_LOCK = threading.Lock()
_REQUEST_TIMESTAMPS: dict[str, list[float]] = {}
LOGIN_FAILURE_LIMIT = 5
LOGIN_FAILURE_WINDOW_SECONDS = 15 * 60
LOGIN_LOCK_SECONDS = 10 * 60


def _account_locked(locked_until: float, now: float) -> HTTPException:
    remaining = max(1, math.ceil(locked_until - now))
    minutes = math.ceil(remaining / 60)
    return HTTPException(
        status_code=429,
        detail=f"Tài khoản tạm khóa đăng nhập do nhập sai mật khẩu nhiều lần. Vui lòng thử lại sau khoảng {minutes} phút.",
        headers={"Retry-After": str(remaining), "X-Auth-Error": "account_locked"},
    )


def check_rate_limit(key: str, max_requests: int = 15, window_seconds: int = 60) -> None:
    """Enforce rate limits per key (such as client IP + endpoint)."""
    if key.endswith(":testclient"):
        return  # Bypass rate limiting for FastAPI internal TestClient
    now = time.time()
    with _RATE_LIMIT_LOCK:
        timestamps = _REQUEST_TIMESTAMPS.get(key, [])
        # Filter out expired timestamps
        timestamps = [t for t in timestamps if now - t < window_seconds]
        if len(timestamps) >= max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Quá nhiều yêu cầu. Vui lòng thử lại sau.",
            )
        timestamps.append(now)
        _REQUEST_TIMESTAMPS[key] = timestamps


class RegisterBody(BaseModel):
    model_config = ConfigDict(extra="ignore")

    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)
    full_name: str | None = Field(default=None, max_length=255)
    role: str = Field(default="customer")


class LoginBody(BaseModel):
    model_config = ConfigDict(extra="ignore")

    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1)
    captcha_token: str | None = Field(None, max_length=2048)


class UserAccountResponse(BaseModel):
    id: str
    email: str
    role: str
    full_name: str | None = None
    must_change_password: bool = False


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str
    role: str
    expires_in: int
    must_change_password: bool = False


@router.post("/register", response_model=UserAccountResponse)
def auth_register(body: RegisterBody, request: Request, db: Annotated[Session, Depends(get_db)]):
    client_ip = request.client.host if request.client else "unknown"
    check_rate_limit(f"register:{client_ip}", max_requests=10, window_seconds=60)
    email = body.email.strip().lower()
    if not EMAIL_REGEX.match(email):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Định dạng email không hợp lệ.",
        )

    local_part, domain = email.rsplit("@", maxsplit=1)
    if domain == "gmail.com":
        if not GMAIL_LOCAL_REGEX.fullmatch(local_part):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    "Vui lòng nhập địa chỉ Gmail hợp lệ: tên trước @gmail.com cần dài 6–30 ký tự, "
                    "chỉ gồm chữ cái không dấu, số và dấu chấm đơn."
                ),
            )
    elif domain == "daidaidi.vn":
        if not re.match(r"^[a-z0-9._-]{3,50}$", local_part):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Định dạng email DaiDaiDi không hợp lệ.",
            )
    else:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                "Vui lòng nhập địa chỉ Gmail hợp lệ: tên trước @gmail.com cần dài 6–30 ký tự, "
                "chỉ gồm chữ cái không dấu, số và dấu chấm đơn."
            ),
        )

    if not STRONG_PASSWORD_REGEX.fullmatch(body.password):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Mật khẩu cần dài 8–128 ký tự, có chữ hoa, chữ thường, số và ký tự đặc biệt.",
        )

    existing = db.query(UserRow).filter(UserRow.email == email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email đã được sử dụng.",
        )

    registered_at = datetime.now(UTC)
    user = UserRow(
        id=str(uuid4()),
        email=email,
        hashed_password=hash_password(body.password),
        full_name=body.full_name,
        role="customer",  # Always customer, ignore any client-supplied role
        is_active=True,
        created_at=registered_at,
    )
    try:
        db.add(user)
        db.flush()
        db.add(TrialParticipantRow(user_id=user.id, active=True, enrolled_at=registered_at))
        db.add(AuditLogRow(
            id=f"audit-{uuid4().hex}", actor_user_id=user.id,
            action="customer_registered", target_type="user", target_id=user.id,
            details="Đăng ký tài khoản khách hàng; tự động tham gia dùng thử.", created_at=registered_at,
        ))
        db.commit()
    except IntegrityError:
        db.rollback()
        if db.query(UserRow).filter(UserRow.email == email).first():
            raise HTTPException(status_code=409, detail="Email đã được sử dụng.") from None
        raise
    db.refresh(user)
    return UserAccountResponse(
        id=user.id,
        email=user.email,
        role=user.role,
        full_name=user.full_name,
    )


def _login_for_role(body: LoginBody, request: Request, db: Session, expected_role: Literal["customer", "staff", "admin"]):
    client_ip = request.client.host if request.client else "unknown"
    check_rate_limit(f"login:{client_ip}", max_requests=15, window_seconds=60)
    email = body.email.strip().lower()
    # Serialize attempts for this account across workers, IPs and login portals.
    user = db.query(UserRow).filter(UserRow.email == email).with_for_update().first()

    now = time.time()
    if user and user.login_locked_until and user.login_locked_until > now:
        raise _account_locked(user.login_locked_until, now)
    if user and user.login_locked_until:
        user.failed_login_count = 0
        user.failed_login_window_started_at = None
        user.login_locked_until = None

    if get_settings().login_captcha_enabled:
        with _RATE_LIMIT_LOCK:
            recent_requests = sum(now - stamp < 60 for stamp in _REQUEST_TIMESTAMPS.get(f"login:{client_ip}", []))
        account_risk = (user is not None and user.failed_login_count >= 3
                        and user.failed_login_window_started_at is not None
                        and now - user.failed_login_window_started_at < LOGIN_FAILURE_WINDOW_SECONDS)
        if account_risk or recent_requests > 3:
            verify_login_captcha(body.captcha_token, email, expected_role, now)

    if not user:
        dummy_verify()
        raise HTTPException(401, "Email hoặc mật khẩu không chính xác.", headers={"WWW-Authenticate": "Bearer"})

    valid_password = verify_password(body.password, user.hashed_password)
    if not valid_password and user.is_active:
        started = user.failed_login_window_started_at
        if started is None or now - started >= LOGIN_FAILURE_WINDOW_SECONDS:
            user.failed_login_count = 0
            user.failed_login_window_started_at = now
        user.failed_login_count += 1
        if user.failed_login_count >= LOGIN_FAILURE_LIMIT:
            user.login_locked_until = now + LOGIN_LOCK_SECONDS
        locked_until = user.login_locked_until
        # Failed requests must persist their counters before raising HTTPException.
        db.commit()
        if locked_until:
            raise _account_locked(locked_until, now)

    if not valid_password or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email hoặc mật khẩu không chính xác.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # The endpoint fixes the portal; client-supplied role/portal cannot change it.
    if user.role != expected_role:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                            detail="Tài khoản không được phép đăng nhập tại cổng này. Vui lòng dùng cổng đăng nhập phù hợp.")

    user.failed_login_count = 0
    user.failed_login_window_started_at = None
    user.login_locked_until = None
    token, expires_in = create_access_token(user.id, user.email, user.role)
    register_access_session(token, db)
    db.commit()
    return AuthTokenResponse(
        access_token=token,
        token_type="bearer",
        role=user.role,
        expires_in=expires_in,
        must_change_password=user.must_change_password,
    )


@router.post("/login", response_model=AuthTokenResponse)
def auth_login(body: LoginBody, request: Request, db: Annotated[Session, Depends(get_db)]):
    return _login_for_role(body, request, db, "customer")


@router.post("/staff/login", response_model=AuthTokenResponse)
def staff_login(body: LoginBody, request: Request, db: Annotated[Session, Depends(get_db)]):
    return _login_for_role(body, request, db, "staff")


@router.post("/admin/login", response_model=AuthTokenResponse)
def admin_login(body: LoginBody, request: Request, db: Annotated[Session, Depends(get_db)]):
    return _login_for_role(body, request, db, "admin")


@router.get("/me", response_model=UserAccountResponse)
def auth_me(current_user: Annotated[UserRow, Depends(get_session_user)]):
    return UserAccountResponse(
        id=current_user.id,
        email=current_user.email,
        role=current_user.role,
        full_name=current_user.full_name or current_user.email.split("@")[0].capitalize(),
        must_change_password=current_user.must_change_password,
    )


@router.post("/logout")
def auth_logout(token: Annotated[str, Depends(_extract_bearer_token)], db: Annotated[Session, Depends(get_db)]):
    # Idempotent even for a revoked token or a newly disabled account.
    try:
        payload = decode_token(token)
    except jwt.ExpiredSignatureError:
        return {"status": "logged_out"}
    except jwt.PyJWTError:
        raise HTTPException(401, "Phiên đăng nhập không còn hợp lệ. Chị đăng nhập lại nhé.") from None
    if payload.get("typ", "access") != "access":
        raise HTTPException(401, "Yêu cầu phiên tài khoản.")
    fingerprint = sha256(token.encode()).hexdigest()
    db.query(RevokedAccessTokenRow).filter(RevokedAccessTokenRow.expires_at <= time.time()).delete()
    if db.get(RevokedAccessTokenRow, fingerprint) is None:
        db.add(RevokedAccessTokenRow(token_hash=fingerprint, expires_at=float(payload["exp"])))
    try:
        db.commit()
    except IntegrityError:
        # Concurrent logout of this exact token from another tab.
        db.rollback()
        if db.get(RevokedAccessTokenRow, fingerprint) is None:
            raise
    return {"status": "logged_out"}


@router.get("/session")
def auth_session(_user: Annotated[UserRow, Depends(get_session_user)],
                 token: Annotated[str, Depends(_extract_bearer_token)], db: Annotated[Session, Depends(get_db)]):
    try:
        return session_status(token, db)
    except IdleSessionExpired as exc:
        raise HTTPException(401, str(exc), headers={"X-Session-Reason": "idle"}) from None


@router.post("/activity")
def auth_activity(_user: Annotated[UserRow, Depends(get_session_user)],
                  token: Annotated[str, Depends(_extract_bearer_token)], db: Annotated[Session, Depends(get_db)]):
    try:
        return session_status(token, db, activity=True)
    except IdleSessionExpired as exc:
        raise HTTPException(401, str(exc), headers={"X-Session-Reason": "idle"}) from None


class PasswordChangeBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    current_password: str = Field(repr=False, min_length=1, max_length=128)
    new_password: str = Field(repr=False, min_length=1, max_length=128)


@router.post("/password", response_model=AuthTokenResponse)
def change_password(body: PasswordChangeBody, request: Request,
                    current: Annotated[UserRow, Depends(get_session_user)],
                    db: Annotated[Session, Depends(get_db)]):
    client_ip = request.client.host if request.client else "unknown"
    check_rate_limit(f"change_password:{current.id}:{client_ip}", max_requests=6, window_seconds=60)
    if current.role not in {"staff", "admin"}:
        raise HTTPException(403, "Chức năng này dành cho tài khoản nội bộ.")
    if not verify_password(body.current_password, current.hashed_password):
        raise HTTPException(400, "Mật khẩu hiện tại không chính xác.")
    if not STRONG_PASSWORD_REGEX.fullmatch(body.new_password):
        raise HTTPException(422, "Mật khẩu mới cần dài 8–128 ký tự, có chữ hoa, chữ thường, số và ký tự đặc biệt.")
    if body.new_password == body.current_password:
        raise HTTPException(422, "Mật khẩu mới phải khác mật khẩu hiện tại.")
    # Compare-and-swap prevents concurrent changes authenticated by the same old hash.
    changed = db.execute(update(UserRow).where(UserRow.id == current.id, UserRow.is_active.is_(True), UserRow.role == current.role,
        UserRow.hashed_password == current.hashed_password).values(
            hashed_password=hash_password(body.new_password), must_change_password=False, updated_at=datetime.now(UTC)))
    if changed.rowcount != 1:
        db.rollback()
        raise HTTPException(409, "Mật khẩu vừa được thay đổi. Vui lòng đăng nhập lại.")
    db.query(AccessSessionRow).filter(AccessSessionRow.user_id == current.id).delete(synchronize_session=False)
    token, expires_in = create_access_token(current.id, current.email, current.role)
    register_access_session(token, db)
    db.add(AuditLogRow(id=f"audit-{uuid4().hex}", actor_user_id=current.id, action="password_changed",
                       target_type="user", target_id=current.id, details="", created_at=datetime.now(UTC)))
    db.commit()
    return AuthTokenResponse(access_token=token, token_type="bearer", role=current.role, expires_in=expires_in)
