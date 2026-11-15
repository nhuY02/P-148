"""Admin onboarding uses real API, password hashing, RBAC and audit transactions."""
import json
import time
from hashlib import sha256
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError

from app.main import app
from app.persistence import AccessSessionRow, AuditLogRow, SessionLocal, UserRow, init_db
from app.services.auth import create_access_token, register_access_session, verify_password

PASSWORD = "StaffOnboard123!"


def actor(role):
    user_id = uuid4().hex
    email = f"{user_id}@example.test"
    token, _ = create_access_token(user_id, email, role)
    with SessionLocal.begin() as db:
        db.add(UserRow(id=user_id, email=email, hashed_password="unused", role=role))
        register_access_session(token, db)
    return user_id, token, {"Authorization": f"Bearer {token}"}


@pytest.fixture
def setup():
    init_db()
    user_id, token, headers = actor("admin")
    with TestClient(app) as client:
        yield client, user_id, token, headers


def body(**overrides):
    return {"email": f"staff.{uuid4().hex}@company.example", "full_name": "Nhân viên kiểm thử",
            "password": PASSWORD, "role": "staff", **overrides}


def test_admin_creates_staff_who_can_login_without_customer_registration(setup):
    client, admin_id, _, headers = setup
    request = body(full_name="  Nhân viên mới  ")
    request["email"] = f"  {request['email'].upper()}  "
    response = client.post("/api/v1/admin/accounts", headers=headers, json=request)
    assert response.status_code == 201
    created = response.json()
    assert created["role"] == "staff" and created["is_active"] is True
    assert created["full_name"] == "Nhân viên mới"
    assert created["email"] == request["email"].strip().lower()
    assert "password" not in response.text and "access_token" not in response.text
    with SessionLocal() as db:
        row = db.get(UserRow, created["id"])
        assert verify_password(PASSWORD, row.hashed_password)
        audit = db.query(AuditLogRow).filter_by(target_id=row.id, action="account_created").one()
        assert audit.actor_user_id == admin_id
        assert json.loads(audit.details) == {"role": "staff"}
        assert PASSWORD not in audit.details and row.hashed_password not in audit.details
    login = client.post("/api/v1/auth/staff/login", json={"email": created["email"], "password": PASSWORD})
    assert login.status_code == 200 and login.json()["role"] == "staff"
    staff = {"Authorization": f"Bearer {login.json()['access_token']}"}
    assert login.json()["must_change_password"] is True
    assert client.get("/api/v1/leads", headers=staff).status_code == 403
    changed = client.post("/api/v1/auth/password", headers=staff,
                          json={"current_password": PASSWORD, "new_password": "PersonalStaff456!"})
    assert changed.status_code == 200
    staff = {"Authorization": f"Bearer {changed.json()['access_token']}"}
    assert client.get("/api/v1/leads", headers=staff).status_code == 200
    assert client.get("/api/v1/admin/accounts", headers=staff).status_code == 403
    assert client.get("/api/v1/auth/me", headers=headers).json()["id"] == admin_id
    listing = client.get("/api/v1/admin/accounts", headers=headers)
    assert any(row["id"] == created["id"] for row in listing.json()["items"])
    assert PASSWORD not in listing.text and "hashed_password" not in listing.text


def test_admin_can_choose_admin_or_default_staff(setup):
    client, _, _, headers = setup
    for role in ("admin", None):
        request = body(role=role) if role else body()
        if role is None:
            del request["role"]
        response = client.post("/api/v1/admin/accounts", headers=headers, json=request)
        assert response.status_code == 201
        assert response.json()["role"] == (role or "staff")


def test_other_roles_missing_auth_and_idle_admin_cannot_create(setup):
    client, _, admin_token, admin = setup
    assert client.post("/api/v1/admin/accounts", json=body()).status_code == 401
    for role in ("customer", "staff"):
        _, _, headers = actor(role)
        assert client.post("/api/v1/admin/accounts", headers=headers, json=body()).status_code == 403
    guest, _ = create_access_token("guest-test", "guest@example.test", "customer", typ="guest")
    assert client.post("/api/v1/admin/accounts", headers={"Authorization": f"Bearer {guest}"}, json=body()).status_code == 401
    with SessionLocal.begin() as db:
        db.get(AccessSessionRow, sha256(admin_token.encode()).hexdigest()).idle_expires_at = time.time()-1
    assert client.post("/api/v1/admin/accounts", headers=admin, json=body()).status_code == 401


@pytest.mark.parametrize("overrides", [
    {"email": "not-an-email"}, {"email": "a..b@company.example"}, {"email": "name@-bad.example"},
    {"email": "x"*65 + "@company.example"}, {"email": "staff@" + "x"*64 + ".example"},
    {"full_name": "   "}, {"password": "short"}, {"password": "lowercaseonly123!"},
    {"password": "NOLOWER123!"}, {"password": "NoNumber!"}, {"password": "NoSymbol123"},
    {"password": "A1!" + "x"*126}, {"role": "owner"}, {"role": "customer"}, {"is_active": False},
])
def test_invalid_create_never_persists_user_or_audit(setup, overrides):
    client, _, _, headers = setup
    with SessionLocal() as db:
        users = db.query(UserRow).count()
        audits = db.query(AuditLogRow).count()
    response = client.post("/api/v1/admin/accounts", headers=headers, json=body(**overrides))
    assert response.status_code == 422
    if "password" in overrides:
        assert overrides["password"] not in response.text
    with SessionLocal() as db:
        assert db.query(UserRow).count() == users
        assert db.query(AuditLogRow).count() == audits


def test_duplicate_inactive_email_does_not_overwrite_or_promote(setup):
    client, _, _, headers = setup
    request = body()
    created = client.post("/api/v1/admin/accounts", headers=headers, json=request).json()
    with SessionLocal.begin() as db:
        row = db.get(UserRow, created["id"])
        row.is_active = False
        old_hash = row.hashed_password
    duplicate = client.post("/api/v1/admin/accounts", headers=headers,
                            json={**request, "email": f" {request['email'].upper()} ", "role": "admin"})
    assert duplicate.status_code == 409
    with SessionLocal() as db:
        row = db.get(UserRow, created["id"])
        assert row.role == "staff" and row.is_active is False and row.hashed_password == old_hash
        assert db.query(AuditLogRow).filter_by(target_id=row.id, action="account_created").count() == 1


def test_unique_race_returns_conflict_and_rolls_back_audit(setup, monkeypatch):
    client, _, _, headers = setup
    request = body()
    original_commit = SessionLocal.class_.commit
    triggered = []
    def conflicting_commit(db):
        if not triggered and any(isinstance(row, UserRow) and row.email == request["email"] for row in db.new):
            triggered.append(True)
            with SessionLocal.begin() as other:
                other.add(UserRow(id=uuid4().hex, email=request["email"], hashed_password="winner", role="staff"))
            raise IntegrityError("unique race", {}, Exception("duplicate"))
        return original_commit(db)
    monkeypatch.setattr(SessionLocal.class_, "commit", conflicting_commit)
    response = client.post("/api/v1/admin/accounts", headers=headers, json=request)
    assert response.status_code == 409
    with SessionLocal() as db:
        row = db.query(UserRow).filter_by(email=request["email"]).one()
        assert row.hashed_password == "winner"
        assert db.query(AuditLogRow).filter_by(target_id=row.id, action="account_created").count() == 0
