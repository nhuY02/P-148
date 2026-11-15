import json
import logging

import pytest
from sqlalchemy.exc import SQLAlchemyError

from src.api import routes


@pytest.mark.asyncio
async def test_health(client):
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"


@pytest.mark.asyncio
async def test_http_response_and_log_have_safe_request_id(client, caplog):
    with caplog.at_level(logging.INFO, logger="uvicorn.error"):
        response = await client.get("/health?ignored=sensitive-value")

    request_id = response.headers["X-Request-ID"]
    assert len(request_id) == 32
    record = next(json.loads(row.message) for row in caplog.records if '"event":"http_request"' in row.message)
    assert record == {
        "event": "http_request",
        "request_id": request_id,
        "method": "GET",
        "path": "/health",
        "status_code": 200,
        "duration_ms": record["duration_ms"],
    }
    assert "sensitive-value" not in caplog.text


@pytest.mark.asyncio
async def test_chat_empty_message(client):
    response = await client.post("/api/v1/chat", json={"message": ""})
    assert response.status_code == 422  # Validation error


@pytest.mark.asyncio
async def test_chat_overlong_message_is_rejected(client):
    response = await client.post("/api/v1/chat", json={"message": "x" * 5001})

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_chat_database_failure_is_bounded_and_sanitized(client, monkeypatch):
    def unavailable(*_args, **_kwargs):
        raise SQLAlchemyError("synthetic database detail that must not leak")

    monkeypatch.setattr(routes.ConversationService, "load", unavailable)
    response = await client.post("/api/v1/chat", json={"message": "Kyo đi được bao xa?"})

    assert response.status_code == 503
    assert response.json() == {"detail": "Không thể lưu hoặc tải hội thoại lúc này. Vui lòng thử lại."}
    assert "synthetic database detail" not in response.text


@pytest.mark.asyncio
async def test_agent_status(client):
    response = await client.get("/api/v1/status")
    assert response.status_code == 200
