import asyncio

import pytest
from sqlalchemy import select

from app.agent.tool_calling.context import build_messages
from app.agent.tool_calling.evidence import TurnEvidence
from app.agent.tool_calling.finance import customer_income, finance_ui_action, prepare_options, FINANCE_RETRY_PROMPT
from app.agent.tool_calling.registry import build_registry
from app.agent.tool_calling.tool_executor import ToolExecutor
from app.config import get_settings
from app.nlu.schema import ConversationState
from app.persistence import LeadRow
from tests.test_native_finance_flow import finance_db
from tests.test_native_tool_calling import ScriptedClient, tool, answer
from tests.test_web_finance_recovery import web_run


def collected_state():
    return ConversationState(session_id="complete-video-regression", native_memory={
        "finance_mode": "assisted",
        "finance_draft": {"kind": "installment", "model_name": "ZGoo", "vehicle_id": "vinfast-zgoo",
            "vehicle_price_vnd": 13_300_000, "down_payment_vnd": 8_000_000, "months": 6,
            "annual_interest_rate_percent": 12, "request_key": "same-financial-draft"},
        "finance_contact": {"customer_name": "Synthetic Buyer", "customer_phone": "0901234567", "occupation": "Lập trình viên"}},
        history=[{"role": "user", "content": "Điện thoại [PHONE], nghề nghiệp lập trình viên"},
                 {"role": "assistant", "content": "Thu nhập hàng tháng chị muốn khai trong yêu cầu là bao nhiêu?"}])


def execute(old, message, args, name="prepare_finance_options"):
    token = finance_ui_action.set("")
    try:
        executor = ToolExecutor(build_registry(), get_settings(), old, message)
        result = asyncio.run(executor.execute(tool(name, args), remaining=10))
        return result, executor
    finally:
        finance_ui_action.reset(token)


def test_last_income_answer_goes_directly_to_preview_then_confirmed_lead(finance_db):
    factory, notify = finance_db
    result, state = web_run(ScriptedClient(), "30 củ nhé", collected_state())
    assert result["model_calls"] == 1 and result["stop_reason"] == "finance_action"
    assert "30,000,000 VND" in result["reply"] and "Chưa tạo đơn" in result["reply"]
    assert state["native_memory"]["finance_contact"]["monthly_income_vnd"] == 30_000_000
    assert state["native_memory"]["pending_action"]["request_key"] == "same-financial-draft"
    assert {a["action_id"] for a in result["suggested_actions"]} == {"finance-confirm", "finance-cancel"}
    with factory() as db:
        assert not db.scalars(select(LeadRow)).all()
    confirmed, _ = web_run(ScriptedClient(), "xác nhận", ConversationState.model_validate(state))
    assert confirmed["model_calls"] == 0 and "chờ nhân viên" in confirmed["reply"]
    with factory() as db:
        assert len(db.scalars(select(LeadRow)).all()) == 1
    # Retried confirmation is still the same request.
    web_run(ScriptedClient(), "xác nhận", ConversationState.model_validate(state))
    with factory() as db:
        assert len(db.scalars(select(LeadRow)).all()) == 1
    assert notify.await_count == 1


@pytest.mark.parametrize("proposed", ["[PHONE]", "[PHONE] nhé", "invalid", None])
def test_model_cannot_replace_saved_phone_on_unrelated_contact_update(proposed):
    old = collected_state()
    result, executor = execute(old, "Nghề nghiệp lập trình viên", {"occupation": "Lập trình viên", "customer_phone": proposed})
    assert result["status"] == "ok"
    assert executor.finance_contact["customer_phone"] == "0901234567"
    assert old.native_memory["finance_contact"].get("monthly_income_vnd") is None


def test_explicit_new_phone_comes_from_customer_text_not_model_guess():
    result, executor = execute(collected_state(), "Đổi số liên hệ thành 0987654321", {"customer_phone": "[PHONE]"})
    assert result["status"] == "ok"
    assert executor.finance_contact["customer_phone"] == "0987654321"
    result, executor = execute(collected_state(), "Đổi số liên hệ thành 0123456789", {"customer_phone": "0123456789"})
    assert result["status"] == "invalid_arguments"
    assert executor.finance_contact["customer_phone"] == "0901234567"


def test_null_model_fields_do_not_erase_contact_when_preparing_confirmation():
    old = collected_state()
    old.native_memory["finance_contact"]["monthly_income_vnd"] = 30_000_000
    result, executor = execute(old, "Chuẩn bị bản tóm tắt", {
        "kind": "installment", "model_name": "ZGoo", "down_payment_vnd": 8_000_000,
        "months": 6, "annual_interest_rate_percent": 12, "customer_name": None, "customer_phone": None,
        "occupation": None, "monthly_income_vnd": None}, name="create_finance_request")
    assert result["status"] == "needs_confirmation"
    assert executor.pending["arguments"]["customer_name"] == "Synthetic Buyer"


def test_income_is_customer_criterion_and_not_product_evidence():
    old = collected_state()
    data = prepare_options(model_name="ZGoo", monthly_income_vnd=30_000_000)
    evidence = TurnEvidence.collect(old, "30 củ nhé", [{"tool_name": "prepare_finance_options", "result": {"status": "ok", "data": data}}])
    assert evidence.check("Thu nhập tự khai của chị là 30 triệu đồng/tháng.")[0]
    assert evidence.check("Thu nhập hàng tháng chị tự khai là 30.000.000 VND.")[0]
    for draft in ("Thu nhập tự khai là 31 triệu đồng.", "ZGoo giá 30 triệu đồng.", "Phí hồ sơ 30 triệu đồng.",
                  "Thu nhập tối thiểu bắt buộc 30 triệu đồng."):
        assert not evidence.check(draft)[0], draft
    unrelated = TurnEvidence.collect(ConversationState(session_id="no-income"), "Nhờ AI", evidence.tool_invocations)
    assert not unrelated.check("Thu nhập tự khai là 30 triệu đồng.")[0]


def test_income_short_answer_requires_income_context_and_latest_correction_wins():
    assert customer_income(ConversationState(session_id="no-context"), "30 củ nhé") is None
    old = collected_state()
    old.history += [{"role": "user", "content": "30 củ nhé"}, {"role": "assistant", "content": "Chưa xử lý xong, thử lại nhé"}]
    assert customer_income(old, "Hãy xử lý lại")["value"] == 30_000_000
    assert customer_income(old, "Thu nhập thực tế của chị là 32 triệu mỗi tháng")["value"] == 32_000_000
    assert customer_income(old, "Thu nhập không phải 30 triệu") is None


def test_model_context_exposes_phone_status_instead_of_redacted_placeholder():
    messages = build_messages(collected_state(), "30 củ nhé")
    assert '"customer_phone_recorded": true' in messages[1]["content"]
    assert "0901234567" not in messages[1]["content"]


def test_existing_failed_session_can_resume_from_the_prefilled_retry_text():
    old = collected_state()
    old.history += [{"role": "user", "content": "30 củ nhé"},
                    {"role": "assistant", "content": "Em chưa xử lý xong, chị thử lại nhé."}]
    result, state = web_run(ScriptedClient(), FINANCE_RETRY_PROMPT, old)
    assert result["model_calls"] == 1 and result["stop_reason"] == "finance_action"
    assert state["native_memory"]["finance_contact"]["monthly_income_vnd"] == 30_000_000


def test_complete_tool_update_does_not_need_another_model_response():
    old = collected_state()
    old.native_memory["finance_contact"].pop("occupation")
    old.native_memory["finance_contact"]["monthly_income_vnd"] = 30_000_000
    client = ScriptedClient(answer(None, tool("prepare_finance_options", {
        "occupation": "Lập trình viên", "customer_phone": "[PHONE]"})))
    result, state = web_run(client, "Lập trình viên", old)
    assert result["model_calls"] == 2 and result["stop_reason"] == "finance_action"
    assert state["native_memory"]["pending_action"]["tool_name"] == "create_finance_request"
