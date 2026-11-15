"""Validated domain and API contracts used by the app runtime.

Keep these public shapes independent of provider SDKs and raw Data V4 layout.
Provider/data adapters translate their formats into these contracts.
"""

from __future__ import annotations

from datetime import date
from enum import StrEnum
from typing import Any, Generic, TypeVar

from pydantic import (
    AliasChoices,
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


class Intent(StrEnum):
    recommend_vehicle = "recommend_vehicle"
    compare_vehicles = "compare_vehicles"
    compare_with_gasoline = "compare_with_gasoline"
    vehicle_info = "vehicle_info"
    battery_policy = "battery_policy"
    cost_estimate = "cost_estimate"
    installment_info = "installment_info"
    installment_request = "installment_request"
    deposit_request = "deposit_request"
    find_showroom = "find_showroom"
    complaint = "complaint"
    smalltalk = "smalltalk"
    out_of_scope = "out_of_scope"
    unclear = "unclear"


class ResultSource(StrEnum):
    rule = "rule"
    jev = "jev"
    llm = "llm"
    mock = "mock"


class UserType(StrEnum):
    HSSV = "HSSV"
    NGUOI_DI_LAM = "NGUOI_DI_LAM"
    SHIPPER = "SHIPPER"


class AmountRole(StrEnum):
    unknown = "unknown"
    purchase = "purchase"
    per_month = "per_month"
    deposit = "deposit"
    other = "other"


class BudgetKind(StrEnum):
    purchase = "purchase"
    per_month = "per_month"


class Need(StrEnum):
    MUAXE = "MUAXE"
    TRAGOP = "TRAGOP"
    DATCOC = "DATCOC"
    THUEPIN = "THUEPIN"
    DOIPIN = "DOIPIN"
    SO_SANH_XE_DIEN_XANG = "SO_SANH_XE_DIEN_XANG"
    XE_BAN_CHAY = "XE_BAN_CHAY"


class ChatPath(StrEnum):
    faq = "faq"
    rule = "rule"
    jev_ask = "jev_ask"
    llm = "llm"


class ToolStatus(StrEnum):
    success = "success"
    estimate = "estimate"
    not_found = "not_found"
    ambiguous = "ambiguous"
    unavailable = "unavailable"
    not_configured = "not_configured"
    error = "error"


class ToolErrorCode(StrEnum):
    invalid_input = "invalid_input"
    permission_denied = "permission_denied"
    not_found = "not_found"
    ambiguous = "ambiguous"
    timeout = "timeout"
    unavailable = "unavailable"
    not_configured = "not_configured"
    schema_invalid = "schema_invalid"
    computation_error = "computation_error"
    internal_error = "internal_error"


class SourceRef(BaseModel):
    """A stable reference to a source record and, when known, its field.

    `id` is accepted as a validation alias for existing app tool payloads;
    `record_id` is the canonical contract field.
    """

    model_config = ConfigDict(extra="forbid", populate_by_name=True, frozen=True)

    file: str = Field(min_length=1, max_length=300)
    record_id: str = Field(
        min_length=1,
        max_length=200,
        validation_alias=AliasChoices("record_id", "id"),
    )
    field: str | None = Field(default=None, min_length=1, max_length=200)

    @field_validator("file", "record_id", "field")
    @classmethod
    def reject_blank_source_parts(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("Source references must not be blank")
        return value


ValueT = TypeVar("ValueT")


class SourcedValue(BaseModel, Generic[ValueT]):
    model_config = ConfigDict(extra="forbid")

    value: ValueT
    source: SourceRef
    unit: str | None = Field(default=None, min_length=1, max_length=40)
    estimate: bool = False


class VehicleRecord(BaseModel):
    """Minimal normalized vehicle record; `facts` retain per-field evidence."""

    model_config = ConfigDict(extra="forbid")

    vehicle_id: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=200)
    status: str | None = Field(default=None, max_length=50)
    facts: dict[str, SourcedValue[Any]] = Field(default_factory=dict)


class PolicyRecord(BaseModel):
    """Normalized policy metadata and facts without assuming policy semantics."""

    model_config = ConfigDict(extra="forbid")

    policy_id: str = Field(min_length=1, max_length=150)
    policy_type: str = Field(min_length=1, max_length=100)
    effective_from: date | None = None
    effective_to: date | None = None
    facts: dict[str, SourcedValue[Any]] = Field(default_factory=dict)
    source_refs: list[SourceRef] = Field(default_factory=list)
    evidence_source_ids: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_effective_window(self) -> PolicyRecord:
        if self.effective_from and self.effective_to and self.effective_to < self.effective_from:
            raise ValueError("effective_to must be on or after effective_from")
        return self


class IntentSlots(BaseModel):
    model_config = ConfigDict(extra="ignore")

    user_type: UserType | None = None
    budget_million: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    daily_km: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    color: str | None = None
    preferences: list[str] = Field(default_factory=list)
    models: list[str] = Field(default_factory=list)
    exclude_models: list[str] = Field(default_factory=list)
    model: str | None = None
    location: str | None = None
    problem: str | None = None


class AmountCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    value_million: float = Field(ge=0, allow_inf_nan=False)
    raw_text: str = Field(min_length=1, max_length=80)
    role: AmountRole = AmountRole.unknown
    budget_kind: BudgetKind | None = None


class ExtractedSlots(BaseModel):
    """Structured conversation slots, distinct from classifier-generated text."""

    model_config = ConfigDict(extra="forbid")

    user_type: UserType | None = None
    amount_candidate_million: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    amount_candidates: list[AmountCandidate] = Field(default_factory=list)
    amount_role: AmountRole = AmountRole.unknown
    budget_million: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    budget_kind: BudgetKind | None = None
    deposit_amount_million: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    daily_km: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    color: str | None = None
    preferences: list[str] = Field(default_factory=list)
    needs: list[Need] = Field(default_factory=list)
    models: list[str] = Field(default_factory=list)
    model: str | None = None
    location: str | None = None
    problem: str | None = None


class IntentPrediction(BaseModel):
    """Classifier output only: intent labels and scores, with no generated slots/text."""

    model_config = ConfigDict(extra="forbid")

    intent: Intent
    confidence: float = Field(ge=0, le=1, allow_inf_nan=False)
    probabilities: dict[Intent, float] = Field(min_length=1)

    @field_validator("probabilities")
    @classmethod
    def validate_probability_scores(cls, scores: dict[Intent, float]) -> dict[Intent, float]:
        if any(not 0 <= score <= 1 for score in scores.values()):
            raise ValueError("Intent probabilities must be between 0 and 1")
        if abs(sum(scores.values()) - 1.0) > 1e-3:
            raise ValueError("Intent probabilities must sum to 1")
        return scores

    @model_validator(mode="after")
    def selected_intent_matches_scores(self) -> IntentPrediction:
        if self.probabilities:
            if self.intent not in self.probabilities:
                raise ValueError("The selected intent must have a probability score")
            top_score = max(self.probabilities.values())
            if self.probabilities[self.intent] != top_score:
                raise ValueError("The selected intent must be a highest-scoring intent")
        return self


class UserTypePrediction(BaseModel):
    """Jev result for resolving an audience slot requested by the workflow."""

    model_config = ConfigDict(extra="forbid")

    user_type: UserType | None
    confidence: float = Field(ge=0, le=1, allow_inf_nan=False)
    probabilities: dict[str, float] = Field(min_length=4, max_length=4)

    @model_validator(mode="after")
    def validate_distribution(self) -> UserTypePrediction:
        expected = {item.value for item in UserType} | {"unclear"}
        if set(self.probabilities) != expected:
            raise ValueError("User-type probabilities must cover all choices")
        if any(not 0 <= score <= 1 for score in self.probabilities.values()):
            raise ValueError("User-type probabilities must be between 0 and 1")
        if abs(sum(self.probabilities.values()) - 1.0) > 1e-3:
            raise ValueError("User-type probabilities must sum to 1")
        selected = self.user_type.value if self.user_type is not None else "unclear"
        if self.probabilities[selected] != max(self.probabilities.values()):
            raise ValueError("The selected user type must be a highest-scoring choice")
        return self

class IntentResult(BaseModel):
    """Runtime routing result. Slot values remain separate from classifier scores."""

    model_config = ConfigDict(extra="forbid")

    intent: Intent
    slots: IntentSlots = Field(default_factory=IntentSlots)
    confidence: float = Field(ge=0, le=1)
    missing: list[str] = Field(default_factory=list)
    reason: str
    source: ResultSource = ResultSource.llm


class ConversationState(BaseModel):
    model_config = ConfigDict(extra="ignore")

    session_id: str = Field(min_length=1, max_length=100)
    runtime: str | None = None
    state_version: int = 1
    native_memory: dict[str, Any] = Field(default_factory=dict)
    slots: dict[str, Any] = Field(default_factory=dict)
    last_models: list[str] = Field(default_factory=list)
    history: list[dict[str, str]] = Field(default_factory=list)
    pending_clarification: dict[str, Any] | None = None
    pending_handoff: str | None = None
    total_cost_usd: float = Field(default=0, ge=0, allow_inf_nan=False)
    total_model_calls: int = Field(default=0, ge=0)


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str = Field(min_length=1, max_length=100)
    message: str = Field(min_length=1, max_length=5000)

    @field_validator("session_id", "message")
    @classmethod
    def reject_whitespace_only(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Value must not be blank")
        return value


class ChatResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reply: str = Field(min_length=1)
    path: ChatPath
    intent: Intent | None = None
    mask: int | None = Field(default=None, ge=0, le=15)
    needs_handoff: bool = False
    ticket_id: str | None = None
    used_tools: list[str] = Field(default_factory=list)
    sources: list[SourceRef] = Field(default_factory=list)
    cost_usd: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    latency_ms: float = Field(ge=0, allow_inf_nan=False)


class ToolError(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: ToolErrorCode
    message: str = Field(min_length=1, max_length=500)
    retryable: bool = False


class ToolResult(BaseModel, Generic[ValueT]):
    model_config = ConfigDict(extra="forbid")

    status: ToolStatus
    data: ValueT | None = None
    sources: list[SourceRef] = Field(default_factory=list)
    inputs: dict[str, Any] = Field(default_factory=dict)
    assumptions: dict[str, Any] = Field(default_factory=dict)
    estimate: bool = False
    error: ToolError | None = None

    @model_validator(mode="after")
    def validate_status_payload(self) -> ToolResult[ValueT]:
        if self.status in (ToolStatus.success, ToolStatus.estimate) and self.data is None:
            raise ValueError("Successful tool results must include data")
        if self.status in (
            ToolStatus.not_found,
            ToolStatus.ambiguous,
            ToolStatus.unavailable,
            ToolStatus.not_configured,
            ToolStatus.error,
        ) and self.data is not None:
            raise ValueError("Unsuccessful tool results must not include data")
        if self.status == ToolStatus.error and self.error is None:
            raise ValueError("Error tool results must include a typed error")
        if self.status == ToolStatus.estimate and not self.estimate:
            raise ValueError("Estimate status requires estimate=true")
        return self
