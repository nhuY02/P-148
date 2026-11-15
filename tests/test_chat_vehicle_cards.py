"""Cards are a presentation choice, not a side effect of factual lookup."""
from app.agent.tool_calling.compatibility import presentation
from app.agent.tool_calling.finance import prepare_options
from app.agent.tool_calling.registry import build_registry
from app.nlu.schema import ConversationState
from tests.test_native_tool_calling import ScriptedClient, answer, run, tool


def lookup(show=False):
    return {"tool_name": "get_vehicle", "arguments": {"model": "Flazz", "show_vehicle_cards": show},
            "result": {"status": "ok", "data": build_registry()["get_vehicle"].handler(model="Flazz")}}


def test_followup_lookup_retains_model_context_and_sources_without_a_card():
    models, cards, sources = presentation([lookup()])
    assert models == ["Flazz"] and sources
    assert cards == []


def test_explicit_model_display_can_follow_an_internal_lookup_without_duplicates():
    models, cards, sources = presentation([lookup(), lookup(True), lookup(True)])
    assert models == ["Flazz"] and sources
    assert [card["vehicle_id"] for card in cards] == ["vinfast-flazz"]


def test_finance_tool_suppresses_even_an_explicit_vehicle_card():
    finance = {"tool_name": "prepare_finance_options", "result": {"status": "ok", "data": prepare_options(model_name="Flazz")}}
    models, cards, sources = presentation([lookup(True), finance])
    assert models == ["Flazz"] and sources
    assert not cards


def test_assisted_followup_cannot_repeat_cards_even_without_a_finance_tool():
    old = ConversationState(session_id="assisted-cards", native_memory={"finance_mode": "assisted"})
    result, state = run(ScriptedClient(answer(None, tool("get_vehicle", {"model": "Flazz", "show_vehicle_cards": True})),
                                      answer("Chị cho em xin họ tên nhé?")), "Tiếp tục lập yêu cầu", old)
    assert not result["recommendations"]
    assert result["sources"] and state["last_models"] == ["Flazz"]


def test_general_comparison_can_show_cards_but_a_fact_comparison_does_not():
    for show in (False, True):
        result, _ = run(ScriptedClient(answer(None, tool("compare_vehicles", {
            "models": ["Amio", "Flazz"], "show_vehicle_cards": show})), answer("Đã đối chiếu thông tin hai mẫu.")))
        assert bool(result["recommendations"]) is show
        assert result["sources"]


def test_discovery_still_returns_cards():
    result, _ = run(ScriptedClient(answer(None, tool("get_cheapest_vehicles", {})), answer("Đây là các mẫu có giá thấp.")))
    assert result["recommendations"] and result["sources"]
