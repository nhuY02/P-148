"""Unit tests for the deterministic operating-cost estimate tool."""

from datetime import date

import pytest

from app.tools.cost_calculator import calculate_operating_cost


def test_home_reference_estimate_contains_itemized_costs_and_provenance() -> None:
    result = calculate_operating_cost(
        vehicle_id="vinfast-amio-s2",
        daily_distance_km=30,
        charging_mode="home",
        calculation_date=date(2026, 9, 27),
    )

    assert result["monthly_distance_km"] == 900
    assert result["electricity_cost_per_month_vnd"] == 47261
    assert result["gasoline_cost_per_month_vnd"] == 487440
    assert result["estimated_saving_per_month_vnd"] == 440179
    assert result["is_estimate"] is True
    assert result["assumptions"][0]["source"] == "project_reference_assumption_for_rough_household_estimate_not_a_published_tariff"
    assert result["assumptions"][1]["verified_at"] == "2026-09-27"
    assert any("giả định" in warning.lower() for warning in result["warnings"])


def test_public_price_and_user_supplied_assumptions_are_used() -> None:
    result = calculate_operating_cost(
        vehicle_id="vinfast-amio-s2",
        daily_distance_km=10,
        charging_mode="public",
        electricity_price_vnd_per_kwh=4000,
        gasoline_price_vnd_per_liter=25000,
        gas_consumption_l_per_100km=2.5,
        days_per_month=20,
    )

    assert result["monthly_distance_km"] == 200
    assert result["electricity_cost_per_month_vnd"] == round(200 / 100 * 1.7504 * 4000)
    assert result["gasoline_cost_per_month_vnd"] == 125000
    assert result["assumptions"][0]["source"] == "user_input"
    assert result["assumptions"][1]["source"] == "user_input"


def test_two_battery_configuration_uses_its_explicit_profile() -> None:
    result = calculate_operating_cost(
        vehicle_id="vinfast-evo",
        configuration_id="two_batteries",
        daily_distance_km=20,
        charging_mode="public",
        electricity_price_vnd_per_kwh=3500,
        gasoline_price_vnd_per_liter=26000,
    )

    assert result["configuration_id"] == "two_batteries"
    assert result["assumptions"][3]["reference_range_km"] == 165
    assert result["assumptions"][3]["is_estimate"] is True


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"daily_distance_km": 0}, "daily_distance_km"),
        ({"daily_distance_km": float("nan")}, "daily_distance_km"),
        ({"days_per_month": 32}, "days_per_month"),
        ({"charging_mode": "battery_swap"}, "charging_mode"),
        ({"vehicle_id": "missing-model"}, "hồ sơ"),
            ({"electricity_price_vnd_per_kwh": -1}, "Giá điện"),
            ({"gasoline_price_vnd_per_liter": 0}, "Giá xăng"),
            ({"gas_consumption_l_per_100km": -1}, "Tiêu hao xăng"),
    ],
)
def test_invalid_inputs_are_rejected(kwargs: dict[str, object], message: str) -> None:
    inputs: dict[str, object] = {
        "vehicle_id": "vinfast-amio-s2",
        "daily_distance_km": 25,
        "charging_mode": "home",
        "calculation_date": date(2026, 9, 27),
    }
    inputs.update(kwargs)
    with pytest.raises(ValueError, match=message):
        calculate_operating_cost(**inputs)  # type: ignore[arg-type]


def test_old_gasoline_snapshot_is_marked_for_refresh() -> None:
    result = calculate_operating_cost(
        vehicle_id="vinfast-amio-s2",
        daily_distance_km=10,
        charging_mode="home",
        calculation_date=date(2026, 9, 30),
    )

    assert any("quá chu kỳ xác nhận 24 giờ" in warning for warning in result["warnings"])
