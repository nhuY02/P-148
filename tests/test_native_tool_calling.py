"""Offline provider scripts exercise the actual runtime, without keyword routing."""
import asyncio
import copy
import json

import pytest

from app.agent.tool_calling.registry import ToolSpec, build_registry
from app.agent.tool_calling.runtime import run_turn
from app.config import get_settings
from app.nlu.schema import ConversationState


def tool(name, args, call_id="call-1"):
    return {"id": call_id, "type": "function",
            "function": {"name": name, "arguments": json.dumps(args)}}


def answer(content=None, *calls):
    result = {"role": "assistant", "content": content}
    if calls:
        result["tool_calls"] = list(calls)
    return result


class ScriptedClient:
    def __init__(self, *responses, scope_response=None):
        self.responses = iter(responses)
        self.requests = []
        self.scope_requests = []
        self.scope_response = scope_response or answer(json.dumps({"decision": "in_scope"}))

    async def complete(self, messages, tools, **options):
        if options.get("scope"):
            self.scope_requests.append((copy.deepcopy(messages), tools, options))
            if isinstance(self.scope_response, Exception):
                raise self.scope_response
            return self.scope_response, {"input_tokens": 10, "output_tokens": 5}
        self.requests.append((copy.deepcopy(messages), tools, options))
        response = next(self.responses)
        if isinstance(response, Exception):
            raise response
        return response, {"input_tokens": 10, "output_tokens": 5}


@pytest.fixture(autouse=True)
def settings(monkeypatch):
    cfg = get_settings()
    monkeypatch.setattr(cfg, "agent_runtime", "legacy")
    monkeypatch.setattr(cfg, "agent_max_rounds", 6)
    monkeypatch.setattr(cfg, "executor_input_cost_per_million", None)
    monkeypatch.setattr(cfg, "executor_output_cost_per_million", None)
    for field in ("max_model_calls_per_conversation", "max_tool_steps", "agent_output_chars", "agent_tool_timeout"):
        monkeypatch.setattr(cfg, field, getattr(cfg, field))
    return cfg


def run(client, message="Thông tin xe", old=None, **kwargs):
    return asyncio.run(run_turn(old or ConversationState(session_id="native-test"), message,
                                client=client, **kwargs))


def test_registry_exposes_schemas_without_server_identity():
    registry = build_registry()
    for spec in registry.values():
        definition = spec.definition()["function"]
        assert definition["parameters"]["additionalProperties"] is False
        assert "session_id" not in definition["parameters"]["properties"]
        assert "store" not in definition["parameters"]["properties"]


def test_multi_call_ids_and_repeat_tool_do_not_overwrite_results():
    client = ScriptedClient(
        answer(None, tool("get_vehicle", {"model": "Kyo"}, "a"),
               tool("get_vehicle", {"model": "Viper"}, "b")),
        answer("Đã tra cứu thông tin hai mẫu xe."),
    )
    result, state = run(client)
    assert result["tool_steps"] == 2
    assert result["used_tools"] == ["get_vehicle", "get_vehicle"]
    messages = client.requests[1][0]
    outputs = [m for m in messages if m["role"] == "tool"]
    assert [m["tool_call_id"] for m in outputs] == ["a", "b"]
    assert "Kyo" in outputs[0]["content"] and "Viper" in outputs[1]["content"]
    assert state["runtime"] == "native" and state["state_version"] == 2
    assert set(state["last_models"]) == {"Kyo", "Viper"}
    assert result["model_call_count"] == 3


def test_model_selects_tools_with_no_classifier_or_legacy_gate(monkeypatch):
    import app.graph as graph

    def forbidden(*_args, **_kwargs):
        raise AssertionError("legacy routing must not be called")

    monkeypatch.setattr(graph.GRAPH, "invoke", forbidden)
    client = ScriptedClient(answer(None, tool("get_cheapest_vehicles", {})),
                            answer("Đã tìm thấy các mẫu xe có giá thấp trong catalog."))
    import app.agent.tool_calling.runtime as runtime

    monkeypatch.setattr(runtime, "ModelClient", lambda cfg: client)
    client.close = _noop
    monkeypatch.setattr(get_settings(), "openai_api_key", "offline-placeholder")
    result, _ = asyncio.run(graph.process("native-test", "Câu không có từ khóa", {"runtime": "native"}))
    assert result["used_tools"] == ["get_cheapest_vehicles"]


async def _noop():
    pass


def test_unknown_tool_and_bad_arguments_return_tool_errors():
    client = ScriptedClient(answer(None, tool("shell", {}, "a"),
                                  tool("get_vehicle", {"model": "Kyo", "session_id": "other"}, "b")),
                            answer("Bạn muốn hỏi thông tin gì thêm?"))
    result, _ = run(client)
    outputs = [json.loads(m["content"]) for m in client.requests[1][0] if m["role"] == "tool"]
    assert [o["status"] for o in outputs] == ["blocked", "invalid_arguments"]
    assert result["used_tools"] == []


def test_no_tool_for_greeting_and_history_context():
    old = ConversationState(session_id="native-test", last_models=["Kyo", "Viper"],
                            history=[{"role": "user", "content": "So sánh xe"}])
    client = ScriptedClient(answer("Chào bạn, mình có thể giúp gì?"))
    result, state = run(client, "Chào", old)
    assert result["tool_steps"] == 0 and result["verifier_pass"]
    assert "Viper" in client.requests[0][0][1]["content"]
    assert state["history"][-2]["content"] == "Chào"


def test_hallucinated_price_is_repaired_without_tools():
    client = ScriptedClient(answer("Giá xe là 987654321 VND."), answer("Bạn muốn hỏi mẫu xe nào?"))
    result, _ = run(client)
    assert result["retry_count"] == 1 and result["verifier_pass"]
    assert client.requests[1][2]["allow_tools"] is False
    assert "987654321" not in result["reply"]


def test_budget_blocks_repair_and_failed_calls_are_counted(settings):
    settings.max_model_calls_per_conversation = 1  # Historical totals are audit data for native.
    previous_retries = settings.llm_max_retries
    settings.llm_max_retries = 0
    client = ScriptedClient(answer("Giá là 987654321 VND."))
    result, state = run(client)
    assert result["retry_count"] == 0 and not result["verifier_pass"]
    assert state["total_model_calls"] == 2
    failed, _ = run(ScriptedClient(RuntimeError("offline")))
    assert failed["model_call_count"] == 2 and failed["cost_usd"] is None
    settings.llm_max_retries = previous_retries


def test_no_progress_stops_repeated_tool_calls():
    client = ScriptedClient(answer(None, tool("get_vehicle", {"model": "Kyo"}, "a")),
                            answer(None, tool("get_vehicle", {"model": "Kyo"}, "b")))
    result, _ = run(client)
    assert result["stop_reason"] == "no_progress"
    assert result["tool_steps"] == 1


def test_dependent_calls_across_rounds_preserve_complete_protocol():
    client = ScriptedClient(answer(None, tool("get_catalog_overview", {}, "catalog")),
                            answer(None, tool("get_vehicle", {"model": "Kyo"}, "detail")),
                            answer("Đã tra cứu thông tin xe."))
    result, _ = run(client)
    assert result["model_call_count"] == 4
    assert result["used_tools"] == ["get_catalog_overview", "get_vehicle"]
    assert [m["tool_call_id"] for m in client.requests[-1][0] if m["role"] == "tool"] == ["catalog", "detail"]


def test_historical_conversation_total_does_not_block_native(settings):
    old = ConversationState(session_id="native-test", total_model_calls=settings.max_model_calls_per_conversation)
    client = ScriptedClient(answer("Bạn có thể tiếp tục cuộc trò chuyện."))
    result, _ = run(client, old=old)
    assert len(client.requests) == 1 and result["stop_reason"] == "completed"


def test_per_invocation_tool_limit(settings):
    settings.max_tool_steps = 1
    client = ScriptedClient(answer(None, tool("get_vehicle", {"model": "Kyo"})),
                            answer(None, tool("get_vehicle", {"model": "Viper"}, "b")),
                            answer("Bạn muốn mình làm rõ phần nào?"))
    result, _ = run(client)
    outputs = [json.loads(m["content"]) for m in client.requests[2][0] if m["role"] == "tool"]
    assert outputs[-1]["error"] == "max_tool_steps"
    assert result["used_tools"] == ["get_vehicle"]


def test_write_requires_confirmation_and_is_stable_across_restart():
    args = {"summary": "Cần nhân viên hỗ trợ", "model": "Kyo"}
    first, pending = run(ScriptedClient(answer(None, tool("handoff_to_human", args)), answer("Xin xác nhận.")))
    assert not first["needs_handoff"] and first["clarify"]
    old = ConversationState.model_validate(pending)
    def script():
        return ScriptedClient(answer(None, tool("handoff_to_human", args)), answer("Đã ghi nhận."))
    confirmed, state = run(script(), "xác nhận", old)
    assert confirmed["needs_handoff"] and state["native_memory"]["pending_action"] is None
    from app.graph import QUEUE

    QUEUE.items[:] = [item for item in QUEUE.items if item["id"] != confirmed["ticket_id"]]
    retried, _ = run(script(), "xác nhận", old)
    assert retried["ticket_id"] == confirmed["ticket_id"]


def test_confirmation_cannot_change_action_or_session():
    args = {"summary": "Cần hỗ trợ", "model": "Kyo"}
    _, pending = run(ScriptedClient(answer(None, tool("handoff_to_human", args)), answer("Xin xác nhận.")))
    old = ConversationState.model_validate(pending)
    client = ScriptedClient(answer(None, tool("handoff_to_human", {**args, "summary": "Thay đổi"})),
                            answer("Cần xác nhận lại."))
    result, _ = run(client, "xác nhận", old)
    assert result["needs_handoff"] and not client.requests
    from app.graph import QUEUE

    ticket = next(row for row in QUEUE.items if row["id"] == result["ticket_id"])
    assert ticket["summary"] == args["summary"] and ticket["session_id"] == old.session_id


def test_timeout_and_oversized_result(settings):
    base = build_registry()["get_catalog_overview"]
    spec = ToolSpec(base.name, base.description, base.schema, lambda: {"text": "x" * 2000}, base.intent)
    settings.agent_output_chars = 1000
    client = ScriptedClient(answer(None, tool(base.name, {})), answer("Bạn muốn hỏi mẫu xe nào?"))
    result, _ = run(client, registry={spec.name: spec})
    assert result["used_tools"] == []
    assert "output_too_large" in client.requests[1][0][-1]["content"]


def test_native_pending_action_is_redacted_before_persistence():
    from app.persistence import redact_state

    state = {"native_memory": {"pending_action": {"arguments": {"summary": "Gọi 0901234567"}}}}
    assert "0901234567" not in json.dumps(redact_state(state))


def test_duplicate_call_ids_are_rejected_before_execution():
    client = ScriptedClient(answer(None, tool("get_vehicle", {"model": "Kyo"}),
                                  tool("get_vehicle", {"model": "Viper"})))
    result, _ = run(client)
    assert result["stop_reason"] == "invalid_tool_protocol"
    assert result["tool_steps"] == 0


def test_tool_timeout_returns_recoverable_error(settings):
    import time

    base = build_registry()["get_catalog_overview"]
    def slow():
        time.sleep(0.03)
        return {"vehicles": []}

    spec = ToolSpec(base.name, base.description, base.schema, slow, base.intent)
    settings.agent_tool_timeout = 0.001
    client = ScriptedClient(answer(None, tool(base.name, {})), answer("Bạn có thể thử lại nhé."))
    result, _ = run(client, registry={spec.name: spec})
    assert result["used_tools"] == []
    assert "tool_timeout" in client.requests[1][0][-1]["content"]


def test_reported_usage_and_cost_sum_every_round(settings):
    settings.executor_input_cost_per_million = 2
    settings.executor_output_cost_per_million = 4
    client = ScriptedClient(answer(None, tool("get_vehicle", {"model": "Kyo"})), answer("Đã tra cứu."))
    result, state = run(client)
    assert result["input_tokens"] == 30 and result["output_tokens"] == 15
    assert result["cost_usd"] == pytest.approx(0.00012)
    assert state["total_cost_usd"] == result["cost_usd"]


def test_native_runtime_stays_pinned_across_configuration_changes(monkeypatch):
    import app.agent.tool_calling.runtime as runtime
    import app.graph as graph

    client = ScriptedClient(answer("Chào bạn."))
    client.close = _noop
    monkeypatch.setattr(runtime, "ModelClient", lambda cfg: client)
    monkeypatch.setattr(get_settings(), "openai_api_key", "offline-placeholder")
    result, state = asyncio.run(graph.process("native-test", "Chào", {"runtime": "native"}))
    assert result["path"] == "llm" and state["runtime"] == "native"


def test_cancel_pending_action_does_not_create_ticket():
    args = {"summary": "Cần hỗ trợ"}
    _, pending = run(ScriptedClient(answer(None, tool("handoff_to_human", args)), answer("Xin xác nhận.")))
    result, state = run(ScriptedClient(answer("Đã hủy yêu cầu.")), "hủy",
                        ConversationState.model_validate(pending))
    assert state["native_memory"]["pending_action"] is None
    assert not result["needs_handoff"]


def test_model_adapter_sends_native_protocol_and_no_forced_tool(monkeypatch, settings):
    from types import SimpleNamespace

    import app.agent.tool_calling.model_client as adapter
    from app.agent.tool_calling.model_client import ModelClient

    received = {}
    async def create(**kwargs):
        received.update(kwargs)
        return SimpleNamespace(choices=[SimpleNamespace(finish_reason="stop", message=SimpleNamespace(
            content="Chào bạn", tool_calls=None))], usage=SimpleNamespace(prompt_tokens=12, completion_tokens=7))

    fake = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    monkeypatch.setattr(adapter, "AsyncOpenAI", lambda **kwargs: fake)
    client = ModelClient(settings)
    response, usage = asyncio.run(client.complete([{"role": "user", "content": "Chào"}],
                                                 [build_registry()["get_vehicle"].definition()], timeout=1))
    assert received["tool_choice"] == "auto" and received["parallel_tool_calls"] is False
    assert received["tools"][0]["function"]["name"] == "get_vehicle"
    assert response["content"] == "Chào bạn" and usage["input_tokens"] == 12


@pytest.mark.asyncio
async def test_http_chat_and_stream_persist_native_state_and_keep_ownership(monkeypatch, tmp_path, settings):
    from httpx import ASGITransport, AsyncClient
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    import app.agent.tool_calling.runtime as runtime
    import app.main as main
    import app.persistence as persistence

    engine = create_engine(f"sqlite:///{(tmp_path / 'native.db').as_posix()}",
                           connect_args={"check_same_thread": False})
    persistence.Base.metadata.create_all(engine)
    local = sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr(main, "SessionLocal", local)
    monkeypatch.setattr(persistence, "SessionLocal", local)
    monkeypatch.setattr(settings, "agent_runtime", "native")
    monkeypatch.setattr(settings, "app_env", "development")
    monkeypatch.setattr(settings, "openai_api_key", "offline-placeholder")
    def create_client(cfg):
        client = ScriptedClient(answer(None, tool("get_vehicle", {"model": "Kyo", "show_vehicle_cards": True})),
                                answer("Đã tra cứu thông tin mẫu xe Kyo."))
        client.close = _noop
        return client

    monkeypatch.setattr(runtime, "ModelClient", create_client)
    async with AsyncClient(transport=ASGITransport(app=main.app), base_url="http://test") as http:
        first = await http.post("/api/v1/chat", json={"message": "Thông tin Kyo"})
        assert first.status_code == 200, first.text
        payload = first.json()
        assert payload["used_tools"] == ["get_vehicle"]
        assert payload["recommendations"] and payload["sources"]
        session_id = payload["conversation_id"]
        assert persistence.get_session(session_id)["runtime"] == "native"
        streamed = await http.post("/api/v1/chat/stream", json={
            "message": "Xe này có màu gì?", "conversation_id": session_id},
            headers={"Authorization": "Bearer " + payload["session_token"]})
        assert streamed.status_code == 200 and '"complete"' in streamed.text
        assert '"llm_executor"' in streamed.text
        assert len(persistence.get_session(session_id)["history"]) == 4
        legacy_endpoint = await http.post("/chat", json={"session_id": session_id, "message": "Thông tin Kyo"},
                                          headers={"Authorization": "Bearer " + payload["session_token"]})
        assert legacy_endpoint.status_code == 200
        assert legacy_endpoint.json()["used_tools"] == ["get_vehicle"]
        denied = await http.post("/api/v1/chat", json={
            "message": "Xem lại", "conversation_id": session_id})
        assert denied.status_code == 401
