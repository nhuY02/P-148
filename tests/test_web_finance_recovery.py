"""Web finance keeps the selected method and advances after verification failures."""
import pytest
from app.agent.tool_calling.evidence import TurnEvidence
from app.agent.tool_calling.finance import finance_ui_action, prepare_options, simulation_constraints
from app.nlu.schema import ConversationState
from tests.test_native_tool_calling import ScriptedClient, answer, run, tool


def web_run(client, message, old, action=""):
    token = finance_ui_action.set(action)
    try:
        return run(client, message, old)
    finally:
        finance_ui_action.reset(token)


def draft_state(**values):
    return ConversationState(session_id="web-finance", native_memory={
        "finance_draft": {"kind": "installment", "model_name": "Flazz", "vehicle_id": "vinfast-flazz",
                          "vehicle_price_vnd": 14_200_000, "request_key": "keep-key", **values}})


def test_select_assisted_asks_first_missing_after_scope_check_and_keeps_draft():
    result, state = web_run(ScriptedClient(), "Nhờ AI lập yêu cầu", draft_state(), "finance-assisted")
    assert result["model_calls"] == 1  # One scope check; no generative call for the missing-field question.
    assert "trả trước bao nhiêu" in result["reply"]
    assert result["suggested_actions"] == []
    assert state["native_memory"]["finance_mode"] == "assisted"
    assert state["native_memory"]["finance_draft"]["request_key"] == "keep-key"
    assert state["history"][-2]["content"] == "Nhờ AI lập yêu cầu"


def test_schema_limits_are_tool_evidence_but_not_an_arbitrary_offer():
    data = prepare_options(model_name="Flazz")
    assert data["simulation_input_constraints"] == simulation_constraints()
    evidence = TurnEvidence.collect(draft_state(), "Nhờ AI", [{"tool_name": "prepare_finance_options",
        "result": {"status": "ok", "data": data}}])
    assert evidence.check("Chị chọn kỳ hạn mô phỏng từ 6 đến 60 tháng, lãi suất giả định từ 0 đến 40% mỗi năm.")[0]
    assert not evidence.check("Kỳ hạn mô phỏng 99 tháng.")[0]


def test_display_brand_prefix_does_not_make_known_model_ambiguous():
    data = prepare_options(model_name="VinFast Flazz", down_payment_vnd=5_000_000,
                           months=12, annual_interest_rate_percent=0)
    assert data["status"] == "ok"
    assert data["finance_draft"]["vehicle_id"] == "vinfast-flazz"
    assert data["simulation"]["monthly_payment_vnd"] > 0
    other = prepare_options(model_name="VinFast Flazz Max")
    assert other["finance_draft"]["vehicle_id"] != "vinfast-flazz"


def test_failed_repair_asks_next_field_without_losing_payment_or_repeating_menu():
    old = draft_state()
    old.native_memory["finance_mode"] = "assisted"
    client = ScriptedClient(answer(None, tool("prepare_finance_options", {"down_payment_vnd": 5_000_000})),
                            answer("Khoản phí 987654321 đồng"), answer(""))
    result, state = web_run(client, "Chị trả trước 5 triệu", old)
    assert result["stop_reason"] == "finance_collecting"
    assert "kỳ hạn bao nhiêu tháng" in result["reply"]
    assert "Bạn có thể chọn tự điền" not in result["reply"]
    assert state["native_memory"]["finance_draft"]["down_payment_vnd"] == 5_000_000
    assert state["native_memory"]["finance_mode"] == "assisted"
    assert result["suggested_actions"] == []  # The draft advanced; answer the next question directly.


def test_provider_error_keeps_known_zero_rate_and_asks_contact():
    old = draft_state(down_payment_vnd=5_000_000, months=12, annual_interest_rate_percent=0)
    old.native_memory["finance_mode"] = "assisted"
    result, state = web_run(ScriptedClient(RuntimeError("provider unavailable")), "Tiếp tục", old)
    assert "chưa xử lý xong" in result["reply"]
    assert "Thử lại bước này" in result["reply"]
    assert state["native_memory"]["finance_draft"]["annual_interest_rate_percent"] == 0
    assert not state["native_memory"]["pending_action"]


def test_web_model_can_record_natural_language_assistance_choice():
    client = ScriptedClient(answer(None, tool("prepare_finance_options", {
        "model_name": "Flazz", "interaction_mode": "assisted"})), answer("Chị dự kiến trả trước bao nhiêu?"))
    result, state = web_run(client, "Nhờ em lập giúp chị yêu cầu", draft_state())
    assert state["native_memory"]["finance_mode"] == "assisted"
    assert not result["suggested_actions"]


@pytest.mark.asyncio
@pytest.mark.parametrize("stream", [False, True])
async def test_web_endpoints_forward_explicit_action_without_changing_conversation(monkeypatch, stream):
    from app import main
    captured = []
    async def fake_turn(session_id, message, owner_id, progress_callback=None, *, action_id=None):
        captured.append((session_id, owner_id, action_id))
        return {"reply": "Chị dự kiến trả trước bao nhiêu?", "cost_usd": 0, "latency_ms": 0,
                "suggested_actions": []}
    monkeypatch.setattr(main, "_authenticate", lambda _: "buyer")
    monkeypatch.setattr(main, "_require_session_owner", lambda *_: None)
    monkeypatch.setattr(main, "get_session", lambda _: {"runtime": "native"})
    monkeypatch.setattr(main, "_process_turn", fake_turn)
    body = main.FrontendChatBody(message="Nhờ AI", conversation_id="same-conversation", action_id="finance-assisted")
    if stream:
        response = await main.frontend_chat_stream(body, authorization="Bearer test")
        chunks = [chunk async for chunk in response.body_iterator]
        assert 'same-conversation' in ''.join(chunks)
    else:
        response = await main.frontend_chat(body, authorization="Bearer test")
        assert response["conversation_id"] == "same-conversation"
    assert captured == [("same-conversation", "buyer", "finance-assisted")]
