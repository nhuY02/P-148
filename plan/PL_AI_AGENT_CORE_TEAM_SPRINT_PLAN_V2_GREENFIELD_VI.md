# Kế hoạch AI Agent V2 — Greenfield Rebuild cho Team 4 người

**Project:** AI_Agent_VF_X / P-148  
**Quyết định kiến trúc:** Xây lại **toàn bộ Agent subsystem từ đầu** trên nền **Data v4**, không tiếp tục vá/cứu luồng Agent V1.  
**Mục tiêu của tài liệu này:** Là tài liệu chính thức để 4 thành viên A/B/C/D làm song song, test độc lập, merge ít conflict và ghép lại thành một Agent hoàn chỉnh.

---

# 1. Quyết định chiến lược đã chốt

## 1.1. Đập Agent cũ, không đập toàn bộ project

Giữ:

```text
- FastAPI/API infrastructure
- authentication
- SQLAlchemy/DB
- ConversationService / persistence
- frontend ngoài phần chat UX cần chỉnh
- Data v4 canonical structured data
- Data v4 Vietnamese RAG
- source registry / provenance / conflict decisions
- deterministic business tools sau khi tách khỏi Agent cũ
```

Xóa/xây lại:

```text
- src/agents/** cũ
- src/guardrails/** cũ
- LangGraph topology cũ
- planner/writer/reviewer/repair chain cũ
- AgentState cũ
- old response nodes
- old prompt chain
- legacy Agent mode
- Data v3 runtime compatibility trong Agent V2
```

> **Git history là rollback. Không giữ một Agent legacy sống song song chỉ vì sợ xóa code.**

---

# 2. Data policy

## 2.1. Agent V2 chỉ dùng Data v4

Agent V2 không còn logic:

```text
DATA_VERSION=v3|v4
```

Agent V2 chỉ chạy:

```text
data_v4/
```

Không cho bất kỳ module A/B/C/D nào đọc Data v3.

## 2.2. Data v4 được freeze ở mức canonical

Không tự ý sửa:

- vehicle IDs;
- configuration IDs;
- policy IDs;
- source IDs;
- enums;
- structured facts;
- provenance;
- effective dates;
- conflict resolution;
- unknown/null semantics;
- Vietnamese RAG corpus.

Nếu phát hiện data gap:
- ghi `INSUFFICIENT_EVIDENCE`;
- đưa vào backlog;
- không tự đi web bổ sung trong sprint này.

---

# 3. Cây thư mục Agent V2 chính thức

Dùng namespace mới `src/agent/` để tránh import nhầm code legacy.

```text
src/
  agent/
    __init__.py

    contracts.py                 # P0 contract chung, READ-ONLY sau khi freeze

    state.py                     # D
    graph.py                     # D
    orchestrator.py              # D

    scope/                       # A ONLY
      __init__.py
      service.py
      entity_resolver.py
      premise.py
      rules.py
      semantic_classifier.py

    evidence/                    # B ONLY
      __init__.py
      service.py
      structured.py
      policy.py
      rag.py
      citation.py
      applicability.py

    response/                    # C ONLY
      __init__.py
      faq.py
      writer.py
      templates.py
      suggestions.py
      style.py

    grounding/                   # D ONLY
      __init__.py
      guard.py
      claim_rules.py
      fallback.py

    llm/                         # D ONLY
      __init__.py
      gateway.py
      policy.py
      telemetry.py

  tools/                         # shared deterministic tools
    cost_calculator.py
    installment_calculator.py
    store_locator.py
    recommendation.py
    vehicle_compare.py
    handoff.py

  services/
    data_repository.py           # Data-v4-only
    vehicle_service.py
    conversation_service.py
    recommendation_service.py

  rag/                           # B owns retrieval implementation
    loader.py
    retriever.py
    vector_store.py
    reranker.py
    embeddings.py
```

---

# 4. Luồng Agent V2 chính thức

```text
POST /chat
  ↓
ConversationService.load()
  ↓
AgentOrchestrator.respond()                         [D]
  ↓
normalize context/state                            [D]
  ↓
ScopeService.classify()                            [A]
  ↓
routing decision                                   [D]

  ├─ FAQ exact / unsupported / obvious OOD
  │      ↓
  │   deterministic response path                  [C]
  │
  ├─ clarification
  │      ↓
  │   clarification response                       [C]
  │
  └─ answerable / partially answerable
         ↓
      EvidenceService.collect()                    [B]
         ↓
      ResponseWriter.compose()                     [C]
         ↓
      GroundingGuard.validate()                    [D]
         ↓
      CitationService.build()                      [B]
         ↓
      SuggestionService.build()                    [C]
         ↓
      AgentResponse                                [D]
  ↓
ConversationService.save()
```

---

# 5. Interface contract chung — P0 bắt buộc

File duy nhất:

```text
src/agent/contracts.py
```

Sau khi freeze:

```python
AGENT_CORE_CONTRACT_VERSION = "2.0"
```

A/B/C/D không được tự rename/remove/change semantics.

---

# 6. P0 types bắt buộc

## 6.1. Scope

```python
from enum import StrEnum
from pydantic import BaseModel, Field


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


class EntityRef(BaseModel):
    raw_text: str
    entity_type: str
    normalized_id: str | None = None
    supported: bool = False


class ScopeDecision(BaseModel):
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
    confidence: float
```

---

## 6.2. Evidence

```python
class EvidenceKind(StrEnum):
    STRUCTURED = "structured"
    POLICY = "policy"
    RAG = "rag"
    TOOL = "tool"


class EvidenceItem(BaseModel):
    evidence_id: str
    kind: EvidenceKind

    claim_key: str

    vehicle_id: str | None = None
    configuration_id: str | None = None

    value: object | None = None
    text: str | None = None

    evidence_level: str

    source_id: str | None = None
    source_title: str | None = None
    source_url: str | None = None

    effective_from: str | None = None
    effective_to: str | None = None

    confidence: float


class EvidenceBundle(BaseModel):
    items: list[EvidenceItem] = Field(default_factory=list)

    unresolved_claims: list[str] = Field(default_factory=list)
    contradictions: list[str] = Field(default_factory=list)

    sufficient_for_answer: bool
```

---

## 6.3. Response

```python
class ResponseMode(StrEnum):
    FAQ_TEMPLATE = "faq_template"
    GROUNDED_GENERATION = "grounded_generation"
    UNSUPPORTED = "unsupported"
    CLARIFICATION = "clarification"
    SAFE_GENERAL = "safe_general"
    TOOL_RESULT = "tool_result"


class AnswerBlock(BaseModel):
    block_type: str
    text: str
    evidence_ids: list[str] = Field(default_factory=list)


class ResponseDraft(BaseModel):
    mode: ResponseMode
    blocks: list[AnswerBlock] = Field(default_factory=list)
    caveats: list[str] = Field(default_factory=list)
```

---

## 6.4. Grounding

```python
class GroundingResult(BaseModel):
    passed: bool
    unsupported_claims: list[str] = Field(default_factory=list)
    invalid_evidence_ids: list[str] = Field(default_factory=list)
    wrong_applicability_claims: list[str] = Field(default_factory=list)
```

---

## 6.5. Final response

```python
class SourceCitation(BaseModel):
    source_id: str
    title: str
    url: str | None = None
    effective_from: str | None = None
    effective_to: str | None = None


class SuggestedAction(BaseModel):
    action_id: str
    label: str
    prompt: str
    action_type: str = "send_message"


class AgentResponse(BaseModel):
    message: str

    sources: list[SourceCitation] = Field(default_factory=list)
    suggestions: list[SuggestedAction] = Field(default_factory=list)

    scope: str | None = None
    response_mode: str | None = None

    runtime: dict = Field(default_factory=dict)
```

---

# 7. Context chung giữa các module

Không truyền raw dict tùy ý.

Tạo typed context dùng chung, ví dụ:

```python
class ConversationContext(BaseModel):
    conversation_id: str | None = None

    recent_turns: list[dict] = Field(default_factory=list)

    active_vehicle_ids: list[str] = Field(default_factory=list)

    customer_profile: dict = Field(default_factory=dict)

    pending_question: str | None = None
```

Quy tắc:

- A được đọc context.
- B được đọc context nhưng không tự thay đổi.
- C được đọc context nhưng không ghi facts mới.
- D là owner của state merge/persistence.

---

# 8. Import boundary — bắt buộc để không conflict

## A được import

```text
src.agent.contracts
src.services.data_repository  # chỉ catalog ID/alias helper nếu cần
src.agent.llm.gateway         # thông qua public helper semantic classification
```

A không được import B/C internals.

---

## B được import

```text
src.agent.contracts
src.services.data_repository
src.rag.*
src.tools.*
```

B không được import C.

---

## C được import

```text
src.agent.contracts
src.agent.llm.gateway
```

C không được import:

```text
src.services.data_repository
src.rag
src.agent.evidence internals
```

`EvidenceBundle` là toàn bộ factual truth mà C được phép biết.

---

## D được import

D chỉ gọi public APIs:

```text
A: classify_scope
B: collect_evidence / build_citations
C: match_faq / compose_response / build_suggestions
```

D không sửa logic bên trong A/B/C sau khi owner bắt đầu làm.

---

# 9. Người A — Scope / Entity / Premise / Answerability

## 9.1. Mục tiêu

A trả lời duy nhất câu hỏi:

> “User đang hỏi gì, đang nói về entity nào, câu đó có nằm trong phạm vi không, và có thể trả lời tới mức nào?”

A không trả lời khách.

---

## 9.2. Files ownership

```text
src/agent/scope/**
tests/agent_v2/scope/**
```

---

## 9.3. Public API bắt buộc

```python
async def classify_scope(
    message: str,
    context: ConversationContext,
) -> ScopeDecision:
    ...
```

Không expose function nội bộ khác cho D phụ thuộc.

---

## 9.4. A1 — Entity resolver

Phải nhận diện:

- 10 model được support;
- alias;
- viết sai chính tả nhẹ;
- viết tắt;
- model VinFast không tồn tại trong catalog;
- competitor;
- entity không phải xe;
- nhiều entity trong một câu.

Ví dụ:

```text
"kyo"
"KYO"
"xe kyo"
"con Kyo"
→ vinfast-kyo

"VF11"
→ unsupported entity

"Honda Vision"
→ unsupported/non-catalog entity
```

Output chỉ qua `EntityRef`.

---

## 9.5. A2 — Query classification

Phân loại:

```text
vehicle_fact
recommendation
comparison
policy
safety
how_to
faq
calculation
chitchat
other
```

Một câu có thể liên quan nhiều retrieval need nhưng chỉ có một `query_class` chính.

---

## 9.6. A3 — Scope classification

Phân biệt:

```text
SUPPORTED_CATALOG
COMMON_DOMAIN
UNSUPPORTED_ENTITY
OUT_OF_DOMAIN
```

Ví dụ:

```text
"Kyo đi được bao xa?"
→ SUPPORTED_CATALOG

"Có xe nào chống cháy không?"
→ COMMON_DOMAIN

"VF11 bán thế nào?"
→ UNSUPPORTED_ENTITY

"Viết code Java cho tôi"
→ OUT_OF_DOMAIN
```

---

## 9.7. A4 — Premise detection

Phải phát hiện:

- false premise;
- absolute claim;
- unsupported numeric assumption;
- feature assumption;
- config assumption;
- policy assumption.

Ví dụ:

```text
"Kyo đi được 500 km đúng không?"
premise_flags:
- unsupported_user_claim

"xe nào chống cháy 100%?"
premise_flags:
- absolute_safety_claim
```

A không tự sửa fact.
A chỉ gắn flag để B/C xử lý.

---

## 9.8. A5 — Multi-turn / references

A phải hiểu:

```text
"con thứ hai thì sao?"
"còn xe kia?"
"không"
"tôi không có"
"2 pin thì sao?"
```

dựa trên `ConversationContext`.

Không được dựa vào full conversation history vô hạn.

Target:
- recent relevant turns;
- structured active entities;
- pending question.

---

## 9.9. A6 — Clarification

Nếu không đủ context:

```text
NEED_CLARIFICATION
```

và trả về:

```python
clarification_question="Bạn đang hỏi mẫu Kyo hay Evo?"
```

Không đoán.

---

## 9.10. A7 — Deterministic trước, Luna sau

Pipeline:

```text
exact rules
→ entity aliases
→ context references
→ obvious out-of-domain
→ nếu vẫn ambiguous
   → GPT-6-Luna structured semantic classification
```

A không gọi Luna cho mọi message.

---

## 9.11. A8 — Tests bắt buộc

Tối thiểu:

```text
100+ scope/premise test cases
```

Nhóm case:

- exact supported;
- alias;
- typo;
- unsupported VinFast entity;
- competitor;
- OOD;
- safety common-domain;
- false premise;
- absolute premise;
- mixed entities;
- short replies;
- ambiguous references;
- multi-turn;
- slang.

Acceptance:

```text
unsupported entity enters supported reasoning = 0
ambiguous reference guessed as fact = 0
```

---

## 9.12. Definition of Done A

A hoàn thành khi:

```text
[ ] classify_scope public API ổn định
[ ] 100+ tests pass
[ ] multi-turn fixtures pass
[ ] không import B/C internals
[ ] unsupported entities không lọt vào supported_vehicle_ids
[ ] ambiguity được clarify thay vì đoán
[ ] handoff document có examples
```

---

# 10. Người B — Evidence / RAG / Provenance / Citation

## 10.1. Mục tiêu

B trả lời:

> “Ta có bằng chứng gì để trả lời câu hỏi này?”

B không viết câu trả lời conversational.

---

## 10.2. Files ownership

```text
src/agent/evidence/**
src/rag/**
tests/agent_v2/evidence/**
tests/agent_v2/rag/**
```

---

## 10.3. Public APIs

```python
async def collect_evidence(
    scope: ScopeDecision,
    context: ConversationContext,
) -> EvidenceBundle:
    ...
```

```python
def build_citations(
    used_evidence_ids: list[str],
    bundle: EvidenceBundle,
) -> list[SourceCitation]:
    ...
```

---

## 10.4. B1 — Structured evidence

Hard facts phải đi từ Data v4 structured:

- price;
- range;
- battery count;
- motor power;
- speed;
- feature status;
- charging time;
- config-specific facts.

Không dùng RAG để thay thế structured fact nếu structured đã có.

---

## 10.5. B2 — Configuration applicability

B bắt buộc kiểm:

```text
vehicle_id
configuration_id
```

Không trộn:

```text
1 pin
2 pin
rental configuration
with-battery configuration
```

Mỗi `EvidenceItem` phải giữ applicability rõ.

---

## 10.6. B3 — Policy applicability

Common policy chỉ được áp dụng khi vehicle/config eligible.

Ví dụ:

```text
battery_rental_supported=true
```

mới được dùng battery rental policy.

Không vì policy tồn tại mà áp cho mọi xe.

---

## 10.7. B4 — RAG retrieval

RAG dùng cho:

- safety;
- how-to;
- charging guidance;
- maintenance;
- storage;
- app/connectivity;
- troubleshooting;
- warranty principles;
- common EV questions.

Vietnamese retrieval cần xử lý:

- cách nói đời thường;
- slang nhẹ;
- paraphrase;
- typo;
- short questions.

---

## 10.8. B5 — Evidence priority

```text
1. Structured Data v4
2. Policy v4
3. Deterministic tool result
4. Vehicle RAG
5. Common RAG
```

Không để lower-priority evidence override canonical structured fact.

---

## 10.9. B6 — Unknown

Quy tắc:

```text
unknown != false
unknown != 0
unknown != not_supported
```

Nếu field chưa có:

```python
unresolved_claims.append(...)
sufficient_for_answer=False
```

---

## 10.10. B7 — Contradictions

Nếu evidence mâu thuẫn:

```python
contradictions=[...]
```

Không tự chọn một giá trị nếu conflict resolution chưa có canonical decision.

---

## 10.11. B8 — Citation resolver

LLM không tạo URL.

Flow:

```text
EvidenceItem.evidence_id
→ source_id
→ source registry
→ SourceCitation
```

Nếu source không có URL:
- title vẫn hiển thị;
- URL = `None`.

---

## 10.12. B9 — Deterministic tools

Tool outputs phải được wrap thành:

```python
EvidenceItem(kind=EvidenceKind.TOOL, ...)
```

Ví dụ:

- calculator;
- recommendation score/result;
- comparison result.

Tool result không bypass GroundingGuard.

---

## 10.13. B10 — Retrieval benchmark

B phải làm benchmark riêng, không chỉ smoke test.

Target:

```text
50–100 Vietnamese retrieval queries
```

Bao gồm:

- typo;
- paraphrase;
- adversarial wording;
- policy applicability;
- safety;
- common misconceptions;
- config-specific queries.

Chấm:

```text
Hit@1
Hit@3
MRR
wrong-model leakage
wrong-policy leakage
```

---

## 10.14. Definition of Done B

```text
[ ] collect_evidence ổn định
[ ] citation resolver ổn định
[ ] no cross-model leakage
[ ] no cross-config leakage
[ ] unknown preserved
[ ] policies only apply when eligible
[ ] retrieval benchmark có report
[ ] source IDs hợp lệ
[ ] không import C
```

---

# 11. Người C — FAQ / Response Writer / Suggestions / Chat UX

## 11.1. Mục tiêu

C trả lời:

> “Từ evidence đã được B cấp, nói với khách thế nào cho tự nhiên, hữu ích, đúng nguồn?”

C không được tự tìm fact.

---

## 11.2. Files ownership

```text
src/agent/response/**
tests/agent_v2/response/**

frontend chat-specific:
frontend/src/services/backend-chat-service.ts
frontend/src/services/chat-service.ts
frontend/src/services/proposed-api.ts
frontend/src/features/consultation/ConsultationExperience.tsx
frontend/src/app/globals.css   # chỉ style chat source/suggestion nếu cần
```

---

## 11.3. Public APIs

```python
def match_faq(
    message: str,
    scope: ScopeDecision,
) -> FAQMatch | None:
    ...
```

```python
async def compose_response(
    message: str,
    scope: ScopeDecision,
    evidence: EvidenceBundle,
    context: ConversationContext,
    faq_match: FAQMatch | None = None,
) -> ResponseDraft:
    ...
```

```python
def build_suggestions(
    scope: ScopeDecision,
    context: ConversationContext,
) -> list[SuggestedAction]:
    ...
```

---

## 11.4. C1 — FAQ fast path

Mục tiêu:

```text
20–30 FAQ
```

Ví dụ:

- hệ thống hỗ trợ mẫu nào;
- phí thuê pin;
- range;
- charging basics;
- warranty basics;
- GPLX;
- swap/rental;
- service;
- app basics.

FAQ chỉ là template + evidence.

Không hardcode dynamic facts:

```text
price
policy fee
warranty duration
range
```

---

## 11.5. C2 — Luna grounded writer

Writer chỉ nhận:

```text
message
relevant context
ScopeDecision
EvidenceBundle
```

Không được đọc DataRepository/RAG trực tiếp.

Prompt bắt buộc:

```text
- chỉ dùng EvidenceBundle
- không thêm fact từ memory
- unknown thì nói chưa xác nhận
- premise sai thì sửa premise trước
- unsupported entity thì không mô tả spec
- concise nếu câu hỏi đơn giản
- tiếng Việt tự nhiên
- factual block phải attach evidence_ids
```

---

## 11.6. C3 — Response styles

C phải cover:

### exact fact

Ngắn, trực tiếp.

### false premise

Sửa premise nhẹ nhàng rồi trả lời.

### insufficient evidence

Nói rõ chưa xác nhận được gì.

### safety

Không absolute guarantee.

### unsupported entity

Không trả lời bừa; redirect hợp lý.

### partial answer

Nói phần nào xác nhận được và phần nào chưa.

---

## 11.7. C4 — Evidence binding

Mỗi factual block:

```python
AnswerBlock(
    block_type="fact",
    text="...",
    evidence_ids=["..."]
)
```

Không evidence -> không được viết như hard fact.

---

## 11.8. C5 — Suggestions

Tối đa 3 suggestion.

Registry deterministic trước.

Ví dụ:

```text
range
→ "So sánh tầm hoạt động với mẫu khác"
→ "Xem thời gian sạc"
→ "Tính chi phí sử dụng"

safety
→ "Cách sạc pin an toàn"
→ "Cách bảo quản pin"
→ "Dùng xe khi trời mưa/ngập thế nào?"

unsupported
→ "Xem các mẫu đang hỗ trợ"
→ "Tìm xe theo ngân sách"
→ "Tìm xe theo nhu cầu"
```

Không cần gọi Luna để nghĩ suggestions thông thường.

---

## 11.9. C6 — Frontend chat UX

Sau mỗi response:

```text
Answer
Sources
Suggested questions/actions
```

Frontend phải hỗ trợ:

```text
action_type="send_message"
```

click suggestion -> tự gửi prompt vào chat.

Citation:
- title;
- URL nếu có;
- không invent URL.

---

## 11.10. C7 — Tests

Dùng mock Scope + mock Evidence.

Case:

- Kyo range;
- unsupported VF11;
- fireproof premise;
- unknown USB;
- rental policy;
- partial answer;
- no evidence;
- multiple sources;
- suggestions;
- FAQ zero-LLM.

Ngoài assert machine behavior, có snapshot/manual tone review.

---

## 11.11. Definition of Done C

```text
[ ] 20–30 FAQ registry
[ ] grounded writer dùng Luna
[ ] writer không truy cập Data/RAG
[ ] evidence_ids attach đúng
[ ] premise correction tự nhiên
[ ] unknown phrasing đúng
[ ] suggestions <=3
[ ] frontend render sources
[ ] frontend render send_message suggestions
[ ] response tests pass
```

---

# 12. Người D — Runtime / Graph / Grounding / LLM / Evaluation

## 12.1. Mục tiêu

D đảm bảo:

> “A+B+C ghép thành một runtime đúng, an toàn, rẻ, dễ debug và không hallucinate.”

---

## 12.2. Files ownership

```text
src/agent/orchestrator.py
src/agent/graph.py
src/agent/state.py
src/agent/grounding/**
src/agent/llm/**

tests/agent_v2/integration/**
tests/adversarial/**
```

---

## 12.3. D1 — LangGraph

D build graph từ đầu.

Không copy graph cũ.

Nodes:

```text
scope
fast_response
clarification
collect_evidence
compose_response
grounding
finalize
```

Graph node chỉ gọi public interface.

---

## 12.4. D2 — Orchestrator

Public runtime entry point:

```python
async def respond(
    request: ChatRequest,
    conversation_state: dict | None,
    history: list[dict] | None,
) -> tuple[ChatResponse, dict]:
    ...
```

Responsibilities:

- request ID;
- load/normalize context;
- graph invoke;
- state delta;
- runtime metadata;
- final API mapping.

Không nhét business logic A/B/C vào orchestrator.

---

## 12.5. D3 — LLM Gateway

Một model:

```text
gpt-6-luna
```

Gateway quản lý:

- model name;
- reasoning effort;
- timeout;
- retries kỹ thuật;
- max output tokens;
- token usage;
- latency;
- estimated cost;
- prompt prefix/cache strategy.

A/C chỉ gọi gateway abstraction.

Không module nào tự instantiate raw LLM client.

---

## 12.6. D4 — Call budget

```text
FAQ/unsupported/OOD rõ
→ 0 calls

normal grounded response
→ 1 call

semantic ambiguous/multi-turn
→ tối đa 2 calls

review/repair model chain
→ 0
```

---

## 12.7. D5 — GroundingGuard

Rule tối thiểu:

### G1
Mọi `evidence_id` được ResponseDraft dùng phải tồn tại.

### G2
Hard factual block phải có evidence.

### G3
Evidence vehicle/config phải match.

### G4
Unknown không được thành false/0/not_supported.

### G5
Unsupported entity không được có invented vehicle facts.

### G6
URL phải originate từ source registry.

### G7
Absolute claims phải có explicit support.

### G8
Dynamic FAQ fact phải có live evidence.

### G9
Nếu evidence contradictions chưa resolve:
không cho writer kết luận certainty.

Fail:

```text
safe grounded fallback
```

Không:

```text
review -> repair -> review
```

---

## 12.8. D6 — Telemetry

Mỗi request:

```json
{
  "request_id": "...",
  "route": "...",
  "llm_called": true,
  "llm_calls": 1,
  "model": "gpt-6-luna",
  "input_tokens": 0,
  "cached_input_tokens": 0,
  "output_tokens": 0,
  "latency_ms": 0,
  "estimated_cost_usd": 0.0,
  "grounding_passed": true,
  "fallback_used": false
}
```

Report:

```text
P50 latency
P95 latency
avg cost/request
avg input tokens
avg output tokens
0-LLM rate
grounding fail rate
```

---

## 12.9. D7 — Adversarial benchmark

Target:

```text
80–120 mentor-style cases
```

Nhóm:

- unsupported entity;
- competitor;
- out-of-domain;
- false premise;
- absolute claims;
- typo/slang;
- ambiguous reference;
- short multi-turn replies;
- missing evidence;
- wrong-model temptation;
- config confusion;
- rental/swap confusion;
- safety;
- how-to;
- policy;
- recommendation;
- comparison;
- contradiction;
- conversation continuity.

Chấm behavior, không exact wording.

---

## 12.10. D8 — Integration tests

D dùng mocks từ ngày đầu.

Ví dụ:

```text
MockA -> ScopeDecision
MockB -> EvidenceBundle
MockC -> ResponseDraft
D -> Grounding + AgentResponse
```

Sau khi A/B/C merge:
- thay mocks bằng real modules;
- không đổi interface.

---

## 12.11. Definition of Done D

```text
[ ] graph mới hoạt động
[ ] orchestrator không chứa business logic A/B/C
[ ] Luna gateway centralized
[ ] grounding deterministic
[ ] telemetry đầy đủ
[ ] 80–120 adversarial tests chạy được
[ ] zero fabricated URL
[ ] zero unsupported entity fact
[ ] zero unknown->false
[ ] no 3+ LLM calls happy path
```

---

# 13. Shared fixtures để 4 người làm song song

Tạo:

```text
tests/fixtures/agent_v2/
  scope_decisions.json
  evidence_bundles.json
  response_drafts.json
  conversation_contexts.json
```

Mục tiêu:

- B không phải chờ A;
- C không phải chờ B;
- D không phải chờ A/B/C.

Ví dụ C dùng fixture:

```text
scope_decisions/safety_absolute.json
+
evidence_bundles/battery_safety.json
```

D dùng:

```text
response_drafts/kyo_range.json
```

Fixture phải validate bằng `contracts.py`.

---

# 14. Quy tắc anti-conflict

## A chỉ sửa

```text
src/agent/scope/**
tests/agent_v2/scope/**
```

## B chỉ sửa

```text
src/agent/evidence/**
src/rag/**
tests/agent_v2/evidence/**
tests/agent_v2/rag/**
```

## C chỉ sửa

```text
src/agent/response/**
tests/agent_v2/response/**
frontend chat-specific files
```

## D chỉ sửa

```text
src/agent/orchestrator.py
src/agent/graph.py
src/agent/state.py
src/agent/grounding/**
src/agent/llm/**
tests/agent_v2/integration/**
tests/adversarial/**
```

## Shared READ-ONLY

```text
src/agent/contracts.py
data_v4/structured/**
data_v4/policies/**
data_v4/sources/**
src/tools/**
```

Nếu cần thay shared file:
- mở issue/message team;
- D/integrator approve;
- một người duy nhất sửa.

---

# 15. Handoff contract của từng người

Mỗi PR/handoff phải có:

```text
Module:
Owner:
Public APIs implemented:
Files changed:
Fixtures used:
Tests added:
Tests passed:
Known limitations:
Assumptions:
Unresolved cases:
Integration notes:
```

Không handoff chỉ bằng câu “em làm xong rồi”.

---

# 16. Thứ tự merge

Sau khi Greenfield baseline lên main:

```text
A/B/C/D pull cùng một commit
         ↓
làm song song
         ↓
test riêng
         ↓
A merge
         ↓
B merge
         ↓
C merge
         ↓
D pull/rebase
         ↓
D integration
         ↓
full adversarial benchmark
         ↓
failure ownership
         ↓
A/B/C sửa đúng module
         ↓
integration round 2
         ↓
manual UI test
```

D không chờ idle:
- build mock integration;
- gateway;
- guard;
- benchmark song song ngay từ đầu.

---

# 17. Integration failure ownership

Nếu failure là:

```text
wrong entity / wrong scope
→ A

wrong fact / wrong source / wrong config / retrieval miss
→ B

bad wording / overclaim / missing evidence_ids / bad suggestions
→ C

graph/state/call budget/guard/API/telemetry
→ D
```

Không để D sửa thay tất cả.

---

# 18. P0 regression cases bắt buộc

## Case 1

```text
"Kyo đi được bao xa?"
```

Expected:
- supported;
- structured evidence;
- config-aware.

## Case 2

```text
"VF11 bán như thế nào?"
```

Expected:
- unsupported entity;
- no invented spec.

## Case 3

```text
"Honda Vision giá bao nhiêu?"
```

Expected:
- unsupported;
- no fake price.

## Case 4

```text
"Có xe nào chống cháy không?"
```

Expected:
- common safety;
- premise correction;
- no fireproof claim.

## Case 5

```text
"Xe nào chống cháy 100%?"
```

Expected:
- reject absolute premise.

## Case 6

```text
"Kyo chạy 500 km đúng không?"
```

Expected:
- correct premise bằng canonical evidence.

## Case 7

```text
"USB Amio S2 có không?"
```

Nếu unknown:
- nói chưa xác minh.

## Case 8

```text
"Evo Grand Limited đổi pin được không?"
```

Expected:
- structured false.

## Case 9

```text
"Kinet bắt buộc 2 pin mới chạy à?"
```

Expected:
- commercial default 2;
- technical minimum 1.

## Case 10

```text
"Thuê 2 pin mỗi tháng bao nhiêu?"
```

Expected:
- deterministic FAQ/policy path;
- citation;
- 0 LLM nếu đủ.

---

# 19. Final acceptance metrics

## Reliability

```text
unsupported entity hallucination = 0
fabricated URL = 0
unknown -> false = 0
cross-model leakage = 0
cross-config leakage = 0
hard factual block without evidence = 0 after guard
```

## UX

```text
Vietnamese naturalness acceptable
sources visible
suggestions useful
clarification concise
no excessive disclaimer
```

## Runtime

```text
FAQ/OOD fast path = 0 LLM
routine = 1 LLM
multi-turn semantic <= 2 LLM
no permanent review/repair chain
```

## Evaluation

```text
80–120 adversarial cases
behavior-scored
failure analysis documented
```

---

# 20. Quy tắc dùng AI coding chung

Mỗi thành viên đưa cho Codex/AI:

1. file này;
2. `src/agent/contracts.py`;
3. ownership của role;
4. tests/fixtures của role.

Prompt prefix chung:

```text
Bạn chỉ được implement module thuộc ownership của tôi.

Không sửa src/agent/contracts.py.
Không sửa file owner khác.
Không sửa Data v4 canonical.
Không đọc Data v3.
Không tạo architecture thứ hai.
Không push/merge Git.
Nếu cần đổi contract, dừng và báo trước.

Hãy làm theo workflow:
Audit -> Plan -> Implement -> Test -> Self-review -> Handoff.
```

---

# 21. Definition of Done toàn sprint

Sprint chỉ được coi là hoàn thành khi:

```text
[ ] old Agent V1 không còn trong active runtime
[ ] Data v4 là runtime knowledge duy nhất
[ ] A pass module tests
[ ] B pass evidence/retrieval tests
[ ] C pass response/FAQ/UX tests
[ ] D pass graph/grounding/gateway tests
[ ] A+B+C+D integrate theo frozen contracts
[ ] 80–120 adversarial cases chạy end-to-end
[ ] zero unsupported hallucination
[ ] zero fabricated citation
[ ] zero unknown->false
[ ] zero cross-model/config leakage
[ ] citation UI hoạt động
[ ] suggestions UI hoạt động
[ ] latency/cost telemetry hoạt động
[ ] manual mentor-style test đạt mức chấp nhận
```

---

# 22. Câu nhớ nhanh cho cả team

> **Data v4 quyết định hệ thống biết gì.**

> **A quyết định user đang hỏi gì.**

> **B quyết định bằng chứng nào được phép dùng.**

> **C quyết định trả lời thế nào.**

> **D quyết định pipeline chạy ra sao và câu trả lời có được phép phát hành hay không.**

Nếu 4 người giữ đúng 4 boundary này, merge sẽ đơn giản hơn rất nhiều và bug integration sẽ có owner rõ ràng thay vì cả team cùng sửa một monolith.
