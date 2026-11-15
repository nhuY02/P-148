"""QA A-05/A-06: no credentials in socket URLs; production HTTP protection."""
import logging
from datetime import timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.api import notifications_routes as notifications
from app.config import get_settings
from app.main import app
import app.main as main
from app.persistence import SessionLocal, UserRow, init_db
from app.services.auth import create_access_token, register_access_session


@pytest.fixture
def client():
    init_db()
    with TestClient(app) as client:
        yield client


@pytest.fixture
def token():
    uid = uuid4().hex
    token, _ = create_access_token(uid, uid + "@example.test", "customer")
    with SessionLocal.begin() as db:
        db.add(UserRow(id=uid, email=uid + "@example.test", hashed_password="unused", role="customer"))
        register_access_session(token, db)
    return token


@pytest.mark.parametrize("path", ["/docs", "/docs/", "/docs/oauth2-redirect", "/redoc", "/openapi.json"])
def test_production_hides_docs_and_adds_headers(client, monkeypatch, path):
    monkeypatch.setattr(get_settings(), "app_env", "production")
    response = client.get(path)
    assert response.status_code == 404
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Strict-Transport-Security"] == "max-age=31536000"
    assert "openapi" not in response.text


def test_development_docs_work_and_hsts_is_not_enabled(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "app_env", "development")
    assert client.get("/docs").status_code == 200
    assert client.get("/redoc").status_code == 200
    schema = client.get("/openapi.json")
    assert schema.status_code == 200 and "paths" in schema.json()
    assert "Strict-Transport-Security" not in schema.headers


@pytest.mark.parametrize("method,path,body,status", [
    ("GET", "/health", None, 200),
    ("GET", "/missing-security-test", None, 404),
    ("GET", "/api/v1/admin/logs", None, 401),
    ("POST", "/api/v1/chat", {"message": ""}, 422),
])
def test_security_headers_cover_success_and_errors(client, method, path, body, status):
    response = client.request(method, path, **({"json": body} if body is not None else {}))
    assert response.status_code == status
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert "geolocation=(self)" in response.headers["Permissions-Policy"]
    assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]


def test_first_frame_auth_receives_push_without_logging_credentials(client, token, caplog, monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example.test")
    with caplog.at_level(logging.INFO), client.websocket_connect(
        "/api/v1/notifications/ws", headers={"origin": "https://app.example.test"}
    ) as ws:
        ws.send_json({"type": "authenticate", "token": token})
        connected = ws.receive_json()
        assert connected["type"] == "connected"
        client.portal.call(notifications.manager.send_to_user, connected["user_id"],
                           {"type": "notification", "data": {"id": "synthetic-notification"}})
        assert ws.receive_json()["data"]["id"] == "synthetic-notification"
        ws.send_text("ping")
        assert ws.receive_text() == "pong"
    assert token not in caplog.text


def test_query_credentials_and_foreign_origin_are_rejected(client, token, monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example.test")
    for path, headers in [
        (f"/api/v1/notifications/ws?token={token}", {}),
        ("/api/v1/notifications/ws", {"origin": "https://attacker.example"}),
        ("/api/v1/notifications/ws", {"origin": "null"}),
    ]:
        with pytest.raises(WebSocketDisconnect) as error:
            with client.websocket_connect(path, headers=headers):
                pass
        assert error.value.code == 1008


@pytest.mark.parametrize("frame", ["ping", "{}", "[]", '{"type":"authenticate","token":123}',
                                    '{"type":"authenticate","token":"bad-token"}', "x" * 8193])
def test_no_notifications_before_valid_authentication(client, frame):
    with client.websocket_connect("/api/v1/notifications/ws") as ws:
        ws.send_text(frame)
        with pytest.raises(WebSocketDisconnect) as error:
            ws.receive_json()
        assert error.value.code == 1008


def test_silent_socket_authentication_times_out(client, monkeypatch):
    monkeypatch.setattr(notifications, "WS_AUTH_TIMEOUT_SECONDS", 0.01)
    with client.websocket_connect("/api/v1/notifications/ws") as ws:
        with pytest.raises(WebSocketDisconnect) as error:
            ws.receive_json()
        assert error.value.code == 1008


def test_expired_token_is_rejected_in_first_frame(client):
    token, _ = create_access_token("expired-test", "expired@example.test", "customer", timedelta(seconds=-1))
    with client.websocket_connect("/api/v1/notifications/ws") as ws:
        ws.send_json({"type": "authenticate", "token": token})
        with pytest.raises(WebSocketDisconnect):
            ws.receive_json()


def test_rate_limit_response_keeps_security_headers(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "app_env", "production")
    monkeypatch.setattr(get_settings(), "rate_limit_requests", 1)
    monkeypatch.setattr(main, "_RATE_BUCKETS", {})
    client.post("/api/v1/chat", json={"message": "hello"})
    response = client.post("/api/v1/chat", json={"message": "hello"})
    assert response.status_code == 429
    assert response.headers["X-Frame-Options"] == "DENY"


def test_unexpected_error_is_sanitized_and_keeps_security_headers(client, monkeypatch):
    def unavailable():
        raise RuntimeError("synthetic private failure")
    monkeypatch.setattr(main, "_catalog_value", lambda _row: unavailable())
    with TestClient(app, raise_server_exceptions=False) as checked:
        response = checked.get("/api/v1/vehicles")
    assert response.status_code == 503
    assert "synthetic private failure" not in response.text
    assert response.headers["X-Content-Type-Options"] == "nosniff"
