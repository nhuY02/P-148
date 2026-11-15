"""TDD Red-Green test suite for auth security hardening.

Demonstrates current vulnerabilities and ensures new implementation fixes them:
1. Registration ignores client-provided role and always creates customer (prevents privilege escalation).
2. Login with unknown email returns 401 (prevents pseudo-staff creation).
3. Login with wrong password returns 401 (prevents unauthenticated login).
4. Duplicate email registration returns 409.
5. Password too short (< 8 chars) is rejected.
6. Passwords stored in DB are properly hashed with PBKDF2/argon2 format.
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.persistence import init_db


@pytest.fixture(autouse=True)
def ensure_db():
    init_db()


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_red_register_role_escalation_blocked(client):
    """Client sending role='staff' must be ignored and assigned role='customer'."""
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": "attacker_staff_attempt@daidaidi.vn",
            "password": "Password123!",
            "full_name": "Attacker Staff",
            "role": "staff",
        },
    )
    assert res.status_code == 200, res.text
    data = res.json()
    # Must NOT be staff!
    assert data["role"] == "customer", f"Expected role customer, got {data['role']}"


def test_red_login_nonexistent_staff_email_rejected(client):
    """Login with unseeded staff email must NOT succeed or issue token."""
    res = client.post(
        "/api/v1/auth/login",
        json={"email": "nonexistent_staff_user@daidaidi.vn", "password": "AnyPassword"},
    )
    # Must be 401 Unauthorized, not 200!
    assert res.status_code == 401, f"Expected 401, got {res.status_code}: {res.text}"


def test_red_login_wrong_password_rejected(client):
    """Login with wrong password must return 401."""
    # First register a user
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "correct_user@daidaidi.vn",
            "password": "CorrectPassword123!",
            "full_name": "Correct User",
        },
    )
    res = client.post(
        "/api/v1/auth/login",
        json={"email": "correct_user@daidaidi.vn", "password": "WrongPassword123!"},
    )
    assert res.status_code == 401, f"Expected 401, got {res.status_code}: {res.text}"


def test_red_duplicate_registration_returns_409(client):
    """Registering an already existing email must return 409 Conflict."""
    email = "duplicate_test@daidaidi.vn"
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "full_name": "User 1"},
    )
    res2 = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "full_name": "User 2"},
    )
    assert res2.status_code == 409, f"Expected 409, got {res2.status_code}: {res2.text}"


def test_red_short_password_rejected(client):
    """Passwords shorter than 8 characters must be rejected."""
    res = client.post(
        "/api/v1/auth/register",
        json={"email": "short_pw@daidaidi.vn", "password": "123", "full_name": "Short PW"},
    )
    assert res.status_code in (400, 422), f"Expected 400 or 422, got {res.status_code}: {res.text}"


def test_password_stored_as_secure_hash(client):
    """Password in DB must be hashed with PBKDF2-HMAC-SHA256 and salt, never plaintext."""
    from app.persistence import SessionLocal, UserRow

    email = "hashed_check@daidaidi.vn"
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "SecretPassword123!", "full_name": "Hash Check"},
    )
    with SessionLocal() as db:
        user = db.query(UserRow).filter(UserRow.email == email).first()
        assert user is not None
        assert user.hashed_password != "SecretPassword123!"
        assert user.hashed_password.startswith("pbkdf2_sha256$600000$")
        parts = user.hashed_password.split("$")
        assert len(parts) == 4
        # check salt length (16 bytes = 32 hex chars)
        assert len(parts[2]) == 32
        # check hash length (32 bytes = 64 hex chars)
        assert len(parts[3]) == 64


def test_tampered_or_invalid_jwt_token_rejected(client):
    """Altered signature or invalid token must return 401."""
    # Register & login
    client.post(
        "/api/v1/auth/register",
        json={"email": "jwt_test@daidaidi.vn", "password": "ValidPassword123!"},
    )
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "jwt_test@daidaidi.vn", "password": "ValidPassword123!"},
    )
    token = login_res.json()["access_token"]

    # Valid call
    me_valid = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_valid.status_code == 200

    # Tampered signature (change last 3 chars)
    tampered = token[:-3] + ("abc" if not token.endswith("abc") else "xyz")
    me_tampered = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tampered}"})
    assert me_tampered.status_code == 401


def test_seed_does_not_create_default_accounts(monkeypatch):
    """Without explicit bootstrap credentials startup must not create a known account."""
    for key in ("STAFF_EMAIL", "STAFF_PASSWORD", "ADMIN_EMAIL", "ADMIN_PASSWORD", "CUSTOMER_EMAIL", "CUSTOMER_PASSWORD"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("DEMO_SEED", "false")
    from app.persistence import SessionLocal, UserRow
    from app.services.seed import seed_configured_accounts

    with SessionLocal() as db:
        initial_count = db.query(UserRow).count()
    seed_configured_accounts()
    seed_configured_accounts()

    with SessionLocal() as db:
        assert db.query(UserRow).count() == initial_count


def test_production_jwt_secret_validation(monkeypatch):
    """When APP_ENV=production, missing or default JWT secret must raise RuntimeError."""
    from app.config import get_settings
    from app.services.auth import get_jwt_secret

    settings = get_settings()
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(settings, "jwt_secret_key", "")
    monkeypatch.delenv("JWT_SECRET_KEY", raising=False)

    with pytest.raises(RuntimeError) as exc_info:
        get_jwt_secret()
    assert "CRITICAL" in str(exc_info.value)
