"""Idle deadlines enforced server-side without waiting or contacting providers."""
import time
from hashlib import sha256
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.main import app
from app.persistence import AccessSessionRow, SessionLocal, UserRow, init_db
from app.services import auth


@pytest.fixture
def clock(monkeypatch):
    now = [time.time()]
    monkeypatch.setattr(auth, "time", SimpleNamespace(time=lambda: now[0]))
    init_db()
    return now


def login_session(role):
    user_id = uuid4().hex
    email = f"{user_id}@daidaidi.vn"
    token, _ = auth.create_access_token(user_id, email, role)
    with SessionLocal.begin() as db:
        db.add(UserRow(id=user_id, email=email, hashed_password="unused", role=role))
        auth.register_access_session(token, db)
    return token, {"Authorization": f"Bearer {token}"}


@pytest.mark.parametrize("role,timeout", [("customer", 1800), ("staff", 900), ("admin", 900)])
def test_poll_status_and_socket_pings_do_not_renew_idle_session(clock, role, timeout):
    token, headers = login_session(role)
    assert auth.decode_token(token)["idle_timeout_seconds"] == timeout
    with TestClient(app) as client:
        initial = client.get("/api/v1/auth/session", headers=headers).json()
        assert initial["idle_expires_at"] == clock[0] + timeout
        with client.websocket_connect("/api/v1/notifications/ws") as ws:
            ws.send_json({"type": "authenticate", "token": token})
            assert ws.receive_json()["type"] == "connected"
            clock[0] += timeout - 1
            assert client.get("/api/v1/auth/me", headers=headers).status_code == 200
            assert client.get("/api/v1/notifications", headers=headers).status_code == 200
            ws.send_text("ping")
            assert ws.receive_text() == "pong"
            status = client.get("/api/v1/auth/session", headers=headers).json()
            assert status["idle_expires_at"] == initial["idle_expires_at"]
            clock[0] += 1
            for method, path, body in (
                ("GET", "/api/v1/auth/me", None), ("GET", "/api/v1/auth/session", None),
                ("POST", "/api/v1/auth/activity", None),
                ("POST", "/api/v1/chat", {"message": "hello"}),
                ("POST", "/api/v1/chat/stream", {"message": "hello"}),
            ):
                result = client.request(method, path, headers=headers, **({"json": body} if body else {}))
                assert result.status_code == 401
                assert result.headers["X-Session-Reason"] == "idle"
            ws.send_text("ping")
            with pytest.raises(WebSocketDisconnect):
                ws.receive_text()


def test_activity_extends_only_its_token_and_cannot_resurrect_expired_session(clock):
    token, headers = login_session("staff")
    other_token, other_headers = login_session("admin")
    original = clock[0]
    with TestClient(app) as client:
        clock[0] += 600
        active = client.post("/api/v1/auth/activity", headers=headers)
        assert active.status_code == 200
        assert active.json()["idle_expires_at"] == clock[0] + 900
        clock[0] = original + 900
        assert client.get("/api/v1/auth/me", headers=other_headers).status_code == 401
        assert client.get("/api/v1/auth/me", headers=headers).status_code == 200
        # Logout remains effective even with a last-moment activity request.
        assert client.post("/api/v1/auth/logout", headers=headers).status_code == 200
        assert client.post("/api/v1/auth/activity", headers=headers).status_code == 401
        clock[0] += 900
        assert client.post("/api/v1/auth/activity", headers=other_headers).status_code == 401
    with SessionLocal() as db:
        assert db.get(AccessSessionRow, sha256(other_token.encode()).hexdigest()).idle_expires_at == original + 900


def test_missing_idle_record_requires_login_and_absolute_deadline_is_not_extended(clock):
    token, headers = login_session("customer")
    with SessionLocal.begin() as db:
        row = db.get(AccessSessionRow, sha256(token.encode()).hexdigest())
        row.expires_at = clock[0] + 100
    with TestClient(app) as client:
        clock[0] += 50
        status = client.post("/api/v1/auth/activity", headers=headers).json()
        assert status["idle_expires_at"] <= status["expires_at"]
        assert status["expires_at"] == clock[0] + 50
        with SessionLocal.begin() as db:
            db.delete(db.get(AccessSessionRow, sha256(token.encode()).hexdigest()))
        assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
        assert client.post("/api/v1/auth/activity", headers=headers).status_code == 401
    with SessionLocal() as db:
        assert db.get(AccessSessionRow, sha256(token.encode()).hexdigest()) is None


def test_activity_racing_past_deadline_fails_conditional_update(clock, monkeypatch):
    token, _ = login_session("admin")
    original = auth.account_session
    def crossing_deadline(token, db):
        row = original(token, db)
        clock[0] = row.idle_expires_at
        return row
    monkeypatch.setattr(auth, "account_session", crossing_deadline)
    with SessionLocal() as db, pytest.raises(auth.IdleSessionExpired):
        auth.session_status(token, db, activity=True)


def test_idle_migration_adds_empty_session_table_without_claiming_old_tokens(monkeypatch, tmp_path):
    import app.persistence as persistence
    from sqlalchemy import create_engine, inspect, text
    url = f"sqlite:///{(tmp_path / 'idle-upgrade.db').as_posix()}"
    engine = create_engine(url)
    persistence.Base.metadata.create_all(engine)
    with engine.begin() as connection:
        connection.execute(text("DROP TABLE access_sessions"))
        connection.execute(text("CREATE TABLE alembic_version (version_num VARCHAR(32) PRIMARY KEY)"))
        connection.execute(text("INSERT INTO alembic_version VALUES ('0007_revoked_access_tokens')"))
    monkeypatch.setattr(persistence, "DATABASE_URL", url)
    persistence.init_db()
    assert "access_sessions" in inspect(engine).get_table_names()
    with engine.connect() as connection:
        assert connection.execute(text("SELECT COUNT(*) FROM access_sessions")).scalar_one() == 0
        assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == "0011_account_login_lockout"
    engine.dispose()
