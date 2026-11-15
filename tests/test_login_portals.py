"""Role-fixed login endpoints: public UI cannot issue internal account sessions."""
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api import auth_routes
from app.main import app
from app.persistence import AccessSessionRow, SessionLocal, UserRow, init_db
from app.services.auth import decode_token, hash_password

PASSWORD = "PortalPassword123!"
PATHS = {"customer": "/api/v1/auth/login", "staff": "/api/v1/auth/staff/login", "admin": "/api/v1/auth/admin/login"}


@pytest.fixture
def accounts():
    init_db()
    hashed = hash_password(PASSWORD)
    users = {role: (uuid4().hex, f"qa-{uuid4().hex}@example.test") for role in PATHS}
    with SessionLocal.begin() as db:
        for role, (uid, email) in users.items():
            db.add(UserRow(id=uid, email=email, role=role, hashed_password=hashed))
    return users


@pytest.fixture
def client():
    with TestClient(app) as client:
        yield client


def count_sessions(uid):
    with SessionLocal() as db:
        return db.query(AccessSessionRow).filter_by(user_id=uid).count()


@pytest.mark.parametrize("portal", PATHS)
@pytest.mark.parametrize("role", PATHS)
def test_login_role_matrix_and_client_role_cannot_override_portal(client, accounts, role, portal):
    uid, email = accounts[role]
    before = count_sessions(uid)
    response = client.post(PATHS[portal], json={"email": email, "password": PASSWORD,
                                              "role": portal, "portal": role, "expected_role": role})
    if role == portal:
        assert response.status_code == 200
        token = response.json()["access_token"]
        assert decode_token(token)["role"] == role
        assert decode_token(token)["sub"] == uid
        assert count_sessions(uid) == before + 1
    else:
        assert response.status_code == 403
        assert "access_token" not in response.json()
        assert count_sessions(uid) == before


@pytest.mark.parametrize("portal", PATHS)
def test_invalid_credentials_do_not_disclose_role_or_create_session(client, accounts, portal):
    uid, email = accounts["staff"]
    wrong = client.post(PATHS[portal], json={"email": email, "password": "WrongPassword123!"})
    missing = client.post(PATHS[portal], json={"email": "missing@example.test", "password": PASSWORD})
    assert wrong.status_code == missing.status_code == 401
    assert wrong.json() == missing.json()
    assert count_sessions(uid) == 0


@pytest.mark.parametrize("portal", PATHS)
def test_inactive_accounts_cannot_login_at_any_portal(client, accounts, portal):
    uid, email = accounts[portal]
    with SessionLocal.begin() as db:
        db.get(UserRow, uid).is_active = False
    assert client.post(PATHS[portal], json={"email": email, "password": PASSWORD}).status_code == 401
    assert count_sessions(uid) == 0


def test_current_database_role_controls_portal_and_password_gate_is_preserved(client, accounts):
    uid, email = accounts["staff"]
    with SessionLocal.begin() as db:
        db.get(UserRow, uid).must_change_password = True
    response = client.post(PATHS["staff"], json={"email": email, "password": PASSWORD})
    assert response.json()["must_change_password"] is True
    old = response.json()["access_token"]
    with SessionLocal.begin() as db:
        db.get(UserRow, uid).role = "customer"
    assert client.post(PATHS["staff"], json={"email": email, "password": PASSWORD, "role": "staff"}).status_code == 403
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {old}"}).status_code == 401
    assert client.post(PATHS["customer"], json={"email": email, "password": PASSWORD}).status_code == 200


def test_all_portals_share_the_same_login_rate_limit_key(client, accounts, monkeypatch):
    calls = []
    monkeypatch.setattr(auth_routes, "check_rate_limit", lambda key, **kwargs: calls.append((key, kwargs)))
    for role, (_, email) in accounts.items():
        assert client.post(PATHS[role], json={"email": email, "password": PASSWORD}).status_code == 200
    assert len(calls) == 3
    assert all(call == calls[0] for call in calls)
    assert calls[0] == ("login:testclient", {"max_requests": 15, "window_seconds": 60})
