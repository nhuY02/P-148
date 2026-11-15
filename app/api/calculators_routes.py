"""HTTP endpoints for deterministic calculator and nearby-store tools."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from app.input_validation import LIMITS

from app.tools.cost_calculator import _load_inputs, calculate_operating_cost, energy_disclosure
from app.tools.installment_calculator import calculate_installment
from app.tools.store_locator import find_nearest_stores

router = APIRouter(prefix="/tools", tags=["tools"])


class CostRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, strict=True)
    vehicle_id: str = Field(min_length=1, max_length=100)
    daily_distance_km: float = Field(gt=0, le=LIMITS["daily_km_max"])
    charging_mode: str
    electricity_price_vnd_per_kwh: float | None = Field(default=None, gt=0, le=LIMITS["electricity_price_max"])
    gasoline_price_vnd_per_liter: float | None = Field(default=None, gt=0, le=LIMITS["gasoline_price_max"])
    gas_consumption_l_per_100km: float | None = Field(default=None, gt=0, le=LIMITS["gas_consumption_max"])
    days_per_month: int = Field(default=30, ge=1, le=31)
    configuration_id: str = Field(default="one_battery", min_length=1, max_length=80)


class InstallmentRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, strict=True)
    vehicle_price_vnd: float = Field(gt=0, le=LIMITS["vehicle_price_max"])
    down_payment_vnd: float = Field(ge=0, le=LIMITS["vehicle_price_max"])
    months: int = Field(ge=LIMITS["months_min"], le=LIMITS["months_max"])
    annual_interest_rate_percent: float = Field(ge=0, le=LIMITS["annual_rate_max"])


class NearbyStoresRequest(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    radius_km: float = Field(default=50, ge=0, le=20000)
    limit: int = Field(default=5, ge=1, le=100)


@router.get("/cost/profiles")
async def cost_profiles():
    dataset = _load_inputs()
    profiles = [
        {"vehicle_id": item["vehicle_id"], "configuration_id": item["configuration_id"],
         "reference_range_km": item["reference_range_km"], "source": item["source_url"],
         "verified_at": item["source_vehicle_verified_at"], "disclosure": energy_disclosure(item)}
        for item in dataset.get("ev_energy_profiles", []) if item.get("usable_for_estimate") is True
    ]
    return {"profiles": profiles, "count": len(profiles)}


@router.post("/cost/estimate")
async def cost_estimate(request: CostRequest):
    try:
        return calculate_operating_cost(**request.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/installment/estimate")
async def installment_estimate(request: InstallmentRequest):
    try:
        return calculate_installment(**request.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/stores/nearby")
async def nearby_stores(request: NearbyStoresRequest):
    try:
        return find_nearest_stores(**request.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
