"""Deterministic, source-labelled electric versus gasoline operating estimates."""

from __future__ import annotations

import json
import math
from datetime import UTC, date, datetime, time
from pathlib import Path
from typing import Any
from app.input_validation import LIMITS, bounded_number, input_warnings

# These are the disclosed defaults used by the original stable calculator. Vehicle
# consumption profiles still come exclusively from data_v4 via the repository.
_DEFAULT_OPERATIONAL_INPUTS: dict[str, Any] = {
    "verified_at": "2026-09-27",
    "gasoline": {
        "price_vnd_per_liter": 27080,
        "fuel_type": "E10_RON95_III",
        "default_pricing_region": 1,
        "source_url": "https://www.petrolimex.com.vn/ndi/thong-cao-bao-chi/petrolimex-dieu-chinh-gia-xang-dau-tu-15-gio-00-phut-ngay-24-9-2026.html",
        "verified_at": "2026-09-27",
        "effective_from": "2026-09-24T15:00:00+07:00",
        "snapshot_verified_at": "2026-09-27T22:30:00+07:00",
        "refresh_policy": {"max_age_hours": 24},
    },
    "electricity": {
        "verified_at": "2026-09-27",
        "simple_reference_estimate": {
            "reference_price_vnd_per_kwh": 3000,
            "basis": "project_reference_assumption_for_rough_household_estimate_not_a_published_tariff",
            "disclosure": "Giá điện tham chiếu 3.000 đồng/kWh là giả định làm tròn cho ước tính nhanh; hóa đơn thực tế phụ thuộc bậc thang và VAT.",
        },
        "public_charge": {
            "price_vnd_per_kwh": 3858,
            "source_url": "https://vgreen.net/vi/tram-sac-xe-may-dien",
            "verified_at": "2026-09-27",
        },
    },
    "assumptions": {
        "gas_scooter_consumption_l_per_100km": {
            "value": 2.0,
            "basis": "project_reference_assumption_not_a_specific_gasoline_vehicle",
        }
    },
}


def _load_inputs() -> dict[str, Any]:
    energy_profiles_path = Path(__file__).resolve().parents[2] / "data_v4" / "structured" / "energy_profiles.json"
    profiles = []
    if energy_profiles_path.exists():
        with energy_profiles_path.open(encoding="utf-8") as f:
            profiles = json.load(f).get("profiles", [])
    normalized = []
    for row in profiles:
        normalized.append(
            {
                **row,
                "source_url": "https://vinfastauto.com",
                "source_vehicle_verified_at": "2026-09-27",
                "test_condition": "manufacturer standard protocol",
            }
        )
    return {
        **_DEFAULT_OPERATIONAL_INPUTS,
        "schema_version": "4.0.0",
        "ev_energy_profiles": normalized,
    }


def energy_disclosure(profile: dict[str, Any]) -> str:
    translations = {
        "Derived planning estimate from the energy and range of the same configuration; not a measured consumption claim.":
            "Điện tiêu thụ được ước tính từ dung lượng pin và tầm hoạt động của cùng phiên bản xe; chưa phải mức tiêu thụ đo được thực tế.",
        "Derived from battery energy and range of the exact configuration, not measured energy use. Lead-acid figures use nominal battery energy.":
            "Điện tiêu thụ được ước tính từ dung lượng pin và tầm hoạt động của cùng phiên bản xe; chưa phải số đo thực tế. Với xe dùng ắc quy chì, phép tính sử dụng năng lượng định mức của ắc quy.",
    }
    text = profile.get("disclosure", "")
    return translations.get(text, text)


def _positive_number(name: str, value: float, *, allow_zero: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} phải là số hữu hạn.")
    if value < 0 or (value == 0 and not allow_zero):
        comparator = "không âm" if allow_zero else "lớn hơn 0"
        raise ValueError(f"{name} phải {comparator}.")
    return float(value)


def calculate_operating_cost(
    *,
    vehicle_id: str,
    daily_distance_km: float,
    charging_mode: str,
    electricity_price_vnd_per_kwh: float | None = None,
    gasoline_price_vnd_per_liter: float | None = None,
    gas_consumption_l_per_100km: float | None = None,
    gasoline_cost_vnd_per_km: float | None = None,
    days_per_month: int = 30,
    configuration_id: str = "one_battery",
    calculation_date: date | None = None,
    energy_inputs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Estimate monthly energy costs using a catalog energy profile and explicit assumptions.

    ``charging_mode`` is ``home`` or ``public``. Home electricity defaults to the
    project's disclosed rough-reference price, not a household tariff. Published
    prices and vehicle energy profiles are snapshots; this function reports their
    source dates and warns when the price snapshot is older than its 24-hour refresh
    target. It does not calculate battery rental, swapping, or full ownership cost.
    """
    if not isinstance(vehicle_id, str) or not vehicle_id.strip():
        raise ValueError("vehicle_id là bắt buộc.")
    if charging_mode not in {"home", "public"}:
        raise ValueError("charging_mode chỉ nhận 'home' hoặc 'public'.")
    distance = _positive_number("daily_distance_km", daily_distance_km)
    bounded_number("Quãng đường mỗi ngày (km)", distance, LIMITS["daily_km_max"])
    for label, amount, maximum in (
        ("Giá điện (VND/kWh)", electricity_price_vnd_per_kwh, LIMITS["electricity_price_max"]),
        ("Giá xăng (VND/lít)", gasoline_price_vnd_per_liter, LIMITS["gasoline_price_max"]),
        ("Tiêu hao xăng (lít/100 km)", gas_consumption_l_per_100km, LIMITS["gas_consumption_max"]),
        ("Chi phí xăng (VND/km)", gasoline_cost_vnd_per_km, LIMITS["gasoline_price_max"] * LIMITS["gas_consumption_max"] / 100),
    ):
        if amount is not None:
            bounded_number(label, amount, maximum)
    if isinstance(days_per_month, bool) or not isinstance(days_per_month, int) or not 1 <= days_per_month <= 31:
        raise ValueError("days_per_month phải là số nguyên từ 1 đến 31.")

    data = energy_inputs if energy_inputs is not None else _load_inputs()
    profiles = data.get("ev_energy_profiles", [])
    profile = next(
        (
            item
            for item in profiles
            if item.get("vehicle_id") == vehicle_id
            and item.get("configuration_id") == configuration_id
            and item.get("usable_for_estimate") is True
        ),
        None,
    )
    if profile is None:
        raise ValueError("Không có hồ sơ tiêu thụ ước tính phù hợp cho mẫu xe/cấu hình này.")

    electricity = data["electricity"]
    assumptions = data["assumptions"]
    warnings: list[str] = []
    if charging_mode == "home":
        reference = electricity["simple_reference_estimate"]
        electricity_price = (
            _positive_number("electricity_price_vnd_per_kwh", electricity_price_vnd_per_kwh)
            if electricity_price_vnd_per_kwh is not None
            else _positive_number("reference electricity price", reference["reference_price_vnd_per_kwh"])
        )
        electricity_source = (
            "user_input" if electricity_price_vnd_per_kwh is not None else reference["basis"]
        )
        if electricity_price_vnd_per_kwh is None:
            warnings.append(reference["disclosure"])
    else:
        public = electricity["public_charge"]
        electricity_price = (
            _positive_number("electricity_price_vnd_per_kwh", electricity_price_vnd_per_kwh)
            if electricity_price_vnd_per_kwh is not None
            else _positive_number("public charging price", public["price_vnd_per_kwh"])
        )
        electricity_source = "user_input" if electricity_price_vnd_per_kwh is not None else public["source_url"]
        if electricity_price_vnd_per_kwh is None:
            warnings.append(
                f"Giá sạc công cộng là thông tin đã được xác minh vào ngày {public['verified_at']}; "
                "cần xác nhận với đơn vị vận hành trước khi dùng như giá hiện hành."
            )

    gasoline = data["gasoline"]
    direct_cost = (_positive_number("gasoline_cost_vnd_per_km", gasoline_cost_vnd_per_km)
                   if gasoline_cost_vnd_per_km is not None else None)
    gas_price = (
        _positive_number("gasoline_price_vnd_per_liter", gasoline_price_vnd_per_liter)
        if gasoline_price_vnd_per_liter is not None
        else _positive_number("snapshot gasoline price", gasoline["price_vnd_per_liter"])
    ) if direct_cost is None else None
    gas_usage = (
        _positive_number("gas_consumption_l_per_100km", gas_consumption_l_per_100km)
        if gas_consumption_l_per_100km is not None
        else _positive_number(
            "default gas consumption",
            assumptions["gas_scooter_consumption_l_per_100km"]["value"],
        )
    ) if direct_cost is None else None
    if direct_cost is None and gasoline_price_vnd_per_liter is None:
        snapshot_at = datetime.fromisoformat(gasoline["snapshot_verified_at"]).astimezone(UTC)
        checked_at = (
            datetime.combine(calculation_date, time.max, tzinfo=UTC)
            if calculation_date is not None
            else datetime.now(UTC)
        )
        max_age_hours = gasoline.get("refresh_policy", {}).get("max_age_hours", 24)
        age_hours = (checked_at - snapshot_at).total_seconds() / 3600
        warnings.append(
            f"Giá xăng dùng mặc định là Petrolimex E10 RON95-III Vùng {gasoline['default_pricing_region']}; "
            "đây chỉ là vùng mặc định của dự án, hãy xác nhận đúng loại xăng và giá tại khu vực của bạn."
        )
        if age_hours > max_age_hours:
            effective_date = datetime.fromisoformat(gasoline["effective_from"]).date()
            verified_date = date.fromisoformat(gasoline["verified_at"])
            warnings.append(
                f"Giá xăng E10 RON95-III Petrolimex Vùng {gasoline['default_pricing_region']} "
                f"là thông tin đã được xác minh vào ngày {verified_date.isoformat()} (hiệu lực {effective_date.isoformat()}), "
                "đã quá chu kỳ xác nhận 24 giờ; hãy cập nhật giá trước khi coi là hiện hành."
            )
    if direct_cost is None and gas_consumption_l_per_100km is None:
        warnings.append("Mức tiêu hao xe xăng 2,0 lít/100 km là giả định dự án, chưa phải số đo xe cụ thể.")

    warnings.extend(input_warnings(daily_km=distance, electricity=electricity_price_vnd_per_kwh,
        gasoline=gasoline_price_vnd_per_liter, consumption=gas_consumption_l_per_100km))
    monthly_distance = distance * days_per_month
    wall_kwh_per_100km = _positive_number(
        "profile wall_basis_consumption_kwh_per_100km",
        profile["wall_basis_consumption_kwh_per_100km_at_assumed_efficiency"],
    )
    ev_energy_kwh = monthly_distance / 100 * wall_kwh_per_100km
    ev_cost = ev_energy_kwh * electricity_price
    gas_liters = monthly_distance / 100 * gas_usage if direct_cost is None else None
    gas_cost = gas_liters * gas_price if direct_cost is None else monthly_distance * direct_cost
    if direct_cost is not None:
        warnings.append("Chi phí xăng/km do khách cung cấp từ tiền xăng và quãng đường; không phải mức tiêu hao của mẫu xe được xác minh.")
    if not all(math.isfinite(value) for value in (ev_cost, gas_cost, gas_cost - ev_cost)):
        raise ValueError("Chi phí vượt giới hạn số có thể tính toán.")

    warnings.append(energy_disclosure(profile))
    return {
        "vehicle_id": vehicle_id,
        "configuration_id": configuration_id,
        "charging_mode": charging_mode,
        "monthly_distance_km": round(monthly_distance, 2),
        "ev_energy_kwh_per_month": round(ev_energy_kwh, 3),
        "electricity_cost_per_km_vnd": round(ev_cost / monthly_distance, 2),
        "electricity_cost_per_month_vnd": round(ev_cost),
        "gasoline_liters_per_month": round(gas_liters, 3) if gas_liters is not None else None,
        "gasoline_cost_per_km_vnd": round(gas_cost / monthly_distance, 2),
        "gasoline_cost_per_month_vnd": round(gas_cost),
        "estimated_saving_per_month_vnd": round(gas_cost - ev_cost),
        "assumptions": [
            {
                "name": "electricity_price_vnd_per_kwh",
                "value": electricity_price,
                "source": electricity_source,
                "verified_at": electricity.get("verified_at") if electricity_price_vnd_per_kwh is None else None,
            },
            *([{"name": "gasoline_cost_vnd_per_km", "value": direct_cost, "source": "user_input"}] if direct_cost is not None else [{
                "name": "gasoline_price_vnd_per_liter",
                "value": gas_price,
                "source": "user_input" if gasoline_price_vnd_per_liter is not None else gasoline["source_url"],
                "verified_at": gasoline.get("verified_at") if gasoline_price_vnd_per_liter is None else None,
                "fuel_type": gasoline.get("fuel_type") if gasoline_price_vnd_per_liter is None else None,
                "pricing_region": gasoline.get("default_pricing_region") if gasoline_price_vnd_per_liter is None else None,
            },
            {
                "name": "gas_consumption_l_per_100km",
                "value": gas_usage,
                "source": "user_input" if gas_consumption_l_per_100km is not None else assumptions["gas_scooter_consumption_l_per_100km"]["basis"],
            }]),
            {
                "name": "ev_energy_profile",
                "battery_basis_kwh_per_100km": profile["battery_basis_consumption_kwh_per_100km"],
                "wall_basis_kwh_per_100km": wall_kwh_per_100km,
                "source": profile["source_url"],
                "verified_at": profile["source_vehicle_verified_at"],
                "reference_range_km": profile["reference_range_km"],
                "test_condition": profile.get("test_condition"),
                "is_estimate": True,
            },
        ],
        "warnings": warnings,
        "is_estimate": True,
        "scope": "monthly energy cost only; excludes battery rental/swap and full ownership cost",
    }
