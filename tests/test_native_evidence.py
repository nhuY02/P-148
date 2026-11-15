import pytest

from app.agent.tool_calling.evidence import TurnEvidence
from app.nlu.schema import ConversationState
from app.tools.catalog import search_vehicles
from tests.test_native_tool_calling import ScriptedClient, answer, run, tool


def evidence(message="có xe màu đỏ tầm 30 củ không?", data=None, history=None):
    old = ConversationState(session_id="evidence-test", history=history or [])
    invocation = {"arguments": {"budget_million": 30}, "result": {
        "status": "success", "data": data if data is not None else search_vehicles(color="đỏ", budget_million=30)}}
    return TurnEvidence.collect(old, message, [invocation])


@pytest.mark.parametrize("unit", ["triệu", "củ", "tr"])
def test_user_budget_is_allowed_only_in_customer_criterion(unit):
    facts = evidence()
    assert facts.check(f"Với **ngân sách khoảng 30 {unit}**, bạn có thể cân nhắc các mẫu sau.")[0]
    assert not facts.check(f"Feliz II có giá 30 {unit}.")[0]
    assert not facts.check(f"Ngân sách 30 {unit}, Feliz II có giá 30 {unit}.")[0]


def test_different_budget_and_model_invented_arguments_are_not_evidence():
    assert not evidence().check("Ngân sách 31 triệu.")[0]
    assert not evidence(message="Tìm xe màu đỏ").check("Ngân sách 30 triệu.")[0]
    assert not evidence().check("Giá xe là 30.000.000 VND.")[0]


def test_customer_numbers_without_product_sources_do_not_become_product_facts():
    facts = evidence(data={"inputs": {"budget_million": 30}, "requested_budget_vnd": 30_000_000})
    assert facts.check("Ngân sách của bạn là 30 triệu.")[0]
    assert not facts.check("Xe giá 30 triệu.")[0]
    assert not facts.check("Xe giá 30.000.000 VND.")[0]


def test_latest_user_criteria_and_daily_distance_are_scoped():
    facts = evidence("Ngân sách 30 triệu, đi 15 km/ngày", history=[
        {"role": "user", "content": "Ngân sách 20 triệu"},
        {"role": "assistant", "content": "Ngân sách 999 triệu"}])
    assert facts.check("Ngân sách 30 triệu, quãng đường 15 km/ngày.")[0]
    assert facts.check("Với tiêu chí học sinh, ngân sách khoảng 30 triệu và đi 15 km/ngày.")[0]
    assert not facts.check("Ngân sách 30 triệu và xe có tầm chạy 15 km/ngày.")[0]
    assert not facts.check("Ngân sách 20 triệu.")[0]
    assert not facts.check("Xe đi được 15 km.")[0]
    assert not facts.check("Giá xe là 999 triệu.")[0]


def test_currency_conversion_still_does_not_authorize_product_price():
    facts = evidence()
    assert facts.check("Ngân sách 30.000.000 đồng.")[0]
    assert not facts.check("Giá xe 30.000.000 đồng.")[0]


def test_native_budget_round_trip_needs_no_repair(monkeypatch):
    from app.config import get_settings

    monkeypatch.setattr(get_settings(), "executor_input_cost_per_million", None)
    monkeypatch.setattr(get_settings(), "executor_output_cost_per_million", None)
    client = ScriptedClient(answer(None, tool("search_vehicles", {
        "budget_million": 30, "color": "đỏ", "budget_mode": "near"})),
        answer("Với ngân sách khoảng **30 triệu**, bạn có thể xem Feliz II giá **28,7 triệu đồng**."))
    result, _ = run(client, "Có mẫu xe nào màu đỏ, tầm 30 củ không?")
    assert result["stop_reason"] == "completed"
    assert result["retry_count"] == 0 and result["verifier_pass"]


def test_failed_draft_keeps_verified_product_list(monkeypatch):
    from app.config import get_settings

    monkeypatch.setattr(get_settings(), "llm_max_retries", 1)
    client = ScriptedClient(answer(None, tool("search_vehicles", {"budget_million": 30, "color": "đỏ"})),
                            answer("Giá xe là 987654321 VND."), answer("Giá xe là 987654321 VND."))
    result, _ = run(client, "Tìm xe màu đỏ tầm 30 triệu")
    assert result["stop_reason"] == "partial_verified" and result["verifier_pass"]
    assert "Feliz II" in result["reply"] and "987654321" not in result["reply"]
    assert "Tiêu chí khách" in client.requests[-1][0][-1]["content"]


def test_near_budget_orders_color_matches_by_price_distance():
    result = search_vehicles(color="đỏ", budget_million=30, budget_mode="near")
    prices = [v["price_vnd"] for v in result["vehicles"]]
    assert prices == sorted(prices, reverse=True)
    assert all(p <= 30_000_000 for p in prices)
    assert result["vehicles"][0]["name"] == "Feliz II"
