"""Unit tests for installment estimates and nearest listed showrooms."""

import pytest

from app.tools.installment_calculator import calculate_installment
from app.tools.store_locator import find_nearest_stores, haversine_distance_km


def test_installment_zero_interest_splits_principal_evenly() -> None:
    result = calculate_installment(
        vehicle_price_vnd=30_000_000,
        down_payment_vnd=6_000_000,
        months=24,
        annual_interest_rate_percent=0,
    )

    assert result["principal_vnd"] == 24_000_000
    assert result["monthly_payment_vnd"] == 1_000_000
    assert result["total_repayment_vnd"] == 30_000_000
    assert result["total_interest_vnd"] == 0
    assert result["not_a_credit_offer"] is True


def test_installment_positive_rate_returns_disclosed_estimate() -> None:
    result = calculate_installment(
        vehicle_price_vnd=30_000_000,
        down_payment_vnd=10_000_000,
        months=24,
        annual_interest_rate_percent=12,
    )

    assert result["monthly_payment_vnd"] == 941_469
    assert result["total_interest_vnd"] > 0
    assert result["is_estimate"] is True
    assert any("Chưa gồm phí" in assumption for assumption in result["assumptions"])


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("vehicle_price_vnd", 0),
        ("vehicle_price_vnd", float("inf")),
        ("down_payment_vnd", -1),
        ("down_payment_vnd", 30_000_000),
        ("months", 5),
        ("months", 61),
        ("months", 24.5),
        ("annual_interest_rate_percent", -0.1),
        ("annual_interest_rate_percent", 40.1),
    ],
)
def test_installment_rejects_invalid_values(field: str, value: object) -> None:
    inputs: dict[str, object] = {
        "vehicle_price_vnd": 30_000_000,
        "down_payment_vnd": 6_000_000,
        "months": 24,
        "annual_interest_rate_percent": 0,
    }
    inputs[field] = value
    with pytest.raises(ValueError):
        calculate_installment(**inputs)  # type: ignore[arg-type]


def test_haversine_distance_is_symmetric_and_uses_kilometers() -> None:
    distance = haversine_distance_km(0, 0, 0, 1)
    assert distance == pytest.approx(111.195, abs=0.01)
    assert haversine_distance_km(0, 1, 0, 0) == pytest.approx(distance)


def test_nearest_store_filters_inactive_and_out_of_radius_then_sorts() -> None:
    stores = [
        {"location_id": "far", "name": "Far", "active": True, "sales_supported": True, "latitude": 0, "longitude": 2},
        {"location_id": "near", "name": "Near", "active": True, "sales_supported": True, "latitude": 0, "longitude": 0.1},
        {"location_id": "inactive", "name": "Inactive", "active": False, "sales_supported": True, "latitude": 0, "longitude": 0.01},
        {"location_id": "service-only", "name": "Service", "active": True, "sales_supported": False, "latitude": 0, "longitude": 0.02},
    ]

    result = find_nearest_stores(latitude=0, longitude=0, radius_km=20, locations=stores)

    assert [store["location_id"] for store in result["stores"]] == ["near"]
    assert result["stores"][0]["distance_km"] == pytest.approx(11.12, abs=0.01)
    assert result["stores"][0]["live_open_status"] == "unknown"


@pytest.mark.parametrize(
    ("kwargs",),
    [
        ({"latitude": 91, "longitude": 0},),
        ({"latitude": 0, "longitude": 181},),
        ({"latitude": 0, "longitude": 0, "radius_km": -1},),
        ({"latitude": 0, "longitude": 0, "limit": 0},),
    ],
)
def test_store_search_rejects_invalid_coordinates_and_options(kwargs: dict[str, object]) -> None:
    inputs: dict[str, object] = {"latitude": 10, "longitude": 10}
    inputs.update(kwargs)
    with pytest.raises(ValueError):
        find_nearest_stores(**inputs)  # type: ignore[arg-type]


def test_store_search_returns_empty_list_when_no_eligible_store_in_radius() -> None:
    result = find_nearest_stores(
        latitude=0,
        longitude=0,
        radius_km=1,
        locations=[{"active": True, "sales_supported": True, "latitude": 20, "longitude": 20}],
    )
    assert result["stores"] == []
    assert result["count"] == 0
