"""Frozen public contracts for the greenfield Agent V2 runtime."""

# cho phép ghi chú kiểu dữ liệu (type hinting) một cách linh hoạt hơn trong python.
from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

AGENT_CORE_CONTRACT_VERSION = "2.0"


class ContractModel(BaseModel):
    model_config = ConfigDict(extra="forbid", use_enum_values=True)


class ScopeKind(StrEnum):
    SUPPORTED_CATALOG = "supported_catalog"
    COMMON_DOMAIN = "common_domain"
    UNSUPPORTED_ENTITY = "unsupported_entity"
    OUT_OF_DOMAIN = "out_of_domain"


class Answerability(StrEnum):
    ANSWERABLE = "answerable"
    PARTIALLY_ANSWERABLE = "partially_answerable"
    NEED_CLARIFICATION = "need_clarification"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    RISKY = "risky"


class QueryClass(StrEnum):
    VEHICLE_FACT = "vehicle_fact"
    RECOMMENDATION = "recommendation"
    COMPARISON = "comparison"
    POLICY = "policy"
    SAFETY = "safety"
    HOW_TO = "how_to"
    FAQ = "faq"
    CALCULATION = "calculation"
    CHITCHAT = "chitchat"
    OTHER = "other"


class RetrievalNeed(StrEnum):
    STRUCTURED = "structured"
    POLICY = "policy"
    VEHICLE_RAG = "vehicle_rag"
    COMMON_RAG = "common_rag"
    TOOL = "tool"


class EntityRef(ContractModel):
    raw_text: str
    entity_type: str
    normalized_id: str | None = None
    supported: bool = False


class ScopeDecision(ContractModel):
    scope: ScopeKind
    answerability: Answerability
    query_class: QueryClass
    entities: list[EntityRef] = Field(default_factory=list)
    supported_vehicle_ids: list[str] = Field(default_factory=list)
    unsupported_entities: list[str] = Field(default_factory=list)
    retrieval_needs: list[RetrievalNeed] = Field(default_factory=list)
    premise_flags: list[str] = Field(default_factory=list)
    clarification_question: str | None = None
    reason: str | None = None
    confidence: float = Field(ge=0, le=1)


class EvidenceKind(StrEnum):
    STRUCTURED = "structured"
    POLICY = "policy"
    RAG = "rag"
    TOOL = "tool"


class EvidenceItem(ContractModel):
    evidence_id: str
    kind: EvidenceKind
    claim_key: str
    vehicle_id: str | None = None
    configuration_id: str | None = None
    value: Any = None
    text: str | None = None
    evidence_level: str
    source_id: str | None = None
    source_title: str | None = None
    source_url: str | None = None
    effective_from: str | None = None
    effective_to: str | None = None
    confidence: float = Field(default=1.0, ge=0, le=1)


class EvidenceBundle(ContractModel):
    items: list[EvidenceItem] = Field(default_factory=list)
    unresolved_claims: list[str] = Field(default_factory=list)
    contradictions: list[str] = Field(default_factory=list)
    sufficient_for_answer: bool = False


class ResponseMode(StrEnum):
    FAQ_TEMPLATE = "faq_template"
    GROUNDED_GENERATION = "grounded_generation"
    UNSUPPORTED = "unsupported"
    CLARIFICATION = "clarification"
    SAFE_GENERAL = "safe_general"
    TOOL_RESULT = "tool_result"


class AnswerBlock(ContractModel):
    block_type: str
    text: str
    evidence_ids: list[str] = Field(default_factory=list)


class ResponseDraft(ContractModel):
    mode: ResponseMode
    blocks: list[AnswerBlock] = Field(default_factory=list)
    caveats: list[str] = Field(default_factory=list)


class GroundingResult(ContractModel):
    passed: bool
    unsupported_claims: list[str] = Field(default_factory=list)
    invalid_evidence_ids: list[str] = Field(default_factory=list)
    wrong_applicability_claims: list[str] = Field(default_factory=list)


class SourceCitation(ContractModel):
    source_id: str
    title: str
    url: str | None = None
    effective_from: str | None = None
    effective_to: str | None = None


class SuggestedAction(ContractModel):
    action_id: str
    label: str
    prompt: str
    action_type: str = "send_message"


class AgentResponse(ContractModel):
    message: str
    sources: list[SourceCitation] = Field(default_factory=list)
    suggestions: list[SuggestedAction] = Field(default_factory=list)
    scope: str | None = None
    response_mode: str | None = None
    runtime: dict[str, Any] = Field(default_factory=dict)


class ConversationContext(ContractModel):
    conversation_id: str | None = None
    recent_turns: list[dict[str, Any]] = Field(default_factory=list)
    active_vehicle_ids: list[str] = Field(default_factory=list)
    customer_profile: dict[str, Any] = Field(default_factory=dict)
    pending_question: str | None = None


"""
file này là bản contract chung quy định cho toàn bộ hệ thống AI Agent.
File thực hiện:
+ Định nghĩa sẵn các khuôn mẫu dữ liệu (như thông tin người dùng, loại câu hỏi, quyết định của AI) để đảm bảo các bộ phận khác nhau trong chương trình luôn giao tiếp với nhau thống nhất.

"""