"""Chat API compatibility tests for the single Agent V2 runtime."""

import pytest

from src.db.seed import init_db


@pytest.fixture(autouse=True)
def setup_chat_db() -> None:
    init_db()


@pytest.mark.asyncio
async def test_chat_calls_agent_v2_and_preserves_response_shape(client) -> None:
    result = await client.post("/api/v1/chat", json={"message": "Kyo đi được bao xa?"})
    assert result.status_code == 200
    payload = result.json()
    assert "km" in payload["response"]
    assert payload["conversation_id"]
    assert payload["session_token"]
    assert payload["sources"]
    assert payload["runtime"]["llm_calls"] == 0


@pytest.mark.asyncio
async def test_chat_unsupported_entity_never_invents_fact(client) -> None:
    result = await client.post("/api/v1/chat", json={"message": "Honda Vision giá bao nhiêu?"})
    assert result.status_code == 200
    payload = result.json()
    assert "Honda Vision" in payload["response"]
    assert "không suy đoán" in payload["response"]
    assert payload["response_mode"] == "unsupported"
    assert payload["sources"] == []
    assert payload["runtime"]["route"] == "fast_response"
