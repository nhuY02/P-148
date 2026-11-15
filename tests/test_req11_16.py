from __future__ import annotations

import asyncio
from pathlib import Path

import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.nlu.schema import Intent, IntentPrediction, ResultSource
from app.tools.hitl import HandoffStore, handoff_to_human


def test_handoff_retries_dedupe_pending_ticket():
    queue = HandoffStore()
    first = handoff_to_human(queue, "deposit_request", "Customer asks for help.", "deposit_request", "s-1", "Evo")
    retry = handoff_to_human(queue, "deposit_request", "Customer asks for help.", "deposit_request", "s-1", "Evo")
    assert retry["id"] == first["id"]
    assert len(queue.items) == 1
    assert first["status"] == "pending"


def test_classifier_budget_prevents_provider_call(monkeypatch):
    import app.graph as graph

    class MustNotCall:
        source = "jev"

        def classify(self, *_args, **_kwargs):
            raise AssertionError("classifier called after budget exhaustion")

    monkeypatch.setattr(graph, "CLASSIFIER", MustNotCall())
    monkeypatch.setattr(graph.get_settings(), "max_model_calls_per_conversation", 1, raising=False)
    result, _ = asyncio.run(graph.process("budget-capped", "Một câu hỏi tự do", {"total_model_calls": 1}))
    assert result["intent"] == "unclear"
    assert result["model_call_count"] == 0


def test_session_read_endpoint_requires_authentication():
    from app.main import session

    with pytest.raises(HTTPException) as error:
        session("some-session-id", authorization=None)
    assert error.value.status_code == 401


def test_frontend_chat_rejects_blank_or_extra_fields():
    from app.main import FrontendChatBody

    with pytest.raises(ValidationError):
        FrontendChatBody.model_validate({"message": "  "})
    with pytest.raises(ValidationError):
        FrontendChatBody.model_validate({"message": "hello", "admin": True})


def test_tool_exception_is_normalized_without_failing_the_request(monkeypatch):
    import app.graph as graph

    monkeypatch.setattr(graph.tools, "get_vehicle", lambda *_args: (_ for _ in ()).throw(TimeoutError()))
    result, _ = asyncio.run(graph.process("tool-failure", "Thông tin xe Evo"))
    assert result["intent"] == "vehicle_info"
    assert result["used_tools"] == ["get_vehicle"]
    assert result["reply"]


def test_tool_step_limit_blocks_follow_on_tool(monkeypatch):
    import app.graph as graph
    from app.nlu.schema import IntentResult

    monkeypatch.setattr(graph.get_settings(), "max_tool_steps", 1, raising=False)
    state = {
        "classification": IntentResult(
            intent=Intent.find_showroom, confidence=1, reason="official support required", source="rule"
        ),
        "slots": {"location": "Hanoi", "_mask": 0},
        "message": "Find a showroom in Hanoi", "session_id": "tool-step-limit",
    }
    result = graph._execute(state)
    assert result["tool_steps"] == 1
    assert result["used_tools"] == ["find_showrooms"]


def test_persistence_redacts_phone_and_tool_logs_never_include_arguments(caplog):
    import logging

    import app.graph as graph
    from app.persistence import redact

    raw_message = "Call me at 0912345678"
    assert "0912345678" not in redact(raw_message)
    private_payload = "0912345678"
    with caplog.at_level(logging.WARNING, logger="app.graph"):
        graph._run_tool("get_vehicle", lambda _value: (_ for _ in ()).throw(TimeoutError()), private_payload)
    assert private_payload not in caplog.text


def test_app_alembic_baseline_is_repeatable_on_fresh_database(monkeypatch, tmp_path: Path):
    from sqlalchemy import create_engine, inspect

    import app.persistence as persistence

    database = tmp_path / "migration.db"
    monkeypatch.setattr(persistence, "DATABASE_URL", f"sqlite:///{database.as_posix()}")
    persistence.init_db()
    persistence.init_db()
    inspector = inspect(create_engine(f"sqlite:///{database.as_posix()}"))
    assert {"sessions", "messages", "handoffs", "llm_calls"}.issubset(set(inspector.get_table_names()))


def test_staff_handoff_resolves_once_and_requires_configured_key(monkeypatch, tmp_path: Path):
    from types import SimpleNamespace

    import app.main as main
    import app.persistence as persistence

    engine = create_engine(f"sqlite:///{(tmp_path / 'staff.db').as_posix()}")
    persistence.Base.metadata.create_all(engine)
    local = sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr(main, "SessionLocal", local)
    monkeypatch.setattr(main, "get_settings", lambda: SimpleNamespace(staff_api_key="staff-test-key"))
    with local.begin() as db:
        db.add(persistence.HandoffRow(
            id="ticket-1", session_id="s-1", intent="complaint", reason="complaint",
            summary="Customer reports a vehicle issue.", status="pending",
        ))
    assert main.resolve("ticket-1", "staff-test-key")["status"] == "resolved"
    with pytest.raises(HTTPException) as error:
        main.resolve("ticket-1", "staff-test-key")
    assert error.value.status_code == 409


def test_staff_endpoints_fail_closed_without_key(monkeypatch):
    from types import SimpleNamespace

    import app.main as main

    monkeypatch.setattr(main, "get_settings", lambda: SimpleNamespace(staff_api_key=""))
    with pytest.raises(HTTPException) as error:
        main.staff_guard(None)
    assert error.value.status_code == 403


@pytest.mark.asyncio
async def test_chat_rate_limit_is_configurable_and_returns_429(monkeypatch):
    from types import SimpleNamespace

    import httpx

    import app.main as main

    async def fake_process(_session_id, _message, _owner_id):
        return {"reply": "ok"}

    settings = SimpleNamespace(rate_limit_requests=1, rate_limit_window_seconds=60)
    monkeypatch.setattr(main, "get_settings", lambda: settings)
    monkeypatch.setattr(main, "_authenticate", lambda _authorization: "customer-1")
    monkeypatch.setattr(main, "_require_session_owner", lambda _sid, _owner: None)
    monkeypatch.setattr(main, "_process_turn", fake_process)
    main._RATE_BUCKETS.clear()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url="http://test") as client:
        first = await client.post("/chat", json={"session_id": "rate-a", "message": "Xin chào"})
        second = await client.post("/chat", json={"session_id": "rate-b", "message": "Xin chào"})
    assert first.status_code == 200
    assert first.headers.get("x-request-id")
    assert second.status_code == 429


@pytest.mark.asyncio
async def test_chat_rejects_session_owned_by_another_customer(monkeypatch):
    import app.main as main
    from app.nlu.schema import ChatRequest

    monkeypatch.setattr(main, "_authenticate", lambda _authorization: "customer-1")
    monkeypatch.setattr(main, "_session_owner", lambda _sid: "customer-2")
    with pytest.raises(HTTPException) as error:
        await main.chat(ChatRequest(session_id="existing", message="Xin chào"), "Bearer ignored-by-test")
    assert error.value.status_code == 403


def test_jev_routes_and_gpt_answers_from_current_tool_evidence(monkeypatch):
    import app.graph as graph
    # The offline fixture clears credentials. Enable the legacy phrasing branch
    # with a synthetic marker; fake_phrase below never calls a provider.
    monkeypatch.setattr(graph.get_settings(), "openai_api_key", "offline-test-placeholder")

    class JevFake:
        source = ResultSource.jev

        def classify(self, _text, _context=None):
            intent = Intent.vehicle_info
            return IntentPrediction(
                intent=intent, confidence=0.95,
                probabilities={choice: float(choice == intent) for choice in Intent},
            )

    captured = []
    def fake_phrase(intent, language, evidence, repair=False):
        captured.append((intent, language, evidence, repair))
        return "Feliz 2025 là mẫu xe trong catalog.", {"input_tokens": 20, "output_tokens": 15}

    monkeypatch.setattr(graph, "CLASSIFIER", JevFake())
    monkeypatch.setattr(graph, "phrase", fake_phrase)
    result, updated = asyncio.run(
        graph.process("jev-gpt", "Could you tell me about it?", {"slots": {"model": "Feliz 2025"}})
    )
    assert captured and captured[0][0] == "vehicle_info"
    assert captured[0][2].get("get_vehicle")
    assert result["path"] == "llm"
    assert result["model_call_count"] == 2
    assert result["cost_usd"] is None  # Jev usage/pricing is unavailable.
    assert result["verifier_pass"] is True
    assert updated["total_model_calls"] == 2
