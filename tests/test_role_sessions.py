"""Real HTTP/auth boundaries with isolated in-memory persistence; no provider calls."""
from datetime import timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.main import app
from app.persistence import SessionLocal, UserRow, init_db
from app.services.auth import create_access_token, hash_password, register_access_session


@pytest.fixture
def accounts():
    init_db()
    result = {}
    with SessionLocal.begin() as db:
        for role in ("customer", "staff", "admin"):
            user = UserRow(id=uuid4().hex, email=f"{uuid4().hex}@daidaidi.vn",
                           hashed_password=hash_password("ValidPassword123!"), role=role)
            db.add(user)
            result[role] = user
    return result


def bearer(user):
    token, _ = create_access_token(user.id, user.email, user.role)
    with SessionLocal.begin() as db:
        register_access_session(token, db)
    return token, {"Authorization": f"Bearer {token}"}


def test_login_roles_coexist_logout_revokes_only_selected_session(accounts):
    with TestClient(app) as client:
        headers = {}
        tokens = {}
        for role, user in accounts.items():
            path = "/api/v1/auth/login" if role == "customer" else f"/api/v1/auth/{role}/login"
            login = client.post(path, json={"email": user.email, "password": "ValidPassword123!"})
            assert login.status_code == 200
            tokens[role] = login.json()["access_token"]
            headers[role] = {"Authorization": f"Bearer {tokens[role]}"}
        for role in accounts:
            assert client.get("/api/v1/auth/me", headers=headers[role]).json()["role"] == role
        # A separate login of the same account is a distinct session.
        other_token, other_headers = bearer(accounts["admin"])
        assert other_token != tokens["admin"]
        for _ in range(2):
            assert client.post("/api/v1/auth/logout", headers=headers["admin"]).status_code == 200
        for path in ("/api/v1/auth/me", "/api/v1/admin/overview", "/api/v1/notifications"):
            assert client.get(path, headers=headers["admin"]).status_code == 401
        assert client.post("/api/v1/chat", headers=headers["admin"], json={"message": "hello"}).status_code == 401
        assert client.post("/api/v1/chat/stream", headers=headers["admin"], json={"message": "hello"}).status_code == 401
        assert client.get("/api/v1/auth/me", headers=other_headers).status_code == 200
        for role in ("customer", "staff"):
            assert client.get("/api/v1/auth/me", headers=headers[role]).status_code == 200


@pytest.mark.parametrize("change", ["disable", "role"])
def test_account_changes_are_enforced_in_chat_and_account_endpoints(accounts, change):
    user = accounts["customer"]
    token, headers = bearer(user)
    with SessionLocal.begin() as db:
        row = db.get(UserRow, user.id)
        if change == "disable":
            row.is_active = False
        else:
            row.role = "staff"
    with TestClient(app) as client:
        assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
        for path in ("/api/v1/chat", "/api/v1/chat/stream"):
            assert client.post(path, headers=headers, json={"message": "hello"}).status_code == 401
        # Logout still works after account disable/permission change.
        assert client.post("/api/v1/auth/logout", headers=headers).status_code == 200


def test_expiry_permissions_and_unrecognized_accounts(accounts):
    user = accounts["customer"]
    _, headers = bearer(user)
    expired, _ = create_access_token(user.id, user.email, user.role, timedelta(seconds=-1))
    unknown, _ = create_access_token("missing-account", "missing@example.test", "customer")
    with TestClient(app) as client:
        assert client.get("/api/v1/admin/overview", headers=headers).status_code == 403
        for token in (expired, unknown):
            rejected = {"Authorization": f"Bearer {token}"}
            assert client.get("/api/v1/auth/me", headers=rejected).status_code == 401
            assert client.post("/api/v1/chat", headers=rejected, json={"message": "hello"}).status_code == 401
        assert client.post("/api/v1/auth/logout", headers={"Authorization": f"Bearer {expired}"}).status_code == 200


def test_notification_socket_stops_after_logout_and_rejects_reconnect(accounts):
    token, headers = bearer(accounts["staff"])
    url = "/api/v1/notifications/ws"
    with TestClient(app) as client:
        with client.websocket_connect(url) as ws:
            ws.send_json({"type": "authenticate", "token": token})
            assert ws.receive_json()["type"] == "connected"
            assert client.post("/api/v1/auth/logout", headers=headers).status_code == 200
            ws.send_text("ping")
            with pytest.raises(WebSocketDisconnect):
                ws.receive_text()
        with pytest.raises(WebSocketDisconnect):
            with client.websocket_connect(url) as ws:
                ws.send_json({"type": "authenticate", "token": token})
                ws.receive_json()


def test_revocation_migration_upgrades_existing_database(monkeypatch, tmp_path):
    from sqlalchemy import create_engine, inspect, text
    import app.persistence as persistence

    url = f"sqlite:///{(tmp_path / 'existing.db').as_posix()}"
    engine = create_engine(url)
    persistence.Base.metadata.create_all(engine)
    with engine.begin() as connection:
        connection.execute(text("DROP TABLE revoked_access_tokens"))
        connection.execute(text("CREATE TABLE alembic_version (version_num VARCHAR(32) PRIMARY KEY)"))
        connection.execute(text("INSERT INTO alembic_version VALUES ('0006_model_quota')"))
        connection.execute(text("INSERT INTO app_users (id,email,hashed_password,role,is_active,created_at,updated_at) VALUES ('keep','keep@example.test','unused','customer',1,CURRENT_TIMESTAMP,CURRENT_TIMESTAMP)"))
    monkeypatch.setattr(persistence, "DATABASE_URL", url)
    persistence.init_db()
    assert "revoked_access_tokens" in inspect(engine).get_table_names()
    with engine.connect() as connection:
        assert connection.execute(text("SELECT id FROM app_users")).scalar_one() == "keep"
        assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == "0011_account_login_lockout"
    engine.dispose()
