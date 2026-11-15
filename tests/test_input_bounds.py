"""Boundary and bypass checks use isolated SQLite only; never create real leads."""
import math

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.input_validation import LIMITS, bounded_number
from app.api.calculators_routes import CostRequest, InstallmentRequest
from app.api.leads_routes import LeadCreateBody, validate_financial_lead
from app.agent.tool_calling.energy_comparison import EnergyComparisonInput
from app.agent.tool_calling.finance import FinanceOptionsInput, prepare_options
from app.main import app, RecommendationBody
from app.tools.cost_calculator import calculate_operating_cost
from app.tools.installment_calculator import calculate_installment
from tests.test_native_finance_flow import finance_db  # noqa: F401 - shared pytest fixture

COST = {"vehicle_id": "vinfast-amio-s2", "daily_distance_km": 30, "charging_mode": "home"}
COST_BOUNDS = [
    ("daily_distance_km", "daily_km_max"),
    ("electricity_price_vnd_per_kwh", "electricity_price_max"),
    ("gasoline_price_vnd_per_liter", "gasoline_price_max"),
    ("gas_consumption_l_per_100km", "gas_consumption_max"),
]


@pytest.mark.parametrize("field,key", COST_BOUNDS)
@pytest.mark.parametrize("invalid", [0, -1, "above"])
def test_cost_api_and_core_reject_outside_supported_ranges(field, key, invalid):
    value = LIMITS[key] + 1 if invalid == "above" else invalid
    payload = {**COST, field: value}
    with TestClient(app) as client:
        assert client.post("/api/v1/tools/cost/estimate", json=payload).status_code == 422
    with pytest.raises(ValueError):
        calculate_operating_cost(**payload)


@pytest.mark.parametrize("field,key", COST_BOUNDS)
def test_cost_upper_bound_is_supported_and_warns(field, key):
    payload = {**COST, field: LIMITS[key]}
    with TestClient(app) as client:
        response = client.post("/api/v1/tools/cost/estimate", json=payload)
    assert response.status_code == 200
    assert response.json()["warnings"]
    assert math.isfinite(response.json()["electricity_cost_per_month_vnd"])


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -float("inf"), True])
def test_core_rejects_non_finite_or_boolean_numbers(value):
    with pytest.raises(ValueError):
        bounded_number("value", value, 1000)


@pytest.mark.parametrize("model,payload,field", [
    (CostRequest, COST, "daily_distance_km"),
    (InstallmentRequest, {"vehicle_price_vnd": 20_000_000, "down_payment_vnd": 0, "months": 6, "annual_interest_rate_percent": 0}, "vehicle_price_vnd"),
    (LeadCreateBody, {"vehicle_id": "vinfast-amio"}, "amount_vnd"),
    (RecommendationBody, {}, "budget_vnd"),
])
def test_public_schemas_reject_non_finite_values(model, payload, field):
    for value in [float("nan"), float("inf"), -float("inf")]:
        with pytest.raises(ValidationError):
            model.model_validate({**payload, field: value})


def test_estimate_price_cap_and_zero_interest_remain_valid():
    payload = {"vehicle_price_vnd": LIMITS["vehicle_price_max"], "down_payment_vnd": 0,
               "months": 6, "annual_interest_rate_percent": 0}
    assert calculate_installment(**payload)["monthly_payment_vnd"] > 0
    with pytest.raises(ValueError):
        calculate_installment(**{**payload, "vehicle_price_vnd": LIMITS["vehicle_price_max"] + 1})
    with TestClient(app) as client:
        assert client.post("/api/v1/tools/installment/estimate", json={**payload, "vehicle_price_vnd": LIMITS["vehicle_price_max"] + 1}).status_code == 422


def test_raw_infinite_json_and_wrong_numeric_types_are_422_instead_of_server_error():
    with TestClient(app) as client:
        for raw in ['1e1000', '-1e1000', 'true', '"30"']:
            response = client.post("/api/v1/tools/cost/estimate",
                content='{"vehicle_id":"vinfast-amio-s2","charging_mode":"home","daily_distance_km":' + raw + '}',
                headers={"Content-Type": "application/json"})
            assert response.status_code == 422
            assert "input" not in response.json()["detail"][0]


@pytest.mark.parametrize("field", ["daily_km", "budget_vnd"])
@pytest.mark.parametrize("value", [-1, 0, 10**15])
def test_recommendation_endpoint_rejects_invalid_numbers(field, value):
    with TestClient(app) as client:
        assert client.post("/api/v1/recommendations", json={field: value}).status_code == 422


@pytest.mark.parametrize("ids", [[], ["vinfast-amio"], ["vinfast-amio"] * 2, [str(i) for i in range(11)]])
def test_compare_endpoint_bounds_and_duplicates(ids):
    with TestClient(app) as client:
        assert client.post("/api/v1/vehicles/compare", json={"vehicle_ids": ids}).status_code == 422


@pytest.fixture
def lead_client(finance_db):
    from app.api.deps import require_user, get_db
    from app.persistence import UserRow
    factory, notify = finance_db
    def db_override():
        with factory() as db:
            yield db
    def user_override():
        with factory() as db:
            return db.get(UserRow, "buyer")
    previous = dict(app.dependency_overrides)
    app.dependency_overrides[get_db] = db_override
    app.dependency_overrides[require_user] = user_override
    try:
        with TestClient(app) as client:
            yield client, factory, notify
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous)


@pytest.mark.parametrize("changes", [
    {"kind": "deposit", "amount_vnd": 0},
    {"kind": "deposit", "amount_vnd": 11_600_001},
    {"kind": "installment", "amount_vnd": 11_600_000, "months": 12},
    {"kind": "installment", "amount_vnd": 1_000_000, "months": 1},
    {"kind": "installment", "amount_vnd": 1_000_000, "months": 120},
    {"kind": "installment", "amount_vnd": 1_000_000},
    {"kind": "installment", "amount_vnd": 1_000_000, "months": 12, "estimated_monthly_payment_vnd": 100_000_000},
    {"kind": "unknown", "amount_vnd": 1},
    {"kind": "installment", "amount_vnd": 1_000_000, "months": 12, "monthly_income_vnd": LIMITS["income_max"] + 1},
])
def test_invalid_leads_cannot_bypass_ui_or_create_data(lead_client, changes):
    from app.persistence import LeadRow
    client, factory, notify = lead_client
    response = client.post("/api/v1/leads", json={"vehicle_id": "vinfast-amio",
        "customer_name": "Synthetic Buyer", "customer_phone": "0901234567", **changes})
    assert response.status_code == 422
    with factory() as db:
        assert db.query(LeadRow).count() == 0
    assert notify.await_count == 0


def test_boundary_leads_still_persist_in_test_database(lead_client):
    client, factory, notify = lead_client
    common = {"vehicle_id": "vinfast-amio", "customer_name": "Synthetic Buyer", "customer_phone": "0901234567"}
    assert client.post("/api/v1/leads", json={**common, "kind": "deposit", "amount_vnd": 11_600_000}).status_code == 200
    response = client.post("/api/v1/leads", json={**common, "kind": "installment", "amount_vnd": 0,
        "months": 60, "monthly_income_vnd": 200_000_000})
    assert response.status_code == 200
    assert response.json()["warnings"]
    assert notify.await_count == 2


def test_missing_catalog_price_does_not_allow_unchecked_deposit(monkeypatch):
    from app.api import leads_routes
    monkeypatch.setattr(leads_routes, "catalog", lambda: [{"vehicle_id": "unknown-price"}])
    with pytest.raises(HTTPException) as error:
        validate_financial_lead(LeadCreateBody(kind="deposit", vehicle_id="unknown-price", amount_vnd=1))
    assert error.value.status_code == 422


def test_chat_tools_share_limits_and_catalog_deposit_validation():
    from app.tools.catalog import VehicleSearchInput, CompareInput
    from app.tools.read_only import SearchVehiclesInput
    with pytest.raises(ValidationError):
        EnergyComparisonInput(daily_distance_km=LIMITS["daily_km_max"] + 1)
    with pytest.raises(ValidationError):
        FinanceOptionsInput(monthly_income_vnd=LIMITS["income_max"] + 1)
    with pytest.raises(ValueError):
        prepare_options(kind="deposit", model_name="Amio", deposit_amount_vnd=11_600_001)
    options = prepare_options(kind="deposit", model_name="Amio", deposit_amount_vnd=11_600_000)
    assert options["status"] == "ok"
    assert prepare_options(model_name="Amio", monthly_income_vnd=200_000_000)["warnings"]
    for model in [VehicleSearchInput, SearchVehiclesInput]:
        with pytest.raises(ValidationError):
            model(daily_km=LIMITS["daily_km_max"] + 1)
    with pytest.raises(ValidationError):
        CompareInput(models=["Amio", "AMIO"])
