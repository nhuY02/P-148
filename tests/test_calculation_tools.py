import pytest

from app.config import Settings
from app.nlu.schema import ToolStatus
from app.nlu.schema import IntentResult
from app.templates import reply_for
from app.tools import catalog as legacy_catalog_tools
from app.tools import calculations


@pytest.fixture(autouse=True)
def unconfigured_assumptions(monkeypatch):
    monkeypatch.setattr(calculations, "get_settings", lambda: Settings(_env_file=None))


def test_gasoline_comparison_uses_formula_and_returns_assumptions_and_sources():
    result = calculations.compare_with_gasoline(
        {
            "model_name": "Evo",
            "km_per_month": 300,
            "electricity_vnd_kwh": 4000,
            "gasoline_vnd_liter": 26000,
            "gasoline_liter_per_100km": 2,
        }
    )

    assert result.status is ToolStatus.estimate
    assert result.estimate is True
    assert result.data.totals == {
        "electric_cost_vnd_per_month": 24096,
        "gasoline_cost_vnd_per_month": 156000,
        "savings_vnd_per_month": 131904,
    }
    assert result.data.assumptions["electric_kwh_per_100km"].source.file == "data_v4/structured/energy_profiles.json"
    assert result.data.assumptions["electricity_vnd_kwh"].source.file == "caller_input"
    assert any(source.record_id == "vinfast-evo" for source in result.sources)


def test_missing_assumptions_return_not_configured_instead_of_sample_values():
    result = calculations.compare_with_gasoline({"model_name": "Evo", "km_per_month": 300})
    assert result.status is ToolStatus.not_configured
    assert set(result.assumptions["missing"]) == {
        "electricity_vnd_kwh",
        "gasoline_vnd_liter",
        "gasoline_liter_per_100km",
    }
    installment = calculations.estimate_installment({"model_name": "Evo"})
    assert installment.status is ToolStatus.not_configured
    assert set(installment.assumptions["missing"]) == {
        "installments_down_payment_pct",
        "installments_months",
        "installments_apr",
    }


def test_graph_compatibility_adapter_and_customer_reply_do_not_use_sample_assumptions(monkeypatch):
    monkeypatch.setattr(legacy_catalog_tools, "get_settings", lambda: Settings(_env_file=None))
    result = legacy_catalog_tools.estimate_installment("Evo")
    reply = reply_for(
        IntentResult(intent="installment_info", confidence=1, reason="test", source="rule"),
        {"estimate_installment": result},
    )

    assert result["status"] == "not_configured"
    assert "Chưa thể đưa ra ước tính" in reply
    assert "7.230.000" not in reply


def test_runtime_values_require_source_and_effective_date(monkeypatch):
    unreferenced = Settings(
        _env_file=None,
        electricity_vnd_kwh=3000,
        gasoline_vnd_liter=25000,
        gasoline_liter_per_100km=2,
    )
    monkeypatch.setattr(calculations, "get_settings", lambda: unreferenced)
    result = calculations.compare_with_gasoline({"model_name": "Evo", "km_per_month": 300})
    assert result.status is ToolStatus.not_configured

    referenced = Settings(
        _env_file=None,
        electricity_vnd_kwh=3000,
        gasoline_vnd_liter=25000,
        gasoline_liter_per_100km=2,
        calculation_assumptions_source="approved-assumptions-v1",
        calculation_assumptions_effective_date="2026-10-11",
    )
    monkeypatch.setattr(calculations, "get_settings", lambda: referenced)
    configured = calculations.compare_with_gasoline({"model_name": "Evo", "km_per_month": 300})
    assert configured.status is ToolStatus.estimate
    assumption = configured.data.assumptions["electricity_vnd_kwh"]
    assert assumption.source.file == "approved-assumptions-v1"
    assert assumption.effective_date.isoformat() == "2026-10-11"


def test_installment_zero_apr_has_no_divide_by_zero_and_is_marked_estimate():
    result = calculations.estimate_installment(
        {"model_name": "Evo", "down_payment_pct": 0.3, "months": 12, "apr": 0}
    )

    assert result.status is ToolStatus.estimate
    assert result.data.estimate is True
    assert result.data.totals["vehicle_price_vnd"] == 24_100_000
    assert result.data.totals["down_payment_vnd"] == 7_230_000
    assert result.data.totals["monthly_payment_vnd"] == 1_405_833
    assert result.data.assumptions["apr"].value == 0


def test_ownership_estimate_supports_purchase_and_battery_rental_options():
    purchase = calculations.estimate_ownership_cost(
        {
            "model_name": "Evo",
            "battery_option": "purchase",
            "km_per_month": 300,
            "months": 12,
            "electricity_vnd_kwh": 4000,
        }
    )
    rental = calculations.estimate_ownership_cost(
        {
            "model_name": "Evo",
            "battery_option": "rental",
            "km_per_month": 300,
            "months": 12,
            "electricity_vnd_kwh": 4000,
        }
    )

    assert purchase.status is ToolStatus.estimate
    assert purchase.data.totals["estimated_total_vnd"] == 24_389_152
    assert rental.status is ToolStatus.estimate
    assert rental.data.totals["purchase_price_vnd"] == 18_800_000
    assert rental.data.totals["battery_rental_cost_vnd"] == 2_100_000
    assert any(source.record_id == "battery_rental_2026" for source in rental.sources)
    assert "excludes maintenance" in rental.data.assumptions["scope"].value


@pytest.mark.parametrize(
    "call",
    [
        lambda: calculations.compare_with_gasoline({"model_name": "Evo", "km_per_month": 0, "electricity_vnd_kwh": 3000, "gasoline_vnd_liter": 25000, "gasoline_liter_per_100km": 2}),
        lambda: calculations.compare_with_gasoline({"model_name": "Evo", "km_per_month": -1, "electricity_vnd_kwh": 3000, "gasoline_vnd_liter": 25000, "gasoline_liter_per_100km": 2}),
        lambda: calculations.estimate_installment({"model_name": "Evo", "down_payment_pct": 1, "months": 12, "apr": 0}),
        lambda: calculations.estimate_installment({"model_name": "Evo", "down_payment_pct": 0.3, "months": 0, "apr": 0}),
        lambda: calculations.estimate_installment({"model_name": "Evo", "down_payment_pct": 0.3, "months": 121, "apr": 0}),
        lambda: calculations.estimate_installment({"model_name": "Evo", "down_payment_pct": 0.3, "months": 12, "apr": 6}),
        lambda: calculations.estimate_ownership_cost({"model_name": "Evo", "battery_option": "unknown", "km_per_month": 300, "months": 12, "electricity_vnd_kwh": 3000}),
    ],
)
def test_invalid_domains_return_typed_input_errors(call):
    assert call().status is ToolStatus.error


def test_unknown_model_and_numeric_overflow_fail_closed():
    unknown = calculations.estimate_installment(
        {"model_name": "not a real vehicle", "down_payment_pct": 0.3, "months": 12, "apr": 0}
    )
    overflow = calculations.compare_with_gasoline(
        {
            "model_name": "Evo",
            "km_per_month": 100_000,
            "electricity_vnd_kwh": 1e308,
            "gasoline_vnd_liter": 1e308,
            "gasoline_liter_per_100km": 1e308,
        }
    )
    assert unknown.status is ToolStatus.not_found
    assert overflow.status is ToolStatus.error
