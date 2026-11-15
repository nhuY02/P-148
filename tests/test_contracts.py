"""Focused validation tests for the REQ-01 runtime contracts."""

import pytest
from pydantic import ValidationError

from app.config import CostAssumptions, Settings
from app.nlu.schema import (
    AmountRole,
    ChatPath,
    ChatRequest,
    ChatResponse,
    ExtractedSlots,
    Intent,
    IntentPrediction,
    IntentResult,
    PolicyRecord,
    SourceRef,
    ToolError,
    ToolErrorCode,
    ToolResult,
    ToolStatus,
    VehicleRecord,
)


def test_source_ref_accepts_legacy_id_and_emits_canonical_record_id():
    source = SourceRef(file="vehicles.json", id="VF-1", field="pricing.amount")
    assert source.record_id == "VF-1"
    assert source.model_dump() == {
        "file": "vehicles.json",
        "record_id": "VF-1",
        "field": "pricing.amount",
    }


@pytest.mark.parametrize("payload", [{"file": "", "record_id": "x"}, {"file": "a", "record_id": " "}])
def test_source_ref_rejects_missing_or_blank_provenance(payload):
    with pytest.raises(ValidationError):
        SourceRef.model_validate(payload)


def test_vehicle_and_policy_contracts_preserve_field_level_sources():
    source = {"file": "vehicles.json", "record_id": "VF-1", "field": "price"}
    vehicle = VehicleRecord.model_validate(
        {"vehicle_id": "VF-1", "name": "Evo", "facts": {"price": {"value": 25000000, "unit": "VND", "source": source}}}
    )
    assert vehicle.facts["price"].source.record_id == "VF-1"
    policy = PolicyRecord.model_validate(
        {"policy_id": "P1", "policy_type": "battery", "source_refs": [source]}
    )
    assert policy.source_refs[0].field == "price"
    with pytest.raises(ValidationError):
        PolicyRecord(policy_id="P1", policy_type="battery", effective_from="2025-02-01", effective_to="2025-01-01")


def test_extracted_slots_use_explicit_amount_role_units_and_numeric_bounds():
    slots = ExtractedSlots(amount_candidate_million=8.5, amount_role=AmountRole.per_month, budget_kind="per_month")
    assert slots.amount_candidate_million == 8.5
    assert slots.budget_kind.value == "per_month"
    with pytest.raises(ValidationError):
        ExtractedSlots(amount_candidate_million=-1)
    with pytest.raises(ValidationError):
        ExtractedSlots(amount_candidate_million="không rõ")


def test_intent_prediction_and_existing_intent_result_validate():
    prediction = IntentPrediction(
        intent=Intent.compare_vehicles,
        confidence=0.72,
        probabilities={Intent.compare_vehicles: 0.8, Intent.unclear: 0.2},
    )
    assert prediction.intent is Intent.compare_vehicles
    assert prediction.confidence != prediction.probabilities[prediction.intent]
    with pytest.raises(ValidationError):
        IntentPrediction(intent="unknown", confidence=1)
    with pytest.raises(ValidationError):
        IntentPrediction(
            intent="unclear",
            confidence=0.2,
            probabilities={"unclear": 0.2, "compare_vehicles": 0.8},
        )
    with pytest.raises(ValidationError):
        IntentPrediction(
            intent="unclear",
            confidence=0.5,
            probabilities={"unclear": 0.5, "smalltalk": 0.3},
        )
    # Keep the classifier's existing JSON shape intact for the current OpenAI adapter.
    result = IntentResult.model_validate(
        {"intent": "vehicle_info", "slots": {"model": "Evo"}, "confidence": 0.9, "reason": "match", "source": "llm"}
    )
    assert result.slots.model == "Evo"


def test_tool_result_requires_typed_errors_and_estimate_metadata():
    with pytest.raises(ValidationError):
        ToolResult[int](status=ToolStatus.success)
    with pytest.raises(ValidationError):
        ToolResult[int](status=ToolStatus.error)
    failure = ToolResult[int](
        status=ToolStatus.error,
        error=ToolError(code=ToolErrorCode.timeout, message="Timed out", retryable=True),
    )
    assert failure.error.code is ToolErrorCode.timeout
    estimate = ToolResult[int](status=ToolStatus.estimate, data=12, estimate=True, inputs={"km": 100}, assumptions={"rate": 1})
    assert estimate.estimate and estimate.assumptions["rate"] == 1


def test_chat_api_contracts_reject_blank_values_and_invalid_enums():
    with pytest.raises(ValidationError):
        ChatRequest(session_id="s", message="  ")
    response = ChatResponse(reply="Đây là câu trả lời", path=ChatPath.rule, latency_ms=1.2)
    assert response.path is ChatPath.rule
    with pytest.raises(ValidationError):
        ChatResponse(reply="x", path="other", latency_ms=-1)


def test_cost_assumptions_validate_and_are_derived_from_settings():
    cfg = Settings(_env_file=None)
    assert cfg.cost_assumptions is None
    configured = Settings(
        _env_file=None,
        electricity_vnd_kwh=3000,
        gasoline_vnd_liter=25000,
        gasoline_liter_per_100km=2.2,
        gasoline_compare_km_per_month=300,
        installments_down_payment_pct=0.3,
        installments_months=12,
        installments_apr=0,
        calculation_assumptions_source="approved assumptions register",
        calculation_assumptions_effective_date="2026-10-11",
    )
    assumptions = configured.cost_assumptions
    assert assumptions is not None
    assert assumptions.electricity_vnd_kwh == configured.electricity_vnd_kwh
    with pytest.raises(ValidationError):
        CostAssumptions(
            electricity_vnd_kwh=0,
            gasoline_vnd_liter=25000,
            gasoline_liter_per_100km=2.2,
            gasoline_compare_km_per_month=300,
            installments_down_payment_pct=0.3,
            installments_months=12,
            installments_apr=0,
            source_reference="approved assumptions register",
            effective_date="2026-10-11",
        )
