"""Real native loop + shared calculator, scripted provider only."""
import asyncio
from types import SimpleNamespace

import pytest

from app.agent.tool_calling.energy_comparison import grounded_arguments, merge_draft, prepare_comparison
from app.agent.tool_calling.registry import build_registry
from app.agent.tool_calling.runtime import TECHNICAL_FAILURE
from app.nlu.schema import ConversationState
from app.tools.cost_calculator import calculate_operating_cost
from tests.test_native_tool_calling import ScriptedClient, answer, run, tool

QUESTION = "Chiếc Vero X so với xe xăng thì có tiết kiệm hơn không em?"


def turn(args, message=QUESTION, state=None):
    client = ScriptedClient(answer(None, tool("compare_with_gasoline", args)), ValueError("unexpected_second_request"))
    metrics, updated = run(client, message, old=ConversationState.model_validate(state) if state else None)
    assert len(client.requests) == 1
    return metrics, updated


def test_exact_question_asks_basis_without_second_provider_request_or_generic_fallback():
    result, state = turn({"model_name": "Vero X"})
    assert result["stop_reason"] == "energy_comparison" and result["verifier_pass"]
    assert "giả định tham khảo" in result["reply"] and "mức tiêu hao xe đang đi" in result["reply"]
    assert state["native_memory"]["energy_draft"]["model_name"] == "Vero X"
    assert len(result["suggested_actions"]) == 2
    assert result["recommendations"] == []
    assert any("vinfast" in (c.get("url") or "") for c in result["citations"])


def test_reference_conversation_keeps_inputs_and_requires_explicit_reference_prices():
    _, state = turn({"model_name": "Vero X"})
    result, state = turn({"comparison_basis": "reference"}, "Dùng giả định tiêu hao tham khảo", state)
    assert "bao nhiêu km" in result["reply"]
    result, state = turn({"daily_distance_km": 20}, "Chị đi 20 km/ngày", state)
    assert "sạc tại nhà" in result["reply"]
    result, state = turn({"charging_mode": "home"}, "Sạc ở nhà", state)
    assert "Giá xăng lưu trong dự án đã cũ" in result["reply"]
    result, state = turn({"price_mode": "reference"}, "Dùng giá tham chiếu có ngày để mô phỏng", state)
    assert result["verifier_pass"] and "đồng/tháng" in result["reply"]
    assert "không phải giá hiện hành" in result["reply"] and "2026-09-27" in result["reply"]
    assert "không phải thông số của mẫu xe xăng cụ thể" in result["reply"]
    assert "chưa gồm giá mua" in result["reply"]
    assert state["native_memory"]["energy_draft"]["daily_distance_km"] == 20


def test_explicit_prices_and_consumption_match_website_calculator_exactly():
    args = {"model_name": "Vero X", "comparison_basis": "customer", "daily_distance_km": 20,
            "days_per_month": 22, "charging_mode": "home", "gasoline_liter_per_100km": 2.5,
            "electricity_vnd_kwh": 3500, "gasoline_vnd_liter": 25000}
    prepared = prepare_comparison(**args)
    website = calculate_operating_cost(vehicle_id="vinfast-vero-x", configuration_id=prepared["energy_draft"]["configuration_id"],
        daily_distance_km=20, days_per_month=22, charging_mode="home", gas_consumption_l_per_100km=2.5,
        electricity_price_vnd_per_kwh=3500, gasoline_price_vnd_per_liter=25000)
    for key in ("monthly_distance_km", "electricity_cost_per_month_vnd", "gasoline_cost_per_month_vnd", "estimated_saving_per_month_vnd"):
        assert prepared["estimate"][key] == website[key]
    result, _ = turn(args, "Vero X, xe chị tiêu hao 2,5 lít/100km, đi 20 km/ngày, 22 ngày/tháng, sạc nhà 3500 đồng/kWh, xăng 25000 đồng/lít")
    assert result["verifier_pass"] and "chưa xác minh độc lập" in result["reply"]
    assert "snapshot" not in result["reply"]


def test_named_gasoline_vehicle_does_not_get_invented_consumption_or_guessed_daily_km():
    result, state = turn({"model_name": "Vero X", "gasoline_model_name": "Vision", "gasoline_liter_per_100km": 2,
                          "daily_distance_km": 30, "comparison_basis": "reference", "price_mode": "reference"},
                         "Vero X so với Vision có tiết kiệm hơn không?")
    assert "chưa có thông số đã xác minh" in result["reply"]
    draft = state["native_memory"]["energy_draft"]
    assert "gasoline_liter_per_100km" not in draft and "daily_distance_km" not in draft
    assert "comparison_basis" not in draft and "price_mode" not in draft


def test_other_customer_numbers_do_not_become_gasoline_consumption():
    result, state = turn({"model_name":"Vero X", "gasoline_model_name":"Vision", "gasoline_liter_per_100km":2},
                         "Chị dùng 2 pin Vero X, so với Vision thế nào?")
    assert "gasoline_liter_per_100km" not in state["native_memory"]["energy_draft"]
    assert "mức tiêu hao xe đang đi" in result["reply"]


def test_invalid_energy_input_asks_to_correct_and_does_not_talk_about_finance():
    result, _ = turn({"model_name":"Vero X", "daily_distance_km":0}, "Vero X đi 0 km/ngày")
    assert "Đầu vào so sánh năng lượng chưa hợp lệ" in result["reply"]
    assert "trả góp" not in result["reply"] and result["verifier_pass"]


def test_customer_spend_and_distance_need_no_gasoline_price_or_model_spec():
    args = {"model_name": "Vero X", "comparison_basis": "customer", "gasoline_spend_vnd": 100000,
            "gasoline_distance_km": 200, "daily_distance_km": 20, "charging_mode": "home", "electricity_vnd_kwh": 3000}
    prepared = prepare_comparison(**args)
    assert prepared["status"] == "estimate"
    assert prepared["estimate"]["gasoline_cost_per_km_vnd"] == 500
    assert prepared["estimate"]["gasoline_liters_per_month"] is None
    assert all(x["name"] != "gasoline_price_vnd_per_liter" for x in prepared["estimate"]["assumptions"])
    result, _ = turn(args, "Vero X, xe xăng tốn 100 nghìn cho 200 km, chị đi 20 km/ngày sạc nhà, điện 3000 đồng/kWh")
    assert result["verifier_pass"] and "100.000 đồng cho 200 km" in result["reply"]


@pytest.mark.parametrize("price,gas_usage,outcome", [(100000,0.1,"cao hơn"),(3000,2,"thấp hơn")])
def test_comparison_can_be_more_expensive_or_cheaper(price, gas_usage, outcome):
    data = prepare_comparison(model_name="Vero X", comparison_basis="customer", km_per_month=600,
        charging_mode="home", gasoline_liter_per_100km=gas_usage, electricity_vnd_kwh=price, gasoline_vnd_liter=25000)
    assert data["status"] == "estimate" and outcome in data["reply"]


def test_zero_difference_is_not_described_as_savings():
    data = prepare_comparison(model_name="Vero X", comparison_basis="customer", km_per_month=600,
        charging_mode="home", gasoline_spend_vnd=597, gasoline_distance_km=10, electricity_vnd_kwh=3000)
    assert "bằng nhau" in data["reply"]


def test_two_battery_profile_never_mixes_energy_and_range():
    prepared = prepare_comparison(model_name="Vero X", configuration_id="two_batteries", comparison_basis="reference",
        price_mode="reference", km_per_month=600, charging_mode="home")
    profile = prepared["verified_context"]["energy_profile"]
    assert profile["total_energy_kwh"] == 4.8 and profile["reference_range_km"] == 262
    assert "2 pin" in prepared["reply"]


def test_unknown_ev_and_bad_configuration_ask_without_fake_calculation():
    for args, missing in (({"model_name":"unknown-vehicle"},"model_name"),
                          ({"model_name":"Vero X","configuration_id":"no-profile"},"configuration_id")):
        result=prepare_comparison(**args)
        assert result["status"] == "needs_input" and result["missing"] == missing
        assert "estimate" not in result


def test_updates_keep_other_fields_but_do_not_mix_distance_units_or_prior_vehicle_config():
    previous={"model_name":"Vero X","configuration_id":"two_batteries","daily_distance_km":20,
              "comparison_basis":"customer","gasoline_liter_per_100km":2.5,"electricity_vnd_kwh":3000}
    merged=merge_draft(previous,{"model_name":"Kyo","km_per_month":500,"comparison_basis":"reference"})
    assert "configuration_id" not in merged and "daily_distance_km" not in merged and "gasoline_liter_per_100km" not in merged
    assert merged["electricity_vnd_kwh"] == 3000 and merged["km_per_month"] == 500


def test_conflicting_daily_and_monthly_distance_is_clarified_not_silently_selected():
    data=prepare_comparison(model_name="Vero X",comparison_basis="reference",daily_distance_km=20,km_per_month=900)
    assert data["status"] == "needs_input" and data["missing"] == "distance"
    assert "chưa khớp" in data["reply"] and "estimate" not in data


def test_runtime_error_message_and_safe_reason_do_not_claim_missing_data_or_log_secret(caplog):
    result,state=run(ScriptedClient(ValueError("incomplete_model_response:length")), QUESTION)
    assert result["reply"].startswith(TECHNICAL_FAILURE)
    assert state["native_memory"]["last_error_reason"] == "incomplete_model_response:length"
    result,_=run(ScriptedClient(ValueError("private-key-should-not-appear")), QUESTION)
    assert "private-key-should-not-appear" not in caplog.text
    assert "private-key-should-not-appear" not in result["reply"]


@pytest.mark.parametrize("reason", ["length", "content_filter", None])
def test_adapter_captures_safe_incomplete_reason(monkeypatch, reason):
    import app.agent.tool_calling.model_client as adapter
    from app.config import get_settings
    async def create(**kwargs):
        return SimpleNamespace(choices=[SimpleNamespace(finish_reason=reason)])
    fake=SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    monkeypatch.setattr(adapter,"AsyncOpenAI",lambda **kwargs:fake)
    client=adapter.ModelClient(get_settings())
    with pytest.raises(ValueError,match="incomplete_model_response:"+(reason or "unknown")):
        asyncio.run(client.complete([],[],timeout=1))
