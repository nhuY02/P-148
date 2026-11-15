"""Shared identity rules across catalog, facts, finance and typed repositories."""
import json

import pytest

from app.agent.tool_calling.finance import prepare_options
from app.agent.tool_calling.vehicle_facts import lookup
from app.nlu.schema import ToolStatus
from app.repositories.catalog import CatalogRepository
from app.tools import catalog
from app.tools.read_only import ReadOnlyTools
from app.vehicle_names import resolve_vehicle


ROWS = catalog.catalog()


@pytest.mark.parametrize("row", ROWS, ids=lambda row: row["name"])
def test_all_catalog_models_resolve_consistently_across_tools(row):
    repository = CatalogRepository()
    for query in (row["name"], row["name"].upper(), "VinFast " + row["name"],
                  "  vInFaSt\t" + row["name"].replace(" ", "  ") + "\n", row["vehicle_id"].upper()):
        legacy = catalog.get_vehicle(query)
        typed = repository.get_vehicle(query)
        facts = lookup(query, ["price"])
        finance = prepare_options(model_name=query)
        assert legacy["status"] == typed.status.value.replace("success", "ok") == facts["status"] == finance["status"] == "ok"
        assert legacy["source"]["id"] == typed.data.vehicle_id == facts["vehicle_id"] == finance["finance_draft"]["vehicle_id"] == row["vehicle_id"]
        assert catalog.value(facts["facts"]["price"]) == legacy["vehicle"]["price_vnd"]


def write_repository(tmp_path, rows):
    path = tmp_path / "vehicles.json"
    path.write_text(json.dumps({"vehicles": rows}), encoding="utf-8")
    return CatalogRepository(vehicles_path=path)


def test_new_models_and_aliases_are_used_from_data_without_code_changes(tmp_path, monkeypatch):
    rows = [
        {"vehicle_id": "vinfast-test-new", "name": "Future Example", "status": "active", "aliases": ["Mẫu tương lai", "Example F"]},
        {"vehicle_id": "vinfast-test-new-s", "name": "Future Example S", "status": "active", "aliases": ["Example FS"]},
    ]
    monkeypatch.setattr(catalog, "catalog", lambda: rows)
    repository = write_repository(tmp_path, rows)
    for query in ("Future Example", "VinFast Future Example", "mau tuong lai", "VinFast  Example F"):
        assert catalog.match(query)[0]["vehicle_id"] == "vinfast-test-new"
        assert repository.get_vehicle(query).data.vehicle_id == "vinfast-test-new"
    assert repository.get_vehicle("Example FS").data.vehicle_id == "vinfast-test-new-s"
    # Changes in the data are reflected on the next lookup; no alias cache to invalidate.
    rows[0]["aliases"].append("New approved alias")
    assert catalog.match("New approved alias")[0]["vehicle_id"] == "vinfast-test-new"


def test_canonical_name_wins_over_overlapping_variants_and_aliases():
    rows = [{"vehicle_id": "base", "name": "Example"},
            {"vehicle_id": "s", "name": "Example S", "aliases": ["Example"]},
            {"vehicle_id": "s2", "name": "Example S2", "aliases": ["Example"]}]
    assert resolve_vehicle("VinFast Example", rows)[0]["vehicle_id"] == "base"
    assert resolve_vehicle("VinFast Example S", rows)[0]["vehicle_id"] == "s"
    assert resolve_vehicle("Example S2", rows)[0]["vehicle_id"] == "s2"


def test_colliding_aliases_require_confirmation(tmp_path, monkeypatch):
    rows = [{"vehicle_id": "one", "name": "First", "aliases": ["Shared alias"]},
            {"vehicle_id": "two", "name": "Second", "aliases": ["Shared alias"]}]
    monkeypatch.setattr(catalog, "catalog", lambda: rows)
    assert catalog.match("shared ALIAS") == (None, ["First", "Second"])
    result = write_repository(tmp_path, rows).get_vehicle("VinFast Shared alias")
    assert result.status == ToolStatus.ambiguous and result.data is None
    assert result.inputs["candidates"] == ["First", "Second"]


def test_single_typo_suggestion_is_never_selected_even_in_finance(tmp_path, monkeypatch):
    rows = [{"vehicle_id": "test-id", "name": "Unique Example"}]
    monkeypatch.setattr(catalog, "catalog", lambda: rows)
    query = "Unique Exampel"
    assert catalog.match(query) == (None, ["Unique Example"])
    assert catalog.get_vehicle(query)["status"] == "ambiguous"
    assert prepare_options(model_name=query)["status"] == "ambiguous"
    repository = write_repository(tmp_path, rows)
    result = repository.get_vehicle(query)
    assert result.status == ToolStatus.ambiguous and result.data is None
    assert ReadOnlyTools(repository).get_vehicle({"query": query}).status == ToolStatus.ambiguous


def test_blank_brand_only_and_unrelated_names_do_not_select_a_model():
    for query in ("", "  ", "VinFast", "VINFAST\t", "zzzzzzzzzzzzzz"):
        assert catalog.match(query) == (None, [])


def test_comparison_uses_the_same_normalization_and_keeps_ambiguous_names():
    result = catalog.compare_vehicles(["  VINFAST  Amio ", "VinFast  Amio  S2"])
    assert [row["name"] for row in result["vehicles"]] == ["Amio", "Amio S2"]
    ambiguous = catalog.compare_vehicles(["Amio", "Amoi"])
    assert ambiguous["ambiguous"] and len(ambiguous["vehicles"]) == 1
