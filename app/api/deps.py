"""FastAPI dependencies for authentication, role enforcement, and database sessions."""

from typing import Annotated, Generator
import jwt

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.persistence import SessionLocal, UserRow
from app.services.auth import IdleSessionExpired, decode_token, validate_account_token


def get_db() -> Generator[Session, None, None]:
    """Provide a database session from persistence SessionLocal."""
    with SessionLocal() as db:
        yield db


def _extract_bearer_token(authorization: Annotated[str | None, Header()] = None) -> str:
    """Extract Bearer token from Authorization header or raise 401."""
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Chị cần đăng nhập để sử dụng chức năng này.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Phiên đăng nhập không còn hợp lệ. Chị đăng nhập lại nhé.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return parts[1]


def get_session_user(
    token: Annotated[str, Depends(_extract_bearer_token)],
    db: Annotated[Session, Depends(get_db)],
) -> UserRow:
    """Validate token and fetch active user from database. Role is loaded strictly from DB."""
    try:
        payload = decode_token(token)
        user = validate_account_token(payload, token, db, allow_password_change=True)
    except IdleSessionExpired as exc:
        raise HTTPException(401, str(exc), headers={"WWW-Authenticate": "Bearer", "X-Session-Reason": "idle"}) from None
    except (ValueError, jwt.PyJWTError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Phiên đăng nhập đã hết hạn hoặc không còn hợp lệ. Chị đăng nhập lại nhé.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Attach token payload temporarily for typ checking
    user._token_payload = payload  # type: ignore[attr-defined]
    return user


def get_current_user(current_user: Annotated[UserRow, Depends(get_session_user)]) -> UserRow:
    if current_user.must_change_password:
        raise HTTPException(403, "Vui lòng đổi mật khẩu được cấp trước khi sử dụng chức năng này.",
                            headers={"X-Session-Reason": "password_change_required"})
    return current_user


def require_user(
    current_user: Annotated[UserRow, Depends(get_current_user)],
) -> UserRow:
    """Require an authenticated user with an access token (rejects guest tokens)."""
    payload = getattr(current_user, "_token_payload", {})
    if payload.get("typ") == "guest":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Chị cần đăng nhập tài khoản để sử dụng chức năng này.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return current_user


def require_staff(
    current_user: Annotated[UserRow, Depends(require_user)],
) -> UserRow:
    """Require authenticated user to have staff role."""
    if current_user.role != "staff":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Quyền truy cập bị từ chối. Chức năng chỉ dành cho nhân viên.",
        )
    return current_user


def require_admin(
    current_user: Annotated[UserRow, Depends(require_user)],
) -> UserRow:
    """Require an authenticated system administrator."""
    if current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Chức năng chỉ dành cho quản trị viên.")
    return current_user
