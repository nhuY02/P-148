from pydantic import ValidationError

from app.nlu.schema import ToolStatus
from app.tools.read_only import (
    CompareVehiclesInput,
    ReadOnlyTools,
    SearchVehiclesInput,
    ShowroomQueryInput,
    VehicleQueryInput,
)
from app.tools import catalog as legacy_catalog_tools


def test_search_is_bounded_and_returns_typed_data_with_provenance():
    tools = ReadOnlyTools()
    result = tools.search_vehicles(SearchVehiclesInput(budget_million=20, limit=1))

    assert result.status is ToolStatus.success
    assert len(result.data) == 1
    assert result.data[0].price_vnd <= 20_000_000
    assert result.sources[0].file == "data_v4/structured/vehicles.json"
    assert result.sources[0].record_id == result.data[0].vehicle_id


def test_empty_unknown_and_ambiguous_vehicle_queries_are_not_guessed():
    tools = ReadOnlyTools()

    assert tools.get_vehicle({"query": "   "}).status is ToolStatus.error
    assert tools.get_vehicle(VehicleQueryInput(query="model khong co")).status is ToolStatus.not_found
    ambiguous = tools.get_vehicle(VehicleQueryInput(query="Evo Grand L"))
    assert ambiguous.status is ToolStatus.ambiguous
    assert set(ambiguous.inputs["candidates"]) == {"Evo Grand Limited", "Evo Grand Lite"}
    fuzzy = tools.get_vehicle(VehicleQueryInput(query="Evo Grand Limitted"))
    assert fuzzy.status is ToolStatus.ambiguous
    assert "Evo Grand Limited" in fuzzy.inputs["candidates"]

    comparison = tools.compare_vehicles(CompareVehiclesInput(models=["Evo", "Evo Grand L"]))
    assert comparison.status is ToolStatus.ambiguous
    assert comparison.data is None

    # The current graph still consumes the dictionary adapter; it must obey
    # the same no-first-match rule until all consumers use the typed contract.
    legacy = legacy_catalog_tools.get_vehicle("Evo Grand L")
    assert legacy["status"] == "ambiguous"
    assert set(legacy["suggestions"]) == {"Evo Grand Limited", "Evo Grand Lite"}
    assert legacy_catalog_tools.compare_vehicles(["Evo", "Evo Grand L"])["ambiguous"]


def test_search_limit_and_pydantic_input_bounds():
    tools = ReadOnlyTools()
    assert len(tools.search_vehicles({"limit": 2}).data) <= 2
    try:
        SearchVehiclesInput(limit=11)
    except ValidationError:
        pass
    else:
        raise AssertionError("limit above 10 must be rejected")
    assert tools.search_vehicles({"limit": 0}).status is ToolStatus.error


def test_policy_tools_are_typed_and_include_sources():
    tools = ReadOnlyTools()
    battery = tools.get_battery_policy()
    warranty = tools.get_warranty_policy()

    assert battery.status is ToolStatus.success
    assert {row.policy_type for row in battery.data} == {"battery_rental", "battery_swap"}
    assert warranty.status is ToolStatus.success
    assert all(row.source_refs[0].file == "data_v4/policies/policies.json" for row in warranty.data)


def test_missing_process_and_dealer_data_fail_closed_without_fabrication():
    tools = ReadOnlyTools()
    payment = tools.get_payment_process_info()
    showroom = tools.find_showrooms(ShowroomQueryInput(location="Hà Nội"))

    assert payment.status is ToolStatus.unavailable
    assert showroom.status is ToolStatus.success
    assert showroom.data.locations == []
    assert showroom.data.directory_url == "https://vinfastauto.com/vn_vi/he-thong-showroom-dai-ly"
    assert showroom.data.reason == "local_showroom_data_unavailable"
