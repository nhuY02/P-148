"""REQ-02 repository tests: real Data V4 files plus malformed fixtures."""

import json

from app.nlu.schema import ToolErrorCode, ToolStatus
from app.repositories.catalog import CatalogRepository, POLICIES_FILE, VEHICLES_FILE


def test_repository_reads_canonical_data_v4_and_keeps_vehicle_field_provenance():
    repo = CatalogRepository()
    vehicles = repo.list_vehicles()
    policies = repo.list_policies()

    assert vehicles.status is ToolStatus.success
    assert len(vehicles.data) == 19
    assert policies.status is ToolStatus.success
    assert len(policies.data) == 5

    vehicle = repo.get_vehicle("vinfast-amio-s2")
    assert vehicle.status is ToolStatus.success
    price = vehicle.data.facts["pricing.offers.0.amount_vnd"]
    assert price.value == 12_000_000
    assert price.unit == "VND"
    assert price.source.model_dump() == {
        "file": VEHICLES_FILE.as_posix(),
        "record_id": "vinfast-amio-s2",
        "field": "pricing.offers.0.amount_vnd",
    }


def test_vehicle_name_lookup_reports_ambiguity_and_not_found_without_guessing():
    repo = CatalogRepository()
    assert repo.get_vehicle("Evo").data.vehicle_id == "vinfast-evo"

    ambiguous = repo.get_vehicle("Evo Grand L")
    assert ambiguous.status is ToolStatus.ambiguous
    assert set(ambiguous.inputs["candidates"]) == {"Evo Grand Limited", "Evo Grand Lite"}

    missing = repo.get_vehicle("model khong co")
    assert missing.status is ToolStatus.not_found
    assert missing.data is None


def test_policy_adapter_separates_local_provenance_from_evidence_source_ids():
    result = CatalogRepository().list_policies("warranty")
    assert result.status is ToolStatus.success
    assert len(result.data) == 2
    generic_policy = next(policy for policy in result.data if policy.policy_id == "warranty_lfp_2025_08_15")
    assert generic_policy.evidence_source_ids == ["vinfast_warranty_lfp_2025_08_15"]
    assert generic_policy.source_refs[0].file == POLICIES_FILE.as_posix()
    assert generic_policy.source_refs[0].record_id == generic_policy.policy_id
    assert generic_policy.facts["battery_warranty_years"].source.field == "battery_warranty_years"


def test_repository_returns_controlled_errors_for_bad_and_missing_data(tmp_path):
    vehicle_file = tmp_path / "vehicles.json"
    policy_file = tmp_path / "policies.json"
    vehicle_file.write_text("{broken", encoding="utf-8")
    policy_file.write_text(json.dumps({"policies": [{"policy_id": "P1"}]}), encoding="utf-8")

    repo = CatalogRepository(vehicle_file, policy_file, root=tmp_path)
    broken = repo.list_vehicles()
    assert broken.status is ToolStatus.error
    assert broken.error.code is ToolErrorCode.schema_invalid

    invalid_policy = repo.list_policies()
    assert invalid_policy.status is ToolStatus.error
    assert invalid_policy.error.code is ToolErrorCode.schema_invalid

    missing_repo = CatalogRepository(tmp_path / "missing.json", policy_file, root=tmp_path)
    missing = missing_repo.get_vehicle("Evo")
    assert missing.status is ToolStatus.error
    assert missing.error.code is ToolErrorCode.unavailable


def test_empty_or_invalid_queries_are_explicit_errors():
    repo = CatalogRepository()
    assert repo.get_vehicle("  ").error.code is ToolErrorCode.invalid_input
    assert repo.list_policies(" ").error.code is ToolErrorCode.invalid_input
    assert repo.list_policies("not-a-policy").status is ToolStatus.not_found
