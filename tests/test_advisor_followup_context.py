"""Read-topic persistence, task changes, contextual clarification and boundaries."""
import json

import pytest

from app.agent.tool_calling.conversation_context import KEY, read_topic
from app.agent.tool_calling.scope import scope_messages
from app.config import get_settings
from app.nlu.schema import ConversationState
from tests.test_native_tool_calling import ScriptedClient, answer, run
from tests.test_vehicle_groups import planned as group_plan
from tests.test_vehicle_fact_answers import planned as fact_plan


def old_state(plan, message="Cho chị xem thông tin"):
    result, state = run(ScriptedClient(scope_response=plan), message)
    assert result["verifier_pass"]
    return ConversationState.model_validate(state)


def payload(client):
    return json.loads(client.scope_requests[0][0][-1]["content"])


def test_single_model_group_remembers_group_task_for_next_subject():
    old = old_state(group_plan("Kinet"), "Kinet có những dòng nào?")
    assert old.last_models == ["Kinet"]
    assert old.native_memory[KEY]["task"] == "list_vehicle_models"
    assert old.native_memory[KEY]["subject"] == "Kinet"
    client = ScriptedClient(scope_response=group_plan("Evo"))
    result, state = run(client, "Evo thì sao em?", old)
    assert payload(client)["active_read_topic"] == old.native_memory[KEY]
    assert result["stop_reason"] == "vehicle_group" and len(result["recommendations"]) == 7
    assert state["native_memory"][KEY]["subject"] == "Evo"
    assert old.native_memory[KEY]["subject"] == "Kinet"  # Input state is not mutated.


def test_group_context_survives_state_serialization_and_switches_again():
    old = old_state(group_plan("Evo"))
    old = ConversationState.model_validate_json(old.model_dump_json())
    client = ScriptedClient(scope_response=group_plan("Amio"))
    result, state = run(client, "Còn Amio cho chị xem tương tự nhé", old)
    assert result["stop_reason"] == "vehicle_group" and len(result["recommendations"]) == 3
    assert payload(client)["active_read_topic"]["task"] == "list_vehicle_models"
    assert state["native_memory"][KEY]["subject"] == "Amio"


def test_older_conversation_exposes_previous_read_kind_without_inventing_fields():
    old = old_state(group_plan("Kinet"))
    old.native_memory.pop(KEY)
    data = json.loads(scope_messages(old, "Evo thì sao?")[-1]["content"])
    assert data["active_read_topic"] is None
    assert data["previous_read_task"] == "list_vehicle_models"
    assert data["history"] == old.history


def test_price_task_remains_distinct_from_group_listing():
    old = old_state(fact_plan("Kinet", ["price"]))
    client = ScriptedClient(scope_response=fact_plan("Evo", ["price"]))
    result, state = run(client, "Evo thì sao?", old)
    assert payload(client)["active_read_topic"]["task"] == "get_vehicle_facts"
    assert payload(client)["active_read_topic"]["fields"] == ["price"]
    assert result["stop_reason"] == "vehicle_facts" and not result["recommendations"]
    assert state["native_memory"][KEY]["subject"] == "Evo"


def test_explicit_new_question_replaces_the_previous_fields_and_task():
    old = old_state(group_plan("Evo"))
    result, state = run(ScriptedClient(scope_response=fact_plan("Amio", ["charge_time"])), "Amio sạc mấy tiếng?", old)
    assert result["stop_reason"] == "vehicle_facts"
    assert state["native_memory"][KEY]["task"] == "get_vehicle_facts"
    assert state["native_memory"][KEY]["fields"] == ["charge_time"]
    assert "4.5 giờ" in result["reply"] and "11,600,000" not in result["reply"]


def test_new_subject_does_not_reuse_the_old_two_battery_configuration():
    old = old_state(fact_plan("Evo", ["range"], "two_batteries"))
    result, state = run(ScriptedClient(scope_response=fact_plan("Amio", ["range"])), "Còn Amio?", old)
    assert "65 km" in result["reply"] and "165 km" not in result["reply"]
    assert state["native_memory"][KEY]["configuration"] == "one_battery"


def test_unclear_followup_gets_a_contextual_question_with_bounded_retention():
    old = old_state(group_plan("Kinet"))
    unclear = answer(json.dumps({"decision": "unclear"}))
    result, state = run(ScriptedClient(scope_response=unclear), "Cái đó thế nào?", old)
    assert "tiếp tục xem các mẫu trong một nhóm xe" in result["reply"]
    assert state["native_memory"][KEY]["clarification_turns"] == 1
    _, state = run(ScriptedClient(scope_response=unclear), "Chị chưa rõ", ConversationState.model_validate(state))
    assert KEY not in state["native_memory"]


def test_price_clarification_names_the_existing_topic_without_inventing_a_subject():
    old = old_state(fact_plan("Kinet", ["price"]))
    result, _ = run(ScriptedClient(scope_response=answer('{"decision":"unclear"}')), "Cái kia thì sao?", old)
    assert "hỏi tiếp về giá của mẫu xe nào" in result["reply"]


def test_out_of_scope_clears_read_topic_without_losing_finance_draft():
    old = old_state(group_plan("Evo"))
    old.native_memory["finance_draft"] = {"model_name": "Amio", "down_payment_vnd": 5_000_000}
    result, state = run(ScriptedClient(scope_response=answer('{"decision":"out_of_scope"}')), "Đối thơ với chị", old)
    assert result["stop_reason"] == "out_of_scope" and result["tool_steps"] == 0
    assert KEY not in state["native_memory"]
    assert state["native_memory"]["finance_draft"] == old.native_memory["finance_draft"]


def test_switch_to_clock_clears_old_read_topic():
    old = old_state(group_plan("Evo"))
    result, state = run(ScriptedClient(scope_response=answer('{"decision":"in_scope","date_request":"today"}')), "Hôm nay ngày mấy?", old)
    assert result["stop_reason"] == "server_clock" and KEY not in state["native_memory"]


def test_failed_lookup_does_not_leave_a_successful_old_task_active():
    old = old_state(group_plan("Evo"))
    _, state = run(ScriptedClient(scope_response=fact_plan("not-a-model", ["price"])), "Xe này giá sao?", old)
    assert KEY not in state["native_memory"]


def test_fresh_chat_and_invalid_context_do_not_inherit_a_task():
    assert json.loads(scope_messages(ConversationState(session_id="new"), "Evo thì sao?")[-1]["content"])["active_read_topic"] is None
    assert read_topic({KEY: {"task": "create_finance_request", "fields": ["price"]}}) is None


def test_faq_price_remembers_task_and_static_faq_clears_it(monkeypatch):
    monkeypatch.setattr(get_settings(), "native_faq_enabled", True)
    result, state = run(ScriptedClient(), "Giá Kyo?")
    assert result["stop_reason"] == "faq_hit"
    assert state["native_memory"][KEY]["fields"] == ["price"]
    assert state["native_memory"][KEY]["subject"] == "Kyo"
    _, state = run(ScriptedClient(), "Bạn hỗ trợ những gì?", ConversationState.model_validate(state))
    assert KEY not in state["native_memory"]


@pytest.mark.parametrize("text", ["1.024 kWh", "1,024 kWh"])
def test_three_decimal_battery_capacity_is_verified_without_accepting_wrong_magnitude(text):
    from app.guardrails import verify
    source = {"file": "synthetic.json", "record_id": "battery"}
    assert verify(text, {"capacity": 1.024, "source": source})[0]
    assert not verify(text, {"capacity": 1024, "source": source})[0]
    assert verify("1.024 VND", {"price": 1024, "source": source})[0]
