"""Production guests can chat without gaining account or other-session access."""
import json
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

import app.main as main
import app.persistence as persistence
from app.api import deps
from app.config import get_settings


@pytest.fixture
def guest_backend(monkeypatch, tmp_path):
    engine = create_engine(f"sqlite:///{(tmp_path / 'guest.db').as_posix()}",
                           connect_args={"check_same_thread": False})
    persistence.Base.metadata.create_all(engine)
    sessions = sessionmaker(engine, expire_on_commit=False)
    for module in (main, persistence, deps):
        monkeypatch.setattr(module, "SessionLocal", sessions)
    cfg = get_settings()
    monkeypatch.setattr(cfg, "app_env", "production")
    monkeypatch.setattr(cfg, "agent_runtime", "native")
    monkeypatch.setattr(cfg, "native_faq_enabled", True)
    monkeypatch.setattr(cfg, "native_window_quota_enabled", False)
    yield sessions
    engine.dispose()


def completed(response, path):
    assert response.status_code == 200, response.text
    if path.endswith("/stream"):
        events = [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith("data: ")]
        return next(event["data"] for event in events if event.get("type") == "complete")
    return response.json()


@pytest.mark.asyncio
@pytest.mark.parametrize("path", ["/api/v1/chat", "/api/v1/chat/stream"])
async def test_guest_starts_continues_and_isolated_from_other_guest(guest_backend, path):
    async with AsyncClient(transport=ASGITransport(app=main.app), base_url="http://test") as http:
        first = completed(await http.post(path, json={"message": "Bạn hỗ trợ những gì?"}), path)
        token = first["session_token"]
        claims = jwt.decode(token, get_settings().jwt_secret_key, algorithms=["HS256"])
        assert claims["typ"] == "guest" and claims["sub"].startswith("guest-")
        assert 11 * 3600 < claims["exp"] - datetime.now(UTC).timestamp() <= 12 * 3600
        sid = first["conversation_id"]
        continuation = {"message": "Cần cung cấp gì để được tư vấn xe?", "conversation_id": sid}
        second = completed(await http.post(path, json=continuation,
                           headers={"Authorization": f"Bearer {token}"}), path)
        assert second["conversation_id"] == sid and second["response"]
        assert len(persistence.get_session(sid)["history"]) == 4
        other = completed(await http.post(path, json={"message": "Bạn hỗ trợ những gì?"}), path)
        denied = await http.post(path, json={**continuation, "session_token": token},
                                headers={"Authorization": "Bearer " + other["session_token"]})
        assert denied.status_code == 403
        missing = await http.post(path, json={**continuation, "session_token": token})
        assert missing.status_code == 401  # Body token alone does not authorize a continuation.
        assert (await http.get(f"/sessions/{sid}", headers={
            "Authorization": "Bearer " + other["session_token"]})).status_code == 403
        with guest_backend() as db:
            row = db.get(persistence.ConversationRow, sid)
            assert row.owner_id == claims["sub"]
            assert not list(db.scalars(select(persistence.UserRow)))  # No account was created.


@pytest.mark.asyncio
@pytest.mark.parametrize("path", ["/api/v1/chat", "/api/v1/chat/stream"])
async def test_guest_expired_forged_and_malformed_tokens_are_rejected(guest_backend, path):
    secret = get_settings().jwt_secret_key
    valid = {"sub": "guest-" + "a" * 32, "typ": "guest", "exp": datetime.now(UTC) + timedelta(hours=1)}
    tokens = [
        jwt.encode({**valid, "exp": datetime.now(UTC) - timedelta(seconds=1)}, secret, algorithm="HS256"),
        jwt.encode(valid, "not-the-server-signing-secret", algorithm="HS256"),
        jwt.encode({**valid, "sub": "customer-1"}, secret, algorithm="HS256"),
        "not-a-jwt",
    ]
    async with AsyncClient(transport=ASGITransport(app=main.app), base_url="http://test") as http:
        for token in tokens:
            response = await http.post(path, json={"message": "Bạn hỗ trợ những gì?"},
                                       headers={"Authorization": f"Bearer {token}"})
            assert response.status_code == 401


@pytest.mark.asyncio
async def test_guest_chat_token_cannot_access_accounts_or_submit_leads(guest_backend):
    async with AsyncClient(transport=ASGITransport(app=main.app), base_url="http://test") as http:
        first = completed(await http.post("/api/v1/chat", json={"message": "Bạn hỗ trợ những gì?"}), "/api/v1/chat")
        headers = {"Authorization": "Bearer " + first["session_token"]}
        for path in ("/api/v1/auth/me", "/api/v1/leads/mine", "/api/v1/leads", "/api/v1/admin/logs"):
            assert (await http.get(path, headers=headers)).status_code == 401
        response = await http.post("/api/v1/leads", headers=headers, json={
            "kind": "purchase_advice", "vehicle_id": "vinfast-kyo",
            "customer_name": "Synthetic Guest", "customer_phone": "0901234567"})
        assert response.status_code == 401
        with guest_backend() as db:
            assert not list(db.scalars(select(persistence.LeadRow)))
