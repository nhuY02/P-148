"""Authentication and cryptography services for app runtime.

Implements OWASP-compliant password hashing using PBKDF2-HMAC-SHA256 with 600,000 iterations,
timing-safe comparison, and secure JWT handling.
"""

import hashlib
import hmac
import os
import re
import secrets
import time
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt

from app.config import get_settings

DEFAULT_ITERATIONS = 600_000
SALT_BYTES = 16
ALGORITHM_NAME = "pbkdf2_sha256"
STRONG_PASSWORD_REGEX = re.compile(r"^(?=.*[A-Z])(?=.*[a-z])(?=.*\d)(?=.*[^A-Za-z0-9\s]).{8,128}$")


def hash_password(password: str, iterations: int = DEFAULT_ITERATIONS) -> str:
    """Hash a plaintext password with PBKDF2-HMAC-SHA256 and a cryptographically secure salt."""
    salt = secrets.token_bytes(SALT_BYTES)
    hash_bytes = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"{ALGORITHM_NAME}${iterations}${salt.hex()}${hash_bytes.hex()}"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against a stored hash string using constant-time comparison."""
    try:
        parts = hashed_password.split("$")
        if len(parts) != 4:
            return False
        algorithm, iterations_str, salt_hex, hash_hex = parts
        if algorithm != ALGORITHM_NAME:
            return False
        iterations = int(iterations_str)
        salt = bytes.fromhex(salt_hex)
        expected_hash = bytes.fromhex(hash_hex)
        actual_hash = hashlib.pbkdf2_hmac("sha256", plain_password.encode("utf-8"), salt, iterations)
        return hmac.compare_digest(actual_hash, expected_hash)
    except Exception:
        return False


def dummy_verify() -> None:
    """Perform a dummy password hash calculation to prevent timing attacks when email does not exist."""
    salt = b"\x00" * SALT_BYTES
    hashlib.pbkdf2_hmac("sha256", b"dummy_password_for_timing_mitigation", salt, DEFAULT_ITERATIONS)


def get_jwt_secret() -> str:
    """Retrieve and validate the JWT secret key from application settings."""
    settings = get_settings()
    secret = getattr(settings, "jwt_secret_key", None) or os.getenv("JWT_SECRET_KEY")
    if not secret:
        raise RuntimeError("CRITICAL: JWT_SECRET_KEY must be configured before signing or verifying access tokens.")
    if len(secret) < 32 or secret.lower() in {"changeme", "secret", "password", "generate_strong_secret_key_here"}:
        raise RuntimeError("CRITICAL: JWT_SECRET_KEY must be a unique random value of at least 32 characters.")
    return secret


def create_access_token(
    user_id: str,
    email: str,
    role: str,
    expires_delta: timedelta | None = None,
    typ: str = "access",
) -> tuple[str, int]:
    """Create a signed JWT access token."""
    secret = get_jwt_secret()
    duration = expires_delta or timedelta(days=7)
    expires_at = datetime.now(UTC) + duration
    payload = {
        "sub": user_id,
        "email": email,
        "role": role,
        "typ": typ,
        "exp": int(expires_at.timestamp()),
        "iat": int(datetime.now(UTC).timestamp()),
        "jti": uuid4().hex,
        "idle_timeout_seconds": idle_timeout_seconds(role),
    }
    token = jwt.encode(payload, secret, algorithm="HS256")
    return token, int(duration.total_seconds())


def decode_token(token: str) -> dict:
    """Decode and verify a JWT token."""
    secret = get_jwt_secret()
    return jwt.decode(token, secret, algorithms=["HS256"], options={"require": ["sub", "exp"]})


class IdleSessionExpired(ValueError):
    pass


class PasswordChangeRequired(ValueError):
    pass


def idle_timeout_seconds(role: str) -> int:
    if role not in {"customer", "staff", "admin"}:
        raise ValueError("Invalid account role")
    return getattr(get_settings(), f"{role}_idle_timeout_seconds")


def register_access_session(token: str, db):
    """Only called when issuing a freshly authenticated login, never on validation."""
    from app.persistence import AccessSessionRow

    payload = decode_token(token)
    timeout = idle_timeout_seconds(payload["role"])
    now = time.time()
    db.query(AccessSessionRow).filter(AccessSessionRow.expires_at <= now).delete()
    row = AccessSessionRow(token_hash=hashlib.sha256(token.encode()).hexdigest(), user_id=payload["sub"],
                           idle_expires_at=min(now + timeout, payload["exp"]),
                           idle_timeout_seconds=timeout, expires_at=payload["exp"])
    db.add(row)
    return row


def account_session(token: str, db):
    from app.persistence import AccessSessionRow

    row = db.get(AccessSessionRow, hashlib.sha256(token.encode()).hexdigest())
    if row is None or row.idle_expires_at <= time.time() or row.expires_at <= time.time():
        raise IdleSessionExpired("Phiên đã hết hạn do không hoạt động. Vui lòng đăng nhập lại.")
    return row


def session_status(token: str, db, *, activity: bool = False) -> dict:
    from sqlalchemy import case, update
    from app.persistence import AccessSessionRow

    row = account_session(token, db)
    now = time.time()
    if activity:
        # Guard the update as well as the read: concurrent/late requests never revive an idle session.
        updated = db.execute(update(AccessSessionRow).where(
            AccessSessionRow.token_hash == row.token_hash,
            AccessSessionRow.idle_expires_at > now, AccessSessionRow.expires_at > now,
        ).values(idle_expires_at=case(
            (AccessSessionRow.idle_expires_at > AccessSessionRow.expires_at, AccessSessionRow.expires_at),
            (AccessSessionRow.idle_expires_at > min(now + row.idle_timeout_seconds, row.expires_at), AccessSessionRow.idle_expires_at),
            else_=min(now + row.idle_timeout_seconds, row.expires_at))))
        if updated.rowcount != 1:
            raise IdleSessionExpired("Phiên đã hết hạn do không hoạt động. Vui lòng đăng nhập lại.")
        db.commit()
        db.refresh(row)
    return {"idle_expires_at": row.idle_expires_at, "idle_timeout_seconds": row.idle_timeout_seconds,
            "expires_at": row.expires_at, "server_time": now}


def validate_account_token(payload: dict, token: str, db, *, allow_password_change: bool = False):
    """Resolve current account and enforce server-side logout/role changes."""
    from app.persistence import RevokedAccessTokenRow, UserRow

    if payload.get("typ", "access") != "access":
        raise ValueError("Access token required")
    if db.get(RevokedAccessTokenRow, hashlib.sha256(token.encode()).hexdigest()):
        raise ValueError("Access token revoked")
    subject = payload.get("sub")
    if not isinstance(subject, str) or not subject.strip():
        raise ValueError("Invalid token subject")
    user = db.get(UserRow, subject)
    if user is None:
        user = db.query(UserRow).filter(UserRow.email == subject.lower()).first()
    if user is None or not user.is_active:
        raise ValueError("Account inactive or missing")
    if payload.get("role") != user.role:
        raise ValueError("Account role changed; login required")
    account_session(token, db)
    if user.must_change_password and not allow_password_change:
        raise PasswordChangeRequired("Vui lòng đổi mật khẩu được cấp trước khi sử dụng chức năng này.")
    return user
