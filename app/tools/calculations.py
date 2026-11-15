"""Deterministic cost estimates with explicit, source-labelled assumptions."""

from __future__ import annotations

import json
import math
from datetime import date
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.config import get_settings
from app.input_validation import LIMITS
from app.nlu.schema import (
    SourceRef,
    ToolError,
    ToolErrorCode,
    ToolResult,
    ToolStatus,
    VehicleRecord,
)
from app.repositories.catalog import REPOSITORY_ROOT, repository

VEHICLES_FILE = "data_v4/structured/vehicles.json"
ENERGY_FILE = "data_v4/structured/energy_profiles.json"
POLICIES_FILE = "data_v4/policies/policies.json"


class _Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, allow_inf_nan=False)


class CompareWithGasolineInput(_Input):
    model_name: str = Field(min_length=1, max_length=200)
    km_per_month: float | None = Field(default=None, gt=0, le=LIMITS["monthly_km_max"])
    configuration_id: str | None = Field(default=None, min_length=1, max_length=80)
    electricity_vnd_kwh: float | None = Field(default=None, gt=0, le=LIMITS["electricity_price_max"])
    gasoline_vnd_liter: float | None = Field(default=None, gt=0, le=LIMITS["gasoline_price_max"])
    gasoline_liter_per_100km: float | None = Field(default=None, gt=0, le=LIMITS["gas_consumption_max"])


class EstimateInstallmentInput(_Input):
    model_name: str = Field(min_length=1, max_length=200)
    down_payment_vnd: float | None = Field(default=None, ge=0, le=LIMITS["vehicle_price_max"], description="Customer's down payment in VND. Supply this OR down_payment_pct, never both.")
    down_payment_pct: float | None = Field(default=None, ge=0, lt=1)
    months: int | None = Field(default=None, ge=LIMITS["months_min"], le=LIMITS["months_max"])
    apr: float | None = Field(default=None, ge=0, le=LIMITS["annual_rate_max"] / 100)


class EstimateOwnershipInput(_Input):
    model_name: str = Field(min_length=1, max_length=200)
    battery_option: Literal["purchase", "rental"]
    km_per_month: float = Field(gt=0, le=LIMITS["monthly_km_max"])
    months: int = Field(ge=1, le=600)
    configuration_id: str | None = Field(default=None, min_length=1, max_length=80)
    electricity_vnd_kwh: float | None = Field(default=None, gt=0, le=LIMITS["electricity_price_max"])


class EstimateAssumption(BaseModel):
    model_config = ConfigDict(extra="forbid")

    value: Any
    source: SourceRef
    unit: str | None = None
    estimate: bool = False
    effective_date: date | None = None


class CalculationEstimate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    calculation: Literal["compare_with_gasoline", "installment", "ownership_cost"]
    model_name: str
    totals: dict[str, float]
    assumptions: dict[str, EstimateAssumption]
    warnings: list[str] = Field(default_factory=list)
    estimate: bool = True


def _invalid(exc: ValidationError) -> ToolResult[Any]:
    return ToolResult(
        status=ToolStatus.error,
        error=ToolError(code=ToolErrorCode.invalid_input, message=f"Invalid calculation input: {str(exc)[:300]}"),
    )


def _not_configured(missing: list[str], inputs: dict[str, Any]) -> ToolResult[Any]:
    return ToolResult(
        status=ToolStatus.not_configured,
        inputs=inputs,
        assumptions={"missing": missing},
    )


def _source(
    field: str,
    origin: Literal["runtime", "caller"] = "runtime",
    config_source: str | None = None,
) -> SourceRef:
    return SourceRef(
        file=(config_source or "runtime_config") if origin == "runtime" else "caller_input",
        record_id="configured-assumptions" if origin == "runtime" else "explicit_inputs",
        field=field,
    )


def _code_source(record_id: str, field: str) -> SourceRef:
    return SourceRef(file="app/tools/calculations.py", record_id=record_id, field=field)


def _resolve(
    name: str,
    explicit: float | int | None,
    configured: float | int | None,
    unit: str,
    *,
    config_source: str | None,
    effective_date: date | None,
) -> tuple[float | None, EstimateAssumption | None]:
    use_caller = explicit is not None
    value = explicit if use_caller else configured
    if value is None:
        return None, None
    if not use_caller and (not config_source or effective_date is None):
        return None, None
    origin: Literal["runtime", "caller"] = "caller" if use_caller else "runtime"
    return float(value), EstimateAssumption(
        value=value,
        source=_source(name, origin, config_source),
        unit=unit,
        estimate=True,
        effective_date=None if use_caller else effective_date,
    )


def _vehicle(model_name: str) -> ToolResult[VehicleRecord]:
    return repository.get_vehicle(model_name)


def _fact(record: VehicleRecord, key: str) -> Any:
    value = record.facts.get(key)
    return value.value if value is not None else None


def _price(record: VehicleRecord, price_type: str) -> tuple[float, SourceRef] | None:
    for key, fact in record.facts.items():
        if not key.startswith("pricing.offers.") or not key.endswith(".amount_vnd"):
            continue
        index = key.split(".")[2]
        amount = fact.value
        if _fact(record, f"pricing.offers.{index}.price_type") == price_type and isinstance(amount, (int, float)):
            return float(amount), fact.source
    return None


def _energy_profile(record: VehicleRecord, configuration_id: str | None) -> tuple[dict[str, Any], SourceRef] | None:
    path = Path(REPOSITORY_ROOT) / ENERGY_FILE
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        profiles = data.get("profiles") if isinstance(data, dict) else None
        if not isinstance(profiles, list):
            return None
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None
    candidates = [
        item
        for item in profiles
        if isinstance(item, dict)
        and item.get("vehicle_id") == record.vehicle_id
        and item.get("usable_for_estimate") is True
    ]
    selected_id = configuration_id
    if selected_id is None:
        selected_id = next(
            (
                _fact(record, f"configurations.{index}.config_id")
                for index in range(10)
                if _fact(record, f"configurations.{index}.commercial_default") is True
            ),
            None,
        )
        if selected_id is None and len(candidates) == 1:
            selected_id = candidates[0].get("configuration_id")
    selected = next((item for item in candidates if item.get("configuration_id") == selected_id), None)
    if not selected:
        return None
    consumption = selected.get("wall_basis_consumption_kwh_per_100km_at_assumed_efficiency")
    if isinstance(consumption, bool) or not isinstance(consumption, (int, float)) or not math.isfinite(consumption) or consumption <= 0:
        return None
    return selected, SourceRef(
        file=ENERGY_FILE,
        record_id=selected.get("profile_id", f"{record.vehicle_id}-{selected_id}"),
        field="wall_basis_consumption_kwh_per_100km_at_assumed_efficiency",
    )


def _error_from_lookup(result: ToolResult[Any], inputs: dict[str, Any]) -> ToolResult[Any] | None:
    if result.status == ToolStatus.success:
        return None
    return ToolResult(status=result.status, error=result.error, inputs={**inputs, **result.inputs})


def _safe_totals(values: dict[str, float]) -> bool:
    return all(math.isfinite(value) and abs(value) <= 1e15 for value in values.values())


def _rounded_totals(values: dict[str, float]) -> dict[str, float] | None:
    if not _safe_totals(values):
        return None
    return {key: round(value) for key, value in values.items()}


def compare_with_gasoline(value: CompareWithGasolineInput | dict[str, Any]) -> ToolResult[CalculationEstimate]:
    try:
        query = CompareWithGasolineInput.model_validate(value)
    except ValidationError as exc:
        return _invalid(exc)
    inputs = query.model_dump(exclude_none=True)
    lookup = _vehicle(query.model_name)
    failed = _error_from_lookup(lookup, inputs)
    if failed:
        return failed
    assert lookup.data is not None
    profile = _energy_profile(lookup.data, query.configuration_id)
    if profile is None:
        return ToolResult(status=ToolStatus.not_found, inputs={**inputs, "reason": "no_energy_profile_for_configuration"})
    energy, profile_source = profile
    cfg = get_settings()
    cfg_meta = {"config_source": cfg.calculation_assumptions_source, "effective_date": cfg.calculation_assumptions_effective_date}
    km, km_assumption = _resolve("gasoline_compare_km_per_month", query.km_per_month, cfg.gasoline_compare_km_per_month, "km/month", **cfg_meta)
    ev_rate, ev_assumption = _resolve("electricity_vnd_kwh", query.electricity_vnd_kwh, cfg.electricity_vnd_kwh, "VND/kWh", **cfg_meta)
    gas_rate, gas_rate_assumption = _resolve("gasoline_vnd_liter", query.gasoline_vnd_liter, cfg.gasoline_vnd_liter, "VND/liter", **cfg_meta)
    gas_usage, gas_usage_assumption = _resolve("gasoline_liter_per_100km", query.gasoline_liter_per_100km, cfg.gasoline_liter_per_100km, "liter/100km", **cfg_meta)
    missing = [name for name, item in (("gasoline_compare_km_per_month", km), ("electricity_vnd_kwh", ev_rate), ("gasoline_vnd_liter", gas_rate), ("gasoline_liter_per_100km", gas_usage)) if item is None]
    if missing:
        return _not_configured(missing, inputs)
    assert km is not None and ev_rate is not None and gas_rate is not None and gas_usage is not None
    consumption = float(energy["wall_basis_consumption_kwh_per_100km_at_assumed_efficiency"])
    ev_cost = km / 100 * consumption * ev_rate
    gasoline_cost = km / 100 * gas_usage * gas_rate
    totals = _rounded_totals({"electric_cost_vnd_per_month": ev_cost, "gasoline_cost_vnd_per_month": gasoline_cost, "savings_vnd_per_month": gasoline_cost - ev_cost})
    if totals is None:
        return ToolResult(status=ToolStatus.error, error=ToolError(code=ToolErrorCode.computation_error, message="Cost comparison exceeded numeric limits"), inputs=inputs)
    assumptions = {
        "km_per_month": km_assumption,
        "electric_kwh_per_100km": EstimateAssumption(value=consumption, source=profile_source, unit="kWh/100km", estimate=True),
        "electricity_vnd_kwh": ev_assumption,
        "gasoline_vnd_liter": gas_rate_assumption,
        "gasoline_liter_per_100km": gas_usage_assumption,
    }
    data = CalculationEstimate(calculation="compare_with_gasoline", model_name=lookup.data.name, totals=totals, assumptions=assumptions)
    sources = [lookup.data.facts["name"].source, profile_source, *(item.source for item in assumptions.values())]
    return ToolResult(status=ToolStatus.estimate, data=data, sources=list(dict.fromkeys(sources)), inputs=inputs, assumptions=data.model_dump(mode="json")["assumptions"], estimate=True)


def estimate_installment(value: EstimateInstallmentInput | dict[str, Any]) -> ToolResult[CalculationEstimate]:
    try:
        query = EstimateInstallmentInput.model_validate(value)
    except ValidationError as exc:
        return _invalid(exc)
    inputs = query.model_dump(exclude_none=True)
    lookup = _vehicle(query.model_name)
    failed = _error_from_lookup(lookup, inputs)
    if failed:
        return failed
    assert lookup.data is not None
    purchase = _price(lookup.data, "purchase_with_battery")
    if purchase is None:
        return ToolResult(status=ToolStatus.not_found, inputs={**inputs, "reason": "no_purchase_price"})
    if query.down_payment_vnd is not None:
        if query.down_payment_pct is not None or query.down_payment_vnd >= purchase[0]:
            return ToolResult(status=ToolStatus.error, error=ToolError(
                code=ToolErrorCode.invalid_input,
                message="Supply only one down payment input; down payment must be less than the vehicle price"), inputs=inputs)
        query = query.model_copy(update={"down_payment_pct": query.down_payment_vnd / purchase[0]})
    cfg = get_settings()
    cfg_meta = {"config_source": cfg.calculation_assumptions_source, "effective_date": cfg.calculation_assumptions_effective_date}
    pct, pct_assumption = _resolve("installments_down_payment_pct", query.down_payment_pct, cfg.installments_down_payment_pct, "fraction", **cfg_meta)
    months, months_assumption = _resolve("installments_months", query.months, cfg.installments_months, "month", **cfg_meta)
    apr, apr_assumption = _resolve("installments_apr", query.apr, cfg.installments_apr, "annual_fraction", **cfg_meta)
    missing = [name for name, item in (("installments_down_payment_pct", pct), ("installments_months", months), ("installments_apr", apr)) if item is None]
    if missing:
        return _not_configured(missing, inputs)
    assert pct is not None and months is not None and apr is not None
    if not 0 <= pct < 1 or not months.is_integer() or not LIMITS["months_min"] <= months <= LIMITS["months_max"] or not 0 <= apr <= LIMITS["annual_rate_max"] / 100:
        return ToolResult(status=ToolStatus.error, error=ToolError(code=ToolErrorCode.invalid_input, message="Installment assumption is outside its supported range"), inputs=inputs)
    price_vnd, price_source = purchase
    principal = price_vnd * (1 - pct)
    monthly_rate = apr / 12
    payment = principal / months if monthly_rate == 0 else principal * monthly_rate / (1 - (1 + monthly_rate) ** (-months))
    totals = _rounded_totals({"vehicle_price_vnd": price_vnd, "down_payment_vnd": price_vnd * pct, "financed_principal_vnd": principal, "monthly_payment_vnd": payment, "total_installments_vnd": payment * months})
    if totals is None:
        return ToolResult(status=ToolStatus.error, error=ToolError(code=ToolErrorCode.computation_error, message="Installment estimate exceeded numeric limits"), inputs=inputs)
    assumptions = {
        "down_payment_pct": pct_assumption,
        "months": months_assumption,
        "apr": apr_assumption,
        "calculation_method": EstimateAssumption(value="fixed payment amortization; APR divided by 12; excludes fees", source=_code_source("installment-formula", "calculation_method"), unit="method"),
    }
    data = CalculationEstimate(calculation="installment", model_name=lookup.data.name, totals=totals, assumptions=assumptions)
    sources = [price_source, *(item.source for item in assumptions.values())]
    return ToolResult(status=ToolStatus.estimate, data=data, sources=list(dict.fromkeys(sources)), inputs=inputs, assumptions=data.model_dump(mode="json")["assumptions"], estimate=True)


def estimate_ownership_cost(value: EstimateOwnershipInput | dict[str, Any]) -> ToolResult[CalculationEstimate]:
    try:
        query = EstimateOwnershipInput.model_validate(value)
    except ValidationError as exc:
        return _invalid(exc)
    inputs = query.model_dump(exclude_none=True)
    lookup = _vehicle(query.model_name)
    failed = _error_from_lookup(lookup, inputs)
    if failed:
        return failed
    assert lookup.data is not None
    profile = _energy_profile(lookup.data, query.configuration_id)
    if profile is None:
        return ToolResult(status=ToolStatus.not_found, inputs={**inputs, "reason": "no_energy_profile_for_configuration"})
    energy, profile_source = profile
    offer = _price(lookup.data, "purchase_with_battery" if query.battery_option == "purchase" else "vehicle_without_battery")
    if offer is None:
        return ToolResult(status=ToolStatus.not_found, inputs={**inputs, "reason": "no_price_for_battery_option"})
    price_vnd, price_source = offer
    monthly_battery_fee = 0.0
    battery_source = None
    if query.battery_option == "rental":
        rental_count = next(
            (
                _fact(lookup.data, f"pricing.offers.{index}.rental_battery_count")
                for index in range(10)
                if _fact(lookup.data, f"pricing.offers.{index}.price_type") == "vehicle_without_battery"
            ),
            None,
        )
        policy = repository.list_policies("battery_rental")
        policy_record = next((item for item in policy.data or [] if item.policy_id == "battery_rental_2026"), None)
        fee_fact = policy_record.facts.get(f"monthly_fees_vnd.{rental_count}") if policy_record and rental_count is not None else None
        if fee_fact is None:
            return ToolResult(status=ToolStatus.not_found, inputs={**inputs, "reason": "no_rental_fee_for_model_battery_count"})
        monthly_battery_fee = float(fee_fact.value)
        battery_source = fee_fact.source
    cfg = get_settings()
    electricity, electricity_assumption = _resolve(
        "electricity_vnd_kwh",
        query.electricity_vnd_kwh,
        cfg.electricity_vnd_kwh,
        "VND/kWh",
        config_source=cfg.calculation_assumptions_source,
        effective_date=cfg.calculation_assumptions_effective_date,
    )
    if electricity is None:
        return _not_configured(["electricity_vnd_kwh"], inputs)
    usage = query.km_per_month * query.months / 100 * float(energy["wall_basis_consumption_kwh_per_100km_at_assumed_efficiency"]) * electricity
    rental = monthly_battery_fee * query.months
    totals = _rounded_totals({"purchase_price_vnd": price_vnd, "electricity_cost_vnd": usage, "battery_rental_cost_vnd": rental, "estimated_total_vnd": price_vnd + usage + rental})
    if totals is None:
        return ToolResult(status=ToolStatus.error, error=ToolError(code=ToolErrorCode.computation_error, message="Ownership estimate exceeded numeric limits"), inputs=inputs)
    assumptions = {
        "km_per_month": EstimateAssumption(value=query.km_per_month, source=_source("km_per_month", "caller"), unit="km/month"),
        "months": EstimateAssumption(value=query.months, source=_source("months", "caller"), unit="month"),
        "electric_kwh_per_100km": EstimateAssumption(value=energy["wall_basis_consumption_kwh_per_100km_at_assumed_efficiency"], source=profile_source, unit="kWh/100km", estimate=True),
        "electricity_vnd_kwh": electricity_assumption,
        "battery_option": EstimateAssumption(value=query.battery_option, source=_source("battery_option", "caller"), unit="option"),
    }
    if battery_source:
        assumptions["battery_rental_vnd_per_month"] = EstimateAssumption(value=monthly_battery_fee, source=battery_source, unit="VND/month")
    assumptions["scope"] = EstimateAssumption(value="purchase + charging energy + battery rental when selected; excludes maintenance, insurance, financing, and resale value", source=_code_source("ownership-estimate-scope", "scope"), unit="scope")
    data = CalculationEstimate(calculation="ownership_cost", model_name=lookup.data.name, totals=totals, assumptions=assumptions)
    sources = [lookup.data.facts["name"].source, price_source, profile_source, *(item.source for item in assumptions.values())]
    if battery_source:
        sources.append(battery_source)
    return ToolResult(status=ToolStatus.estimate, data=data, sources=list(dict.fromkeys(sources)), inputs=inputs, assumptions=data.model_dump(mode="json")["assumptions"], estimate=True)
