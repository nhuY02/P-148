"""Read-only adapters from canonical Data V4 files to REQ-01 contracts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError
from app.vehicle_names import resolve_vehicle

from app.nlu.schema import (
    PolicyRecord,
    SourceRef,
    SourcedValue,
    ToolError,
    ToolErrorCode,
    ToolResult,
    ToolStatus,
    VehicleRecord,
)

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
VEHICLES_FILE = Path("data_v4/structured/vehicles.json")
POLICIES_FILE = Path("data_v4/policies/policies.json")


def _unit(field_path: str) -> str | None:
    leaf = field_path.rsplit(".", 1)[-1]
    if leaf.endswith("_vnd") or leaf == "amount_vnd":
        return "VND"
    if leaf.endswith("_km"):
        return "km"
    if leaf.endswith("_kwh"):
        return "kWh"
    if leaf.endswith("_w"):
        return "W"
    if leaf.endswith("_hours"):
        return "hour"
    if leaf.endswith("_years"):
        return "year"
    return None


def _fact_path(parts: tuple[str, ...]) -> str:
    return ".".join(parts)


def _add_sourced_facts(
    facts: dict[str, SourcedValue[Any]],
    value: Any,
    *,
    file: str,
    record_id: str,
    parts: tuple[str, ...],
) -> None:
    """Flatten leaves while keeping the value's exact field path and record ID."""
    if isinstance(value, dict):
        if "value" in value:
            field_path = _fact_path(parts)
            facts[field_path] = SourcedValue(
                value=value["value"],
                source=SourceRef(file=file, record_id=record_id, field=field_path),
                unit=_unit(field_path),
            )
            return
        for key, child in value.items():
            if key == "provenance":
                continue
            _add_sourced_facts(facts, child, file=file, record_id=record_id, parts=(*parts, key))
        return
    if isinstance(value, list):
        if not value:
            field_path = _fact_path(parts)
            facts[field_path] = SourcedValue(
                value=[], source=SourceRef(file=file, record_id=record_id, field=field_path)
            )
            return
        for index, child in enumerate(value):
            _add_sourced_facts(facts, child, file=file, record_id=record_id, parts=(*parts, str(index)))
        return
    field_path = _fact_path(parts)
    facts[field_path] = SourcedValue(
        value=value,
        source=SourceRef(file=file, record_id=record_id, field=field_path),
        unit=_unit(field_path),
    )


class CatalogRepository:
    """Loads only local canonical JSON files; it never calls a model or network."""

    def __init__(
        self,
        vehicles_path: str | Path | None = None,
        policies_path: str | Path | None = None,
        *,
        root: str | Path = REPOSITORY_ROOT,
    ) -> None:
        self.root = Path(root)
        self.vehicles_path = Path(vehicles_path) if vehicles_path else self.root / VEHICLES_FILE
        self.policies_path = Path(policies_path) if policies_path else self.root / POLICIES_FILE

    def _relative_path(self, path: Path) -> str:
        try:
            return path.resolve().relative_to(self.root.resolve()).as_posix()
        except ValueError:
            # Test fixtures outside the repo still get a useful stable source name.
            return path.name

    def _read_records(self, path: Path, collection: str) -> tuple[list[dict[str, Any]] | None, ToolError | None]:
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError) as exc:
            return None, ToolError(
                code=ToolErrorCode.unavailable,
                message=f"Unable to read data file {path.name}: {type(exc).__name__}",
                retryable=False,
            )
        except json.JSONDecodeError as exc:
            return None, ToolError(
                code=ToolErrorCode.schema_invalid,
                message=f"Invalid JSON in {path.name} at line {exc.lineno}",
            )
        if not isinstance(raw, dict) or not isinstance(raw.get(collection), list):
            return None, ToolError(
                code=ToolErrorCode.schema_invalid,
                message=f"{path.name} must contain a '{collection}' array",
            )
        records = raw[collection]
        if any(not isinstance(record, dict) for record in records):
            return None, ToolError(
                code=ToolErrorCode.schema_invalid,
                message=f"Every item in {path.name}:{collection} must be an object",
            )
        return records, None

    def _vehicles(self) -> tuple[list[VehicleRecord] | None, ToolError | None]:
        rows, error = self._read_records(self.vehicles_path, "vehicles")
        if error:
            return None, error
        assert rows is not None
        output: list[VehicleRecord] = []
        seen_ids: set[str] = set()
        file = self._relative_path(self.vehicles_path)
        try:
            for row in rows:
                vehicle_id = row.get("vehicle_id")
                if not isinstance(vehicle_id, str) or not vehicle_id.strip():
                    raise ValueError("vehicle record is missing a non-blank vehicle_id")
                if vehicle_id in seen_ids:
                    raise ValueError(f"duplicate vehicle_id: {vehicle_id}")
                seen_ids.add(vehicle_id)
                facts: dict[str, SourcedValue[Any]] = {}
                _add_sourced_facts(facts, row, file=file, record_id=vehicle_id, parts=())
                output.append(
                    VehicleRecord(
                        vehicle_id=vehicle_id,
                        name=row.get("name"),
                        status=row.get("status"),
                        facts=facts,
                    )
                )
        except (ValidationError, ValueError, TypeError) as exc:
            return None, ToolError(
                code=ToolErrorCode.schema_invalid,
                message=f"Invalid vehicle data in {file}: {str(exc)[:300]}",
            )
        return output, None

    def _policies(self) -> tuple[list[PolicyRecord] | None, ToolError | None]:
        rows, error = self._read_records(self.policies_path, "policies")
        if error:
            return None, error
        assert rows is not None
        output: list[PolicyRecord] = []
        seen_ids: set[str] = set()
        file = self._relative_path(self.policies_path)
        try:
            for row in rows:
                policy_id = row.get("policy_id")
                if not isinstance(policy_id, str) or not policy_id.strip():
                    raise ValueError("policy record is missing a non-blank policy_id")
                if policy_id in seen_ids:
                    raise ValueError(f"duplicate policy_id: {policy_id}")
                seen_ids.add(policy_id)
                facts: dict[str, SourcedValue[Any]] = {}
                # Policy source_refs are evidence IDs, not local file provenance.
                _add_sourced_facts(
                    facts,
                    {key: value for key, value in row.items() if key != "source_refs"},
                    file=file,
                    record_id=policy_id,
                    parts=(),
                )
                facts["source_refs"] = SourcedValue(
                    value=row.get("source_refs", []),
                    source=SourceRef(file=file, record_id=policy_id, field="source_refs"),
                )
                output.append(
                    PolicyRecord(
                        policy_id=policy_id,
                        policy_type=row.get("policy_type"),
                        effective_from=row.get("effective_from"),
                        effective_to=row.get("effective_to"),
                        facts=facts,
                        source_refs=[SourceRef(file=file, record_id=policy_id)],
                        evidence_source_ids=row.get("source_refs", []),
                    )
                )
        except (ValidationError, ValueError, TypeError) as exc:
            return None, ToolError(
                code=ToolErrorCode.schema_invalid,
                message=f"Invalid policy data in {file}: {str(exc)[:300]}",
            )
        return output, None

    @staticmethod
    def _error_result(error: ToolError) -> ToolResult[Any]:
        return ToolResult(status=ToolStatus.error, error=error)

    def list_vehicles(self) -> ToolResult[list[VehicleRecord]]:
        records, error = self._vehicles()
        if error:
            return self._error_result(error)
        if not records:
            return ToolResult(status=ToolStatus.not_found)
        return ToolResult(status=ToolStatus.success, data=records)

    def get_vehicle(self, query: str) -> ToolResult[VehicleRecord]:
        query = query.strip() if isinstance(query, str) else ""
        if not query:
            return self._error_result(ToolError(code=ToolErrorCode.invalid_input, message="Vehicle query is required"))
        records, error = self._vehicles()
        if error:
            return self._error_result(error)
        assert records is not None
        # Alias leaves retain their canonical JSON provenance in record.facts.
        identifiers = [{"vehicle_id": row.vehicle_id, "name": row.name,
                        "aliases": [fact.value for key, fact in row.facts.items()
                                    if key.startswith("aliases.") and key[len("aliases."):].isdigit()
                                    and isinstance(fact.value, str)]}
                       for row in records]
        matched, candidates = resolve_vehicle(query, identifiers)
        if matched is not None:
            record = next(row for row in records if row.vehicle_id == matched["vehicle_id"])
            return ToolResult(status=ToolStatus.success, data=record)
        if candidates:
            return ToolResult(
                status=ToolStatus.ambiguous,
                inputs={"query": query, "candidates": candidates},
            )
        return ToolResult(status=ToolStatus.not_found, inputs={"query": query})

    def list_policies(self, policy_type: str | None = None) -> ToolResult[list[PolicyRecord]]:
        records, error = self._policies()
        if error:
            return self._error_result(error)
        assert records is not None
        if policy_type is not None:
            policy_type = policy_type.strip()
            if not policy_type:
                return self._error_result(
                    ToolError(code=ToolErrorCode.invalid_input, message="Policy type must not be blank")
                )
            records = [record for record in records if record.policy_type == policy_type]
        if not records:
            return ToolResult(status=ToolStatus.not_found, inputs={"policy_type": policy_type})
        return ToolResult(status=ToolStatus.success, data=records)


repository = CatalogRepository()
