from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import jwt
import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

SECRET = "unit-test-session-signing-secret"


def _token(subject="customer-1", *, expires=None):
    return jwt.encode(
        {"sub": subject, "role": "customer", "exp": expires or datetime.now(UTC) + timedelta(minutes=5)},
        SECRET,
        algorithm="HS256",
    )


def test_bearer_jwt_is_verified_and_subject_is_returned(monkeypatch):
    import app.main as main
    from app.persistence import AccessSessionRow, Base, UserRow
    from hashlib import sha256
    import time
    from sqlalchemy.pool import StaticPool

    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    local = sessionmaker(engine)
    token = _token()
    with local.begin() as db:
        db.add(UserRow(id="customer-1", email="owner@example.test", hashed_password="unused", role="customer"))
        db.add(AccessSessionRow(token_hash=sha256(token.encode()).hexdigest(), user_id="customer-1",
                               idle_expires_at=time.time()+1800, idle_timeout_seconds=1800, expires_at=time.time()+3600))
    monkeypatch.setattr(main, "SessionLocal", local)

    monkeypatch.setattr(main, "get_settings", lambda: SimpleNamespace(jwt_secret_key=SECRET))
    assert main._authenticate(f"Bearer {token}") == "customer-1"
    for authorization in (None, "Bearer invalid", f"Bearer {_token(expires=datetime.now(UTC) - timedelta(seconds=1))}"):
        with pytest.raises(HTTPException) as error:
            main._authenticate(authorization)
        assert error.value.status_code == 401


@pytest.mark.asyncio
@pytest.mark.parametrize("environment", ["development", "production"])
async def test_guest_can_start_and_continue_owned_session(monkeypatch, environment):
    import app.main as main
    from app.main import FrontendChatBody

    monkeypatch.setattr(
        main,
        "get_settings",
        lambda: SimpleNamespace(app_env=environment, jwt_secret_key=SECRET),
    )
    owners = {}
    processed = []

    def require_owner(session_id, owner_id, guest_token=None):
        if session_id in owners and owners[session_id] != owner_id:
            raise HTTPException(403, "owner mismatch")

    async def fake_process(session_id, message, owner_id):
        owners[session_id] = owner_id
        processed.append((message, owner_id))
        return {
            "reply": "Đã nhận câu hỏi thử nghiệm.", "sources": [], "recommendations": [],
            "needs_handoff": False, "path": "rule", "mask": None, "used_tools": [],
            "cost_usd": None, "latency_ms": 1, "model_call_count": 0,
            "input_tokens": None, "output_tokens": None, "verifier_pass": True,
            "retry_count": 0, "tool_steps": 0,
        }

    monkeypatch.setattr(main, "_require_session_owner", require_owner)
    monkeypatch.setattr(main, "_process_turn", fake_process)
    first = await main.frontend_chat(FrontendChatBody(message="Đề cử xe cho tôi"), authorization=None)
    assert first["session_token"]
    token = first["session_token"]
    second = await main.frontend_chat(
        FrontendChatBody(
            message="Ngân sách 30 triệu", conversation_id=first["conversation_id"], session_token=token
        ),
        authorization=f"Bearer {token}",
    )
    assert second["conversation_id"] == first["conversation_id"]
    assert processed[0][1] == processed[1][1]


def test_guest_session_requires_a_signing_key(monkeypatch):
    import app.main as main

    monkeypatch.setattr(
        main,
        "get_settings",
        lambda: SimpleNamespace(app_env="production", jwt_secret_key=""),
    )
    with pytest.raises(HTTPException) as error:
        main._create_guest_session()
    assert error.value.status_code == 503


def test_conversation_owner_is_persisted_and_checked(monkeypatch, tmp_path):
    import app.main as main
    import app.persistence as persistence

    engine = create_engine(f"sqlite:///{(tmp_path / 'owner.db').as_posix()}")
    persistence.Base.metadata.create_all(engine)
    local = sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr(main, "SessionLocal", local)
    monkeypatch.setattr(persistence, "SessionLocal", local)
    monkeypatch.setattr(main, "get_settings", lambda: SimpleNamespace(jwt_secret_key=SECRET))
    persistence.save_turn(
        "owned-session", {"history": []}, "hello", "hi", {"latency_ms": 1, "intent": "smalltalk"}, owner_id="customer-1"
    )

    main._require_session_owner("owned-session", "customer-1")
    with pytest.raises(HTTPException) as error:
        main._require_session_owner("owned-session", "customer-2")
    assert error.value.status_code == 403

    with local.begin() as db:
        db.add(persistence.ConversationRow(id="legacy-session", status="active", owner_id=None))
    with pytest.raises(HTTPException) as legacy_error:
        main._require_session_owner("legacy-session", "customer-1")
    assert legacy_error.value.status_code == 403


def test_owner_migration_adds_owner_to_existing_schema(monkeypatch, tmp_path):
    from sqlalchemy import inspect

    from app.persistence import init_db

    db_path = tmp_path / "legacy.db"
    engine = create_engine(f"sqlite:///{db_path.as_posix()}")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE conversations (id VARCHAR(100) PRIMARY KEY, status VARCHAR(20), state_json JSON, created_at DATETIME, updated_at DATETIME)"))
    engine.dispose()

    import app.persistence as persistence

    monkeypatch.setattr(persistence, "DATABASE_URL", f"sqlite:///{db_path.as_posix()}")
    init_db()
    inspector = inspect(create_engine(persistence.DATABASE_URL))
    assert "owner_id" in {column["name"] for column in inspector.get_columns("conversations")}
    assert "ix_conversations_owner_id" in {index["name"] for index in inspector.get_indexes("conversations")}
