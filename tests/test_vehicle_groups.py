"""Complete group discovery, batched evidence and configuration-safe rendering."""
import json
from copy import deepcopy
from dataclasses import replace

import pytest

from app.agent.tool_calling.registry import build_registry
from app.agent.tool_calling.vehicle_groups import lookup_group, render_group
from app.nlu.schema import ConversationState
from app.tools import catalog
from tests.test_native_tool_calling import ScriptedClient, answer, run, tool


def planned(group="Evo", fields=None):
    return answer(json.dumps({"decision": "in_scope", "group_request": {
        "group": group, "fields": fields or ["price", "range"]}}))


@pytest.mark.parametrize("group", sorted({row["name"].split()[0] for row in catalog.catalog() if row.get("status") == "active"}))
def test_each_group_includes_every_active_variant_in_one_read(group):
    expected = [row for row in catalog.catalog() if row.get("status") == "active" and
                (row["name"] == group or row["name"].startswith(group + " "))]
    client = ScriptedClient(scope_response=planned("  VINFAST  " + group))
    result, state = run(client, group + " có những dòng nào?")
    assert result["stop_reason"] == "vehicle_group" and result["verifier_pass"]
    assert result["model_calls"] == result["tool_steps"] == 1 and not client.requests
    assert result["used_tools"] == ["list_vehicle_models"]
    assert state["last_models"] == [row["name"] for row in expected]
    assert [card["vehicle_id"] for card in result["recommendations"]] == [row["vehicle_id"] for row in expected]
    assert all(row["name"] + " —" in result["answer_text"] for row in expected)


def test_evo_lite_neo_has_its_own_sourced_price_and_range():
    data = lookup_group("Evo", ["price", "range"])
    assert data["model_count"] == 7
    neo = next(row for row in data["vehicles"] if row["name"] == "Evo Lite Neo")
    assert catalog.value(neo["facts"]["price"]) == 14_400_000
    assert catalog.value(neo["facts"]["range"]) == 78
    reply = render_group(data)
    assert "14,400,000 VND" in reply and "78 km" in reply
    assert "chưa tra cứu" not in reply


def test_missing_range_is_not_borrowed_from_another_configuration():
    data = lookup_group("Evo Lite", ["price", "range"])
    lite = next(row for row in data["vehicles"] if row["name"] == "Evo Lite")
    assert lite["configuration"] == "one_battery" and lite["facts"]["range"] is None
    reply = render_group(data)
    assert "chưa có dữ liệu xác minh cho cấu hình" in reply
    assert "165 km" not in reply and "18,900,000 VND" in reply


def test_all_models_and_nested_prefix_are_not_limited_to_representatives():
    assert lookup_group(None, ["price"])["model_count"] == len([r for r in catalog.catalog() if r.get("status") == "active"])
    expected = {r["name"] for r in catalog.catalog() if r["name"].startswith("Evo Grand")}
    assert {r["name"] for r in lookup_group("Evo Grand", ["price"])["vehicles"]} == expected
    overview = catalog.get_catalog_overview()
    assert set(overview["model_groups"]["evo"]) == {r["name"] for r in lookup_group("Evo", ["price"])["vehicles"]}


def test_all_models_fit_the_batch_and_keep_every_sourced_card():
    expected = [row["vehicle_id"] for row in catalog.catalog() if row.get("status") == "active"]
    result, _ = run(ScriptedClient(scope_response=planned(None)), "Bên mình có những mẫu xe nào?")
    assert result["verifier_pass"] and result["stop_reason"] == "vehicle_group"
    assert [card["vehicle_id"] for card in result["recommendations"]] == expected
    assert result["tool_steps"] == 1


def test_other_product_category_cannot_authorize_group_lookup():
    raw = json.loads(planned()["content"])
    raw["product_category"] = "other"
    result, _ = run(ScriptedClient(scope_response=answer(json.dumps(raw))))
    assert result["stop_reason"] == "out_of_scope" and result["tool_steps"] == 0


def test_new_group_and_variants_follow_data_not_hardcoded_names(monkeypatch):
    template = catalog.catalog()[0]
    rows = []
    for i, (name, status) in enumerate((("Future", "active"), ("Future Max", "active"), ("Future X", "inactive"), ("FutureOther", "active"))):
        row = deepcopy(template)
        row.update(name=name, vehicle_id=f"future-{i}", status=status)
        rows.append(row)
    monkeypatch.setattr(catalog, "catalog", lambda: rows)
    assert [r["name"] for r in lookup_group("Future", ["price"])["vehicles"]] == ["Future", "Future Max"]
    assert catalog.get_catalog_overview()["model_groups"]["future"] == ["Future", "Future Max"]


def test_unknown_or_misspelled_group_asks_instead_of_fuzzy_selecting():
    result, _ = run(ScriptedClient(scope_response=planned("Evvo")), "Evvo có những dòng nào?")
    assert result["clarify"] and not result["recommendations"]
    assert "Chị muốn hỏi" in result["reply"]


def test_group_read_failure_is_technical_not_a_partial_inventory():
    registry = build_registry()
    def broken(**kwargs):
        raise OSError("synthetic read failure")
    registry["list_vehicle_models"] = replace(registry["list_vehicle_models"], handler=broken)
    result, _ = run(ScriptedClient(scope_response=planned()), registry=registry)
    assert not result["verifier_pass"] and result["tool_steps"] == 2
    assert not result["recommendations"] and "lỗi kỹ thuật" in result["reply"]


def test_group_listing_clears_single_model_context_but_keeps_finance_draft():
    old = ConversationState(session_id="groups", last_models=["Amio"], native_memory={
        "fact_context": {"model": "Amio", "configuration": "one_battery"},
        "finance_draft": {"model_name": "Amio", "down_payment_vnd": 5_000_000}})
    result, state = run(ScriptedClient(scope_response=planned()), old=old)
    assert result["verifier_pass"] and "fact_context" not in state["native_memory"]
    assert state["native_memory"]["finance_draft"] == old.native_memory["finance_draft"]


def test_fallback_tool_selection_also_uses_the_complete_renderer():
    client = ScriptedClient(answer(None, tool("list_vehicle_models", {"group": "Evo", "fields": ["price", "range"]})))
    result, _ = run(client)
    assert result["stop_reason"] == "vehicle_group" and len(result["recommendations"]) == 7
    assert len(client.requests) == 1
