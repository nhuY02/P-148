"""Only present sourced candidate cards explicitly named in the final answer."""
import pytest

from app.agent.tool_calling.compatibility import mentioned_vehicle_ids, presentation
from app.tools import catalog
from tests.test_native_tool_calling import ScriptedClient, answer, run, tool


def vehicle_id(name):
    return next(row["vehicle_id"] for row in catalog.catalog() if row["name"] == name)


@pytest.mark.parametrize("text,names", [
    ("VinFast Amio và Amio S đồng hạng rẻ nhất.", ["Amio", "Amio S"]),
    ("VinFast Amio S2", ["Amio S2"]),
    ("**VINFAST AMIO S**", ["Amio S"]),
    ("Amio S2, Amio S và Amio", ["Amio", "Amio S", "Amio S2"]),
    ("AmioSuper và Amio S200", []),
    ("Chị muốn tìm xe để đi học hay đi làm?", []),
])
def test_complete_names_do_not_select_shorter_models(text, names):
    assert mentioned_vehicle_ids(text) == {vehicle_id(name) for name in names}


def test_cheapest_answer_displays_only_the_two_named_ties():
    result, state = run(ScriptedClient(answer(None, tool("get_cheapest_vehicles", {})),
        answer("Theo giá tham khảo, VinFast Amio và Amio S đồng hạng rẻ nhất ở mức 11,6 triệu đồng.")),
        "Chiếc nào rẻ nhất bên mình?")
    assert result["verifier_pass"]
    assert {card["vehicle_id"] for card in result["recommendations"]} == {vehicle_id("Amio"), vehicle_id("Amio S")}
    assert state["last_models"] == ["Amio", "Amio S"]
    assert result["sources"]  # Keep lookup evidence, independently of displayed cards.


def test_explicit_five_model_list_keeps_all_five_cards():
    rows = catalog.get_cheapest_vehicles()["vehicles"]
    reply = "Các mẫu có giá thấp: " + ", ".join(row["name"] for row in rows) + "."
    result, state = run(ScriptedClient(answer(None, tool("get_cheapest_vehicles", {})), answer(reply)),
                        "Gợi ý năm mẫu giá thấp")
    assert result["verifier_pass"]
    assert [card["vehicle_id"] for card in result["recommendations"]] == [row["vehicle_id"] for row in rows]
    assert state["last_models"] == [row["name"] for row in rows]


def test_naming_a_vehicle_without_lookup_never_creates_its_card():
    data = catalog.get_cheapest_vehicles(limit=1)
    invocations = [{"tool_name": "get_cheapest_vehicles", "result": {"status": "ok", "data": data}}]
    _, cards, _ = presentation(invocations, answer_text="VinFast Amio S2")
    assert cards == []  # Also do not confuse Amio S2 with the available Amio candidate.


def test_clarification_does_not_dump_lookup_candidates():
    result, _ = run(ScriptedClient(answer(None, tool("get_cheapest_vehicles", {})),
        answer("Chị muốn xem một mẫu hay so sánh vài mẫu giá thấp?")))
    assert not result["recommendations"]


def test_general_search_only_displays_named_recommendations():
    result, state = run(ScriptedClient(answer(None, tool("search_vehicles", {})),
        answer("Chị có thể tham khảo Amio S2.")), "Tư vấn cho chị một mẫu xe")
    assert result["verifier_pass"]
    assert [card["vehicle_id"] for card in result["recommendations"]] == [vehicle_id("Amio S2")]
    assert state["last_models"] == ["Amio S2"]


def test_existing_fact_followups_stay_text_only():
    row = catalog.get_vehicle("Amio")
    invocations = [{"tool_name": "get_vehicle", "arguments": {}, "result": {"status": "ok", "data": row}}]
    models, cards, sources = presentation(invocations, answer_text="Amio")
    assert models == ["Amio"] and sources and not cards
