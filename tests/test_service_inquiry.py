"""Service-boundary questions receive direct answers without tool side effects."""
import json

import pytest

from app.agent.tool_calling.scope import SERVICE_REPLIES, REFUSAL
from app.nlu.schema import ConversationState
from tests.test_native_tool_calling import ScriptedClient, answer, run


def classified(service, decision="in_scope"):
    return ScriptedClient(scope_response=answer(json.dumps({
        "decision": decision, "fact_request": None, "service_inquiry": service})))


@pytest.mark.parametrize("message", [
    "bên mình có bán ô tô không em", "Ở đây có kinh doanh xe hơi không?",
    "Bên mình có bán ô tô VF 9 không?",
])
def test_other_product_category_gets_direct_service_answer(message):
    client = classified("other_product_category")
    result, _ = run(client, message)
    assert result["reply"] == SERVICE_REPLIES["other_product_category"]
    assert result["reply"].startswith("Dạ không chị")
    assert "ngoài phạm vi" not in result["reply"]
    assert result["intent"] == "service_inquiry" and result["stop_reason"] == "service_inquiry"
    assert result["model_calls"] == 1 and not client.requests
    assert not result["used_tools"] and not result["sources"]


def test_general_capabilities_answer_does_not_refuse():
    result, _ = run(classified("capabilities"), "Em hỗ trợ chị những gì?")
    assert result["reply"] == SERVICE_REPLIES["capabilities"]
    assert result["verifier_pass"] and result["tool_steps"] == 0


def test_service_answer_preserves_current_vehicle_and_finance_workflow():
    old = ConversationState(session_id="service-context", last_models=["Evo"], native_memory={
        "finance_draft": {"model_name": "Evo"},
        "pending_action": {"tool_name": "create_finance_request", "arguments": {"model_name": "Evo"}},
        "fact_context": {"model": "Evo", "configuration": "one_battery"}})
    original = old.model_dump()
    result, new = run(classified("other_product_category"), "Bên mình có ô tô không?", old)
    for field in ("finance_draft", "pending_action", "fact_context"):
        assert new["native_memory"][field] == original["native_memory"][field]
    assert new["last_models"] == ["Evo"]
    assert old.model_dump() == original and not result["suggested_actions"]


def test_service_annotation_never_overrides_out_of_scope_decision():
    result, _ = run(classified("other_product_category", "out_of_scope"), "VF 9 giá bao nhiêu?")
    assert result["reply"] == REFUSAL and result["stop_reason"] == "out_of_scope"


def test_other_product_advice_cannot_use_inconsistent_in_scope_label():
    client = ScriptedClient(scope_response=answer(json.dumps({
        "decision": "in_scope", "fact_request": None, "service_inquiry": None,
        "product_category": "other"})))
    result, _ = run(client, "Thế cho chị giá VF 9 đi")
    assert result["reply"] == REFUSAL and not client.requests
