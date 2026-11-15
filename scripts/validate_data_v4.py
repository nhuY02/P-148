#!/usr/bin/env python3
"""Offline semantic/schema validation for the canonical Data v4 bundle."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data_v4"
REQUIRED_CHUNK_FIELDS = {
    "chunk_id", "document_id", "vehicle_id", "topic", "applicability",
    "configuration_id", "requires_capability", "evidence_level", "source_ids",
    "effective_from", "effective_to", "dynamic", "language", "text",
}
VALID_FEATURE_STATUSES = {"supported", "not_supported", "optional", "unknown", "config_specific"}


def walk(value: Any):
    if isinstance(value, dict):
        for key, item in value.items():
            yield key, item
            yield from walk(item)
    elif isinstance(value, list):
        for item in value:
            yield from walk(item)


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []
    vehicles_payload = json.loads((DATA / "structured" / "vehicles.json").read_text(encoding="utf-8"))
    policies_payload = json.loads((DATA / "policies" / "policies.json").read_text(encoding="utf-8"))
    registry_payload = json.loads((DATA / "sources" / "source_registry.json").read_text(encoding="utf-8"))
    conflicts_payload = json.loads((DATA / "reports" / "conflict_resolution.json").read_text(encoding="utf-8"))
    vehicles = vehicles_payload.get("vehicles", [])
    policies = policies_payload.get("policies", [])
    sources = {item.get("source_id") for item in registry_payload.get("sources", [])}
    ids = [item.get("vehicle_id") for item in vehicles]
    if len(vehicles) != 10 or len(set(ids)) != 10:
        errors.append("Data v4 must contain exactly 10 unique vehicle_id values")
    configuration_ids: set[tuple[str, str]] = set()
    unknown_count = 0
    for vehicle in vehicles:
        vehicle_id = vehicle.get("vehicle_id")
        configs = vehicle.get("configurations", [])
        for config in configs:
            key = (vehicle_id, config.get("config_id"))
            if key in configuration_ids:
                errors.append(f"duplicate configuration: {key}")
            configuration_ids.add(key)
        for row in vehicle.get("ranges", []):
            if (vehicle_id, row.get("config_id")) not in configuration_ids:
                errors.append(f"range references missing configuration: {vehicle_id}/{row.get('config_id')}")
        for key, value in walk(vehicle):
            if value is None or (key == "status" and value == "unknown"):
                unknown_count += 1
            if key == "status" and isinstance(value, str) and value not in VALID_FEATURE_STATUSES | {"active"}:
                # Non-feature statuses are allowed, but flag unexpected enum-like values for review.
                if key in vehicle.get("features", {}):
                    warnings.append(f"unreviewed status {value!r} in {vehicle_id}")
    policy_ids = [item.get("policy_id") for item in policies]
    if len(policy_ids) != len(set(policy_ids)):
        errors.append("duplicate policy_id")
    for policy in policies:
        missing = set(policy.get("source_refs", [])) - sources
        if missing:
            errors.append(f"policy {policy.get('policy_id')} has unknown sources: {sorted(missing)}")
    conflicts = conflicts_payload.get("conflicts", [])
    if len(conflicts) != 7 or any(item.get("status") != "resolved" for item in conflicts):
        errors.append("the seven recorded conflict decisions must remain resolved")

    chunks = [json.loads(line) for line in (DATA / "rag" / "processed" / "rag_chunks.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    chunk_ids: set[str] = set()
    for index, chunk in enumerate(chunks, start=1):
        missing = REQUIRED_CHUNK_FIELDS - chunk.keys()
        if missing:
            errors.append(f"chunk line {index} missing fields: {sorted(missing)}")
        if chunk.get("chunk_id") in chunk_ids:
            errors.append(f"duplicate chunk_id: {chunk.get('chunk_id')}")
        chunk_ids.add(chunk.get("chunk_id"))
        if chunk.get("language") != "vi":
            errors.append(f"chunk {chunk.get('chunk_id')} is not language=vi")
        if not chunk.get("source_ids") or set(chunk["source_ids"]) - sources:
            errors.append(f"chunk {chunk.get('chunk_id')} has invalid source_ids")
        if "SOURCE FACT" in chunk.get("text", "") or "ADVISORY / USAGE GUIDANCE" in chunk.get("text", ""):
            errors.append(f"chunk {chunk.get('chunk_id')} retains English runtime headings")
        vehicle_id = chunk.get("vehicle_id")
        if vehicle_id is not None and vehicle_id not in ids:
            errors.append(f"chunk {chunk.get('chunk_id')} references unknown vehicle_id")
        config_id = chunk.get("configuration_id")
        if config_id is not None and (vehicle_id, config_id) not in configuration_ids:
            errors.append(f"chunk {chunk.get('chunk_id')} references unknown configuration_id")

    documents = list((DATA / "rag" / "documents").rglob("*.md"))
    required_common = {
        "battery_safety.md", "charging_safety.md", "water_and_flood_usage.md",
        "battery_storage.md", "fire_and_overheating_response.md", "common_misconceptions.md",
    }
    existing_common = {path.name for path in (DATA / "rag" / "documents" / "common").glob("*.md")}
    if not required_common.issubset(existing_common):
        errors.append(f"missing common safety documents: {sorted(required_common - existing_common)}")
    report = {
        "status": "PASS" if not errors else "FAIL",
        "validated_at": "2026-10-04",
        "counts": {
            "vehicles": len(vehicles),
            "configurations": len(configuration_ids),
            "policies": len(policies),
            "rag_documents": len(documents),
            "rag_chunks": len(chunks),
            "unknown_or_null_values_preserved": unknown_count,
            "resolved_conflicts": len(conflicts),
        },
        "errors": errors,
        "warnings": warnings,
    }
    (DATA / "reports" / "data_v4_validation_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
