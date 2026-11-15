"""Regression coverage for cash down payments and missing financing policies."""
import pytest

from app.config import Settings
from app.nlu.schema import ConversationState, ToolStatus
from app.tools import calculations
from app.agent.tool_calling.evidence import TurnEvidence
from app.agent.tool_calling.registry import build_registry
from tests.test_native_tool_calling import ScriptedClient, answer, run, tool


QUESTION = "Nếu tôi mua chiếc Evo Lite Neo, trả trước 8 củ thì trả góp trong bao lâu?"


@pytest.fixture(autouse=True)
def no_finance_defaults(monkeypatch):
    monkeypatch.setattr(calculations, "get_settings", lambda: Settings(_env_file=None))


def missing_evidence(message=QUESTION):
    result = build_registry()["estimate_installment"].handler(
        model_name="Evo Lite Neo", down_payment_vnd=8_000_000)
    return TurnEvidence.collect(ConversationState(session_id="installment"), message, [{
        "tool_name": "estimate_installment", "result": {"status": result["status"], "data": result}}])


def test_cash_down_payment_is_converted_in_code():
    result = calculations.estimate_installment({"model_name": "Evo Lite Neo",
        "down_payment_vnd": 8_000_000, "months": 16, "apr": 0})
    assert result.status is ToolStatus.estimate
    assert result.data.totals["down_payment_vnd"] == 8_000_000
    assert result.data.totals["financed_principal_vnd"] == 6_400_000
    assert result.data.totals["monthly_payment_vnd"] == 400_000
    assert result.inputs["down_payment_vnd"] == 8_000_000


def test_missing_term_and_apr_are_not_invented():
    result = calculations.estimate_installment({"model_name": "Evo Lite Neo", "down_payment_vnd": 8_000_000})
    assert result.status is ToolStatus.not_configured
    assert result.data is None
    assert result.assumptions["missing"] == ["installments_months", "installments_apr"]


@pytest.mark.parametrize("extra", [
    {"down_payment_vnd": -1}, {"down_payment_vnd": 14_400_000},
    {"down_payment_vnd": 15_000_000}, {"down_payment_vnd": float("inf")},
    {"down_payment_vnd": 8_000_000, "down_payment_pct": 0.5},
])
def test_invalid_or_conflicting_cash_inputs(extra):
    result = calculations.estimate_installment({"model_name": "Evo Lite Neo", **extra})
    assert result.status is ToolStatus.error


def test_customer_down_payment_is_scoped_and_catalog_context_survives():
    evidence = missing_evidence()
    assert evidence.check("Với Evo Lite Neo, khoản trả trước của anh là 8 triệu. Anh muốn trả trong bao lâu?")[0]
    assert evidence.check("Bạn muốn trả trước 8 triệu cho Evo Lite Neo. Chưa có kỳ hạn được xác nhận.")[0]
    assert evidence.check("Evo Lite Neo giá 14,4 triệu theo catalog.")[0]
    for text in ("Evo Lite Neo giá 8 triệu.", "Xe yêu cầu trả trước 8 triệu.",
                 "Khoản trả trước của anh là 9 triệu.", "Mỗi tháng trả 8 triệu.",
                 "Lãi suất 8%.", "Trả góp trong 8 tháng."):
        assert not evidence.check(text)[0], text


def test_customer_number_is_not_taken_from_model_arguments():
    assert not missing_evidence("Mua Evo Lite Neo").check("Khoản trả trước của anh là 8 triệu.")[0]


def test_native_missing_finance_returns_clarification_with_source():
    client = ScriptedClient(answer(None, tool("estimate_installment", {
        "model_name": "Evo Lite Neo", "down_payment_vnd": 8_000_000})),
        answer("Với Evo Lite Neo, khoản trả trước của anh là 8 triệu. Hiện chưa có lãi suất và kỳ hạn được xác nhận. Anh dự kiến mỗi tháng trả khoảng bao nhiêu?"))
    result, _ = run(client, QUESTION)
    assert result["stop_reason"] == "completed"
    assert result["verifier_pass"] and result["retry_count"] == 0
    assert result["sources"] and result["citations"]
    assert result["intent"] == "installment_info"
    assert "Nguồn tham khảo" in result["reply"]
    assert "estimate_installment" not in result["used_tools"]  # Calculation did not succeed.


def test_failed_repair_still_preserves_useful_finance_clarification():
    client = ScriptedClient(answer(None, tool("estimate_installment", {
        "model_name": "Evo Lite Neo", "down_payment_vnd": 8_000_000})),
        answer("Lãi suất 987%"), answer("Lãi suất 987%"))
    result, _ = run(client, QUESTION)
    assert result["stop_reason"] == "partial_verified"
    assert result["verifier_pass"] and result["citations"]
    assert "mỗi tháng" in result["reply"] and "987" not in result["reply"]


def test_latest_down_payment_supersedes_old_value():
    evidence = missing_evidence()
    evidence = TurnEvidence.collect(ConversationState(session_id="history", history=[
        {"role": "user", "content": "Tôi trả trước 6 triệu"}]), QUESTION, evidence.tool_invocations)
    assert evidence.check("Khoản trả trước của anh là 8 triệu.")[0]
    assert not evidence.check("Khoản trả trước của anh là 6 triệu.")[0]
