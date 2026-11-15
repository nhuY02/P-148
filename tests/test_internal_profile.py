"""Personal internal accounts, first-login gate and password/session rotation."""
from hashlib import sha256
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.main import app
from app.persistence import AccessSessionRow, AuditLogRow, SessionLocal, UserRow, init_db
from app.services.auth import create_access_token, register_access_session, verify_password, hash_password

OLD = "InitialStaff123!"
NEW = "PersonalStaff456!"


def account(role="staff", required=False):
    uid = uuid4().hex
    email = f"{uid}@example.test"
    with SessionLocal.begin() as db:
        db.add(UserRow(id=uid, email=email, full_name="Nguyễn Nhân Viên", role=role,
                       hashed_password=hash_password(OLD), must_change_password=required))
    return uid, email, session(uid, email, role)


def session(uid, email, role):
    token, _ = create_access_token(uid, email, role)
    with SessionLocal.begin() as db:
        register_access_session(token, db)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def client():
    init_db()
    with TestClient(app) as client:
        yield client


@pytest.mark.parametrize("role", ["staff", "admin"])
def test_first_login_can_read_identity_and_change_password_but_cannot_work(client, role):
    uid, email, headers = account(role, required=True)
    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json() == {"id": uid, "email": email, "role": role, "full_name": "Nguyễn Nhân Viên", "must_change_password": True}
    login = client.post(f"/api/v1/auth/{role}/login", json={"email": email, "password": OLD})
    assert login.json()["must_change_password"] is True
    assert client.get("/api/v1/auth/session", headers=headers).status_code == 200
    assert client.post("/api/v1/auth/activity", headers=headers).status_code == 200
    route = "/api/v1/leads" if role == "staff" else "/api/v1/admin/accounts"
    blocked = client.get(route, headers=headers)
    assert blocked.status_code == 403 and blocked.headers["X-Session-Reason"] == "password_change_required"
    assert client.post("/api/v1/chat", headers=headers, json={"message": "xin chào"}).status_code == 403
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/api/v1/notifications/ws") as ws:
            ws.send_json({"type": "authenticate", "token": headers['Authorization'].split()[1]})
            ws.receive_json()
    changed = client.post("/api/v1/auth/password", headers=headers, json={"current_password": OLD, "new_password": NEW})
    assert changed.status_code == 200 and changed.json()["must_change_password"] is False
    fresh = {"Authorization": f"Bearer {changed.json()['access_token']}"}
    assert client.get(route, headers=fresh).status_code == 200
    assert client.get("/api/v1/auth/me", headers=fresh).json()["must_change_password"] is False


def test_rotates_only_own_sessions_and_hash_and_writes_safe_audit(client):
    uid, email, current = account()
    another = session(uid, email, "staff")
    _, _, other_user = account()
    response = client.post("/api/v1/auth/password", headers=current, json={"current_password": OLD, "new_password": NEW})
    assert response.status_code == 200
    for previous in (current, another):
        assert client.get("/api/v1/auth/me", headers=previous).status_code == 401
    assert client.get("/api/v1/auth/me", headers=other_user).status_code == 200
    assert client.post("/api/v1/auth/staff/login", json={"email": email, "password": OLD}).status_code == 401
    assert client.post("/api/v1/auth/staff/login", json={"email": email, "password": NEW}).status_code == 200
    with SessionLocal() as db:
        user = db.get(UserRow, uid)
        assert verify_password(NEW, user.hashed_password) and not verify_password(OLD, user.hashed_password)
        log = db.query(AuditLogRow).filter_by(target_id=uid, action="password_changed").one()
        assert log.actor_user_id == uid and log.details == ""
    assert OLD not in response.text and NEW not in response.text and "hashed_password" not in response.text


@pytest.mark.parametrize("body,code", [
    ({"current_password": "Wrong123!", "new_password": NEW}, 400),
    ({"current_password": OLD, "new_password": "weak"}, 422),
    ({"current_password": OLD, "new_password": OLD}, 422),
    ({"current_password": OLD, "new_password": "A1!" + "x" * 126}, 422),
    ({"current_password": OLD, "new_password": [NEW]}, 422),
    ({"current_password": OLD, "new_password": NEW, "role": "admin"}, 422),
    ({"current_password": OLD, "new_password": NEW, "user_id": "another"}, 422),
    ({"new_password": NEW}, 422),
])
def test_invalid_request_keeps_hash_flag_and_session_and_never_echoes_secrets(client, body, code):
    uid, _, headers = account(required=True)
    response = client.post("/api/v1/auth/password", headers=headers, json=body)
    assert response.status_code == code
    assert OLD not in response.text and NEW not in response.text
    assert str(body.get("new_password")) not in response.text
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 200
    with SessionLocal() as db:
        row = db.get(UserRow, uid)
        assert row.must_change_password and verify_password(OLD, row.hashed_password)
        assert db.query(AuditLogRow).filter_by(target_id=uid, action="password_changed").count() == 0


def test_guest_customer_expired_inactive_and_logged_out_cannot_change(client):
    body = {"current_password": OLD, "new_password": NEW}
    assert client.post("/api/v1/auth/password", json=body).status_code == 401
    _, _, customer = account("customer")
    assert client.post("/api/v1/auth/password", headers=customer, json=body).status_code == 403
    uid, _, expired = account()
    with SessionLocal.begin() as db:
        token = expired["Authorization"].split()[1]
        db.get(AccessSessionRow, sha256(token.encode()).hexdigest()).idle_expires_at = 0
    assert client.post("/api/v1/auth/password", headers=expired, json=body).status_code == 401
    uid, _, inactive = account()
    with SessionLocal.begin() as db:
        db.get(UserRow, uid).is_active = False
    assert client.post("/api/v1/auth/password", headers=inactive, json=body).status_code == 401
    _, _, logged_out = account()
    assert client.post("/api/v1/auth/logout", headers=logged_out).status_code == 200
    assert client.post("/api/v1/auth/password", headers=logged_out, json=body).status_code == 401


def test_admin_provisioning_sets_gate_without_affecting_existing_users(client):
    _, _, admin = account("admin")
    response = client.post("/api/v1/admin/accounts", headers=admin, json={"email": f"{uuid4().hex}@company.test",
        "full_name": "Nhân viên được cấp", "password": OLD})
    assert response.status_code == 201
    login = client.post("/api/v1/auth/staff/login", json={"email": response.json()["email"], "password": OLD})
    assert login.json()["must_change_password"] is True
    assert client.get("/api/v1/auth/me", headers=admin).json()["must_change_password"] is False


def test_migration_preserves_existing_accounts_and_sessions(tmp_path, monkeypatch):
    from sqlalchemy import create_engine, inspect, text
    import app.persistence as persistence
    url = f"sqlite:///{(tmp_path / 'existing-profile.db').as_posix()}"
    engine = create_engine(url)
    persistence.Base.metadata.create_all(engine)
    with engine.begin() as db:
        db.execute(text("ALTER TABLE app_users DROP COLUMN must_change_password"))
        db.execute(text("CREATE TABLE alembic_version (version_num VARCHAR(32) PRIMARY KEY)"))
        db.execute(text("INSERT INTO alembic_version VALUES ('0008_access_session_idle')"))
        db.execute(text("INSERT INTO app_users (id,email,hashed_password,role,is_active,created_at,updated_at) VALUES ('old','old@example.test','keep-hash','staff',1,CURRENT_TIMESTAMP,CURRENT_TIMESTAMP)"))
        db.execute(text("INSERT INTO access_sessions VALUES ('keep-token','old',9999999999,900,9999999999)"))
    monkeypatch.setattr(persistence, "DATABASE_URL", url)
    persistence.init_db()
    assert "must_change_password" in {c["name"] for c in inspect(engine).get_columns("app_users")}
    with engine.connect() as db:
        assert db.execute(text("SELECT hashed_password,must_change_password FROM app_users WHERE id='old'")).one() == ("keep-hash", 0)
        assert db.execute(text("SELECT token_hash FROM access_sessions")).scalar_one() == "keep-token"
