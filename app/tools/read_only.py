"""Validated, read-only tools backed only by canonical local data."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.config import get_settings
from app.input_validation import LIMITS
from app.nlu.schema import (
    PolicyRecord,
    ToolError,
    ToolErrorCode,
    ToolResult,
    ToolStatus,
    VehicleRecord,
)
from app.repositories.catalog import CatalogRepository, repository


class _Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class SearchVehiclesInput(_Input):
    user_type: str | None = Field(
        default=None,
        min_length=1,
        max_length=40,
        description="Context only; Data V4 has no canonical user-type eligibility filter.",
    )
    budget_million: float | None = Field(default=None, ge=0, le=LIMITS["vehicle_price_max"] / 1_000_000, allow_inf_nan=False)
    daily_km: float | None = Field(default=None, ge=0, le=LIMITS["daily_km_max"], allow_inf_nan=False)
    limit: int = Field(default=3, ge=1, le=10)


class VehicleQueryInput(_Input):
    query: str = Field(min_length=1, max_length=200)


class CompareVehiclesInput(_Input):
    models: list[str] = Field(min_length=2, max_length=10)

    @field_validator("models")
    @classmethod
    def validate_models(cls, values: list[str]) -> list[str]:
        if any(not value.strip() or len(value) > 200 for value in values):
            raise ValueError("Every model query must contain 1 to 200 characters")
        if len({value.strip().casefold() for value in values}) != len(values):
            raise ValueError("Please choose different models for comparison")
        return values


class ShowroomQueryInput(_Input):
    location: str = Field(min_length=1, max_length=200)


class VehicleSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    vehicle_id: str
    name: str
    price_vnd: float | None = None
    range_km: float | None = None


class ShowroomDirectory(BaseModel):
    model_config = ConfigDict(extra="forbid")

    locations: list[dict[str, Any]] = Field(default_factory=list)
    directory_url: str
    reason: str = "local_showroom_data_unavailable"


def _fact(record: VehicleRecord, key: str) -> Any:
    item = record.facts.get(key)
    return item.value if item else None


def _price(record: VehicleRecord) -> float | None:
    offers = [
        (key, item.value)
        for key, item in record.facts.items()
        if key.startswith("pricing.offers.") and key.endswith(".amount_vnd")
    ]
    for key, value in offers:
        index = key.split(".")[2]
        if _fact(record, f"pricing.offers.{index}.price_type") == "purchase_with_battery" and isinstance(value, (int, float)):
            return float(value)
    return next((float(value) for _, value in offers if isinstance(value, (int, float))), None)


def _selected_price_fact(record: VehicleRecord):
    offers = [
        (key, item)
        for key, item in record.facts.items()
        if key.startswith("pricing.offers.") and key.endswith(".amount_vnd")
    ]
    for key, item in offers:
        index = key.split(".")[2]
        if _fact(record, f"pricing.offers.{index}.price_type") == "purchase_with_battery":
            return item
    return next((item for _, item in offers if isinstance(item.value, (int, float))), None)


def _range(record: VehicleRecord) -> float | None:
    indexed = sorted(
        (key, item.value)
        for key, item in record.facts.items()
        if key.startswith("ranges.") and key.endswith(".range_km") and isinstance(item.value, (int, float))
    )
    for key, value in indexed:
        index = key.split(".")[1]
        if _fact(record, f"ranges.{index}.config_id") == "one_battery":
            return float(value)
    return float(indexed[0][1]) if indexed else None


def _selected_range_fact(record: VehicleRecord):
    indexed = sorted(
        (key, item)
        for key, item in record.facts.items()
        if key.startswith("ranges.") and key.endswith(".range_km") and isinstance(item.value, (int, float))
    )
    for key, item in indexed:
        index = key.split(".")[1]
        if _fact(record, f"ranges.{index}.config_id") == "one_battery":
            return item
    return indexed[0][1] if indexed else None


def _invalid(message: str) -> ToolResult[Any]:
    return ToolResult(
        status=ToolStatus.error,
        error=ToolError(code=ToolErrorCode.invalid_input, message=message),
    )


class ReadOnlyTools:
    """Pydantic input/output boundary for local vehicle and policy lookups."""

    def __init__(self, data: CatalogRepository = repository) -> None:
        self.data = data

    def search_vehicles(self, value: SearchVehiclesInput | dict[str, Any]) -> ToolResult[list[VehicleSummary]]:
        try:
            query = SearchVehiclesInput.model_validate(value)
        except Exception as exc:
            return _invalid(f"Invalid vehicle search input: {str(exc)[:300]}")
        result = self.data.list_vehicles()
        if result.status != ToolStatus.success:
            return ToolResult(status=result.status, error=result.error, inputs=query.model_dump())
        rows = [row for row in result.data if row.status == "active"]
        selected: list[VehicleSummary] = []
        for row in rows:
            price_vnd = _price(row)
            range_km = _range(row)
            if query.budget_million is not None and (price_vnd is None or price_vnd > query.budget_million * 1_000_000):
                continue
            if query.daily_km is not None and (range_km is None or range_km < query.daily_km):
                continue
            selected.append(
                VehicleSummary(vehicle_id=row.vehicle_id, name=row.name, price_vnd=price_vnd, range_km=range_km)
            )
        selected.sort(key=lambda row: row.price_vnd if row.price_vnd is not None else float("inf"))
        selected = selected[: query.limit]
        if not selected:
            return ToolResult(status=ToolStatus.not_found, inputs=query.model_dump())
        sources = []
        selected_ids = {row.vehicle_id for row in selected}
        for row in rows:
            if row.vehicle_id not in selected_ids:
                continue
            for source in (
                row.facts["name"].source,
                _selected_price_fact(row).source if _selected_price_fact(row) else None,
                _selected_range_fact(row).source if _selected_range_fact(row) else None,
            ):
                if source is not None and source not in sources:
                    sources.append(source)
        return ToolResult(
            status=ToolStatus.success,
            data=selected,
            sources=sources,
            inputs=query.model_dump(),
        )

    def get_vehicle(self, value: VehicleQueryInput | dict[str, Any]) -> ToolResult[VehicleRecord]:
        try:
            query = VehicleQueryInput.model_validate(value)
        except Exception as exc:
            return _invalid(f"Invalid vehicle query: {str(exc)[:300]}")
        result = self.data.get_vehicle(query.query)
        if result.status == ToolStatus.success and result.data is not None:
            result = result.model_copy(update={"sources": [fact.source for fact in result.data.facts.values()]})
        return result

    def compare_vehicles(self, value: CompareVehiclesInput | dict[str, Any]) -> ToolResult[list[VehicleRecord]]:
        try:
            query = CompareVehiclesInput.model_validate(value)
        except Exception as exc:
            return _invalid(f"Invalid vehicle comparison input: {str(exc)[:300]}")
        matches = [self.get_vehicle({"query": name}) for name in query.models]
        ambiguous = [
            {"query": name, "candidates": result.inputs.get("candidates", [])}
            for name, result in zip(query.models, matches)
            if result.status == ToolStatus.ambiguous
        ]
        if ambiguous:
            return ToolResult(status=ToolStatus.ambiguous, inputs={"queries": query.models, "ambiguous": ambiguous})
        missing = [name for name, result in zip(query.models, matches) if result.status != ToolStatus.success]
        if missing:
            return ToolResult(status=ToolStatus.not_found, inputs={"queries": query.models, "not_found": missing})
        records = [result.data for result in matches]
        sources = []
        for record in records:
            for fact in record.facts.values():
                if fact.source not in sources:
                    sources.append(fact.source)
        return ToolResult(
            status=ToolStatus.success,
            data=records,
            sources=sources,
            inputs=query.model_dump(),
        )

    def get_battery_policy(self) -> ToolResult[list[PolicyRecord]]:
        return self._policies_of("battery_rental", "battery_swap")

    def get_warranty_policy(self) -> ToolResult[list[PolicyRecord]]:
        return self._policies_of("warranty")

    def _policies_of(self, *types: str) -> ToolResult[list[PolicyRecord]]:
        gathered: list[PolicyRecord] = []
        sources = []
        for policy_type in types:
            result = self.data.list_policies(policy_type)
            if result.status == ToolStatus.error:
                return ToolResult(status=result.status, error=result.error, inputs={"policy_types": list(types)})
            if result.status == ToolStatus.success:
                gathered.extend(result.data)
                sources.extend(source for record in result.data for source in record.source_refs)
        if not gathered:
            return ToolResult(status=ToolStatus.not_found, inputs={"policy_types": list(types)})
        return ToolResult(status=ToolStatus.success, data=gathered, sources=sources, inputs={"policy_types": list(types)})

    def get_payment_process_info(self) -> ToolResult[Any]:
        return ToolResult(
            status=ToolStatus.unavailable,
            inputs={"reason": "canonical_payment_process_data_not_available"},
        )

    def find_showrooms(self, value: ShowroomQueryInput | dict[str, Any]) -> ToolResult[ShowroomDirectory]:
        try:
            query = ShowroomQueryInput.model_validate(value)
        except Exception as exc:
            return _invalid(f"Invalid showroom query: {str(exc)[:300]}")
        # The operational dealer dataset is not present. Return only the official
        # directory URL; never manufacture a local address or a search result.
        return ToolResult(
            status=ToolStatus.success,
            data=ShowroomDirectory(directory_url=get_settings().showroom_directory_url),
            inputs=query.model_dump(),
        )


read_only_tools = ReadOnlyTools()


def search_vehicles(value: SearchVehiclesInput | dict[str, Any]) -> ToolResult[list[VehicleSummary]]:
    return read_only_tools.search_vehicles(value)


def get_vehicle(value: VehicleQueryInput | dict[str, Any]) -> ToolResult[VehicleRecord]:
    return read_only_tools.get_vehicle(value)


def compare_vehicles(value: CompareVehiclesInput | dict[str, Any]) -> ToolResult[list[VehicleRecord]]:
    return read_only_tools.compare_vehicles(value)


def get_battery_policy() -> ToolResult[list[PolicyRecord]]:
    return read_only_tools.get_battery_policy()


def get_warranty_policy() -> ToolResult[list[PolicyRecord]]:
    return read_only_tools.get_warranty_policy()


def get_payment_process_info() -> ToolResult[Any]:
    return read_only_tools.get_payment_process_info()


def find_showrooms(value: ShowroomQueryInput | dict[str, Any]) -> ToolResult[ShowroomDirectory]:
    return read_only_tools.find_showrooms(value)
