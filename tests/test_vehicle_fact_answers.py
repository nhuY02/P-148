"""Fact answers are rendered from current catalog evidence, not model prose."""
import json
from dataclasses import replace

import pytest

from app.agent.tool_calling.registry import build_registry
from app.agent.tool_calling.vehicle_facts import lookup, render
from app.nlu.schema import ConversationState
from tests.test_native_tool_calling import ScriptedClient, answer, run


def planned(model="Evo", fields=None, configuration=None, price_basis="with_battery"):
    return answer(json.dumps({"decision": "in_scope", "fact_request": {
        "model": model, "configuration": configuration, "price_basis": price_basis,
        "fields": fields or ["price", "range"]}}))


@pytest.mark.parametrize("message", [
    "VinFast Evo giá bao nhiêu và đi được bao xa?", "Evo bán nhiêu, chạy được mấy cây?",
    "giá với quãng đường của Evo thế nào em", "Em cho chị giá Evo cùng tầm chạy nhé",
])
def test_fact_plan_produces_all_requested_facts_without_generation(message):
    for _ in range(10):
        client = ScriptedClient(scope_response=planned())
        result, state = run(client, message)
        assert result["stop_reason"] == "vehicle_facts"
        assert result["model_calls"] == 1 and not client.requests
        assert result["used_tools"] == ["get_vehicle_facts"]
        assert "24,100,000 VND" in result["reply"] and "83 km" in result["reply"]
        assert result["sources"] and result["verifier_pass"]
        assert state["native_memory"]["fact_context"]["model"] == "Evo"


def test_followup_battery_has_capacity_and_charging_and_keeps_context():
    _, state = run(ScriptedClient(scope_response=planned()), "Evo giá và tầm chạy?")
    old = ConversationState.model_validate(state)
    client = ScriptedClient(scope_response=planned(None, ["battery_capacity", "charge_time"]))
    result, _ = run(client, "Còn pin của nó, sạc bao lâu?", old)
    assert "1.5 kWh" in result["reply"] and "4.5 giờ" in result["reply"]
    assert "chưa có dữ liệu" not in result["reply"]
    assert result["model_calls"] == 1 and result["verifier_pass"]
    payload = json.loads(client.scope_requests[0][0][-1]["content"])
    assert payload["fact_context"]["configuration"] == "one_battery"


def test_two_batteries_uses_selected_catalog_configuration():
    client = ScriptedClient(scope_response=planned("Kyo", ["range", "battery_capacity"], "two_batteries"))
    result, state = run(client, "Kyo hai pin đi bao xa và tổng pin bao nhiêu?")
    assert "160 km" in result["reply"] and "3 kWh" in result["reply"]
    assert "2 pin" in result["reply"] and result["verifier_pass"]
    assert state["native_memory"]["fact_context"]["configuration"] == "two_batteries"


@pytest.mark.parametrize("model", [None, "not-a-real-model"])
def test_missing_or_unknown_model_asks_instead_of_guessing(model):
    client = ScriptedClient(scope_response=planned(model))
    result, _ = run(client, "Giá bao nhiêu?")
    assert result["clarify"] and result["stop_reason"] == "vehicle_fact_clarification"
    assert not result["recommendations"] and not client.requests


def test_ambiguous_previous_models_do_not_silently_choose_one():
    old = ConversationState(session_id="facts-multiple", last_models=["Kyo", "Viper"])
    result, _ = run(ScriptedClient(scope_response=planned(None)), "Nó giá bao nhiêu?", old)
    assert result["clarify"] and result["tool_steps"] == 0


def test_explicit_new_model_replaces_prior_model_and_configuration():
    old = ConversationState(session_id="facts-new", last_models=["Kyo"],
        native_memory={"fact_context": {"model": "Kyo", "configuration": "two_batteries", "price_basis": "with_battery"}})
    result, state = run(ScriptedClient(scope_response=planned("Amio", ["price"])), "Giá Amio?", old)
    assert "11,600,000 VND" in result["reply"] and result["verifier_pass"]
    assert state["native_memory"]["fact_context"]["model"] == "Amio"


def test_unpriced_configuration_never_computes_extra_battery_price():
    data = lookup("Evo", ["price", "range"], "two_batteries")
    reply = render(data)
    assert "chưa có dữ liệu" in reply and "165 km" in reply
    assert "24,100,000" not in reply


def test_without_battery_price_uses_separate_offer():
    result, _ = run(ScriptedClient(scope_response=planned("Evo", ["price"], price_basis="without_battery")),
                    "Evo chưa pin giá sao?")
    assert "chưa gồm pin" in result["reply"] and "18,800,000 VND" in result["reply"]
    assert result["verifier_pass"]


def test_unknown_configuration_is_not_replaced_with_default():
    result, _ = run(ScriptedClient(scope_response=planned(configuration="unsupported")), "Cấu hình này giá sao?")
    assert result["clarify"] and "24,100,000" not in result["reply"]


def test_transient_read_failure_retries_once_without_another_model_call():
    registry = build_registry()
    original = registry["get_vehicle_facts"]
    attempts = []
    def flaky(**args):
        attempts.append(args)
        if len(attempts) == 1:
            raise OSError("temporary read failure")
        return original.handler(**args)
    registry[original.name] = replace(original, handler=flaky)
    result, _ = run(ScriptedClient(scope_response=planned()), registry=registry)
    assert len(attempts) == 2 and result["retry_count"] == 1
    assert result["model_calls"] == 1 and result["stop_reason"] == "vehicle_facts"
    assert result["verifier_pass"]


def test_persistent_read_error_is_technical_failure_not_missing_product_data():
    registry = build_registry()
    def unavailable(**args):
        raise OSError("read unavailable")
    registry["get_vehicle_facts"] = replace(registry["get_vehicle_facts"], handler=unavailable)
    result, _ = run(ScriptedClient(scope_response=planned()), registry=registry)
    assert result["stop_reason"] == "vehicle_fact_unavailable" and not result["verifier_pass"]
    assert "lỗi kỹ thuật" in result["reply"] and "chưa đủ dữ liệu" not in result["reply"]
    assert not result["sources"] and result["tool_steps"] == 2


def test_battery_bundle_and_field_order_are_independent_of_parser_order():
    replies = {render(lookup("Evo", fields)) for fields in (
        ["charge_time"], ["battery_type", "charge_time"], ["battery_capacity", "charge_time"])}
    assert len(replies) == 1
    reply = replies.pop()
    assert "1.5 kWh" in reply and "LFP" in reply and "4.5 giờ" in reply
    assert render(lookup("Evo", ["range", "price"])) == render(lookup("Evo", ["price", "range"]))


def test_missing_capacity_does_not_hide_known_charge_time(monkeypatch):
    import copy
    from app.tools import catalog
    rows = copy.deepcopy(catalog.catalog())
    evo = next(r for r in rows if r["name"] == "Evo")
    evo["configurations"][0]["total_energy_kwh"]["value"] = None
    monkeypatch.setattr(catalog, "catalog", lambda: rows)
    reply = render(lookup("Evo", ["charge_time"]))
    assert "4.5 giờ" in reply and "chưa có dữ liệu xác minh" in reply
    assert "1.5 kWh" not in reply


def test_new_vehicle_tool_result_invalidates_prior_configuration():
    from tests.test_native_tool_calling import tool
    old = ConversationState(session_id="facts-changed", last_models=["Evo"], native_memory={
        "fact_context": {"model": "Evo", "configuration": "two_batteries", "price_basis": "with_battery"}})
    client = ScriptedClient(answer(None, tool("get_vehicle", {"model": "Kyo"})),
                            answer("Đã tra cứu thông tin xe."))
    _, state = run(client, "Xem Kyo", old)
    assert "fact_context" not in state["native_memory"] and state["last_models"] == ["Kyo"]


def test_native_fact_tool_also_bypasses_model_generation():
    from tests.test_native_tool_calling import tool
    client = ScriptedClient(answer(None, tool("get_vehicle_facts", {"model": "Evo", "fields": ["price", "range"]})))
    result, _ = run(client, "Thông tin Evo")
    assert result["stop_reason"] == "vehicle_facts" and result["model_calls"] == 2
    assert "24,100,000" in result["reply"] and "83 km" in result["reply"]
