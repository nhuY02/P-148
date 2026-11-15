# Báo cáo Kiến trúc: AI Agent Tư vấn Xe Máy Điện VinFast

> **Phạm vi**: Mô tả những gì CÓ THẬT trong code tại thời điểm đọc.  
> Chỗ nào không chắc ghi "không rõ". Trích dẫn file + đoạn code thực.

---

## 1. Sơ đồ Luồng Tổng thể

Hệ thống hiện có **hai luồng riêng biệt, không kết nối với nhau**. Chúng chạy trên các FastAPI server khác nhau, dùng cơ sở dữ liệu khác nhau, và không chia sẻ code hay state nào.

### Luồng A – Main AI Agent (đang chạy)

Entry point: [`app/main.py`](file:///e:/P-148/app/main.py) → chạy FastAPI server, expose `/chat` (không rõ prefix path thực), gọi `process()` từ `app/graph.py`.

```mermaid
flowchart TD
    U([Người dùng gửi tin]) --> API[app/main.py\nPOST /chat]
    API --> P[process\napp/graph.py]
    P --> N[normalize\nnlu/normalize.py]
    N --> RR[rule_router\n_intent]
    RR -->|rule match| CL[classification]
    RR -->|no rule match| JEV[Jev OpenRouter\nnlu/classifier.py]
    JEV -->|unclear/low conf| GPT[GPT Fallback\nnlu/intent_llm.py]
    JEV --> CL
    GPT --> CL
    CL --> MEM[memory\n_slots]
    MEM --> GATE[gate\n_gate]
    GATE -->|missing slots| ASK[ask_clarify\ntemplate text]
    GATE -->|slots đủ| EX[executor\n_execute]
    EX --> TOOL[Tools\napp/tools/]
    TOOL --> DRAFT[rule/template draft\napp/templates.py]
    DRAFT -->|nếu intent phức tạp| LLM[LLM Executor\napp/executor.py]
    LLM --> VER[Verifier\napp/verifier.py]
    DRAFT --> VER
    VER -->|pass| RESP([Reply])
    VER -->|fail → retry| LLM
    VER -->|fail after retry| SAFE[Safe fallback text]
    SAFE --> RESP
    ASK --> RESP
```

### Luồng B – FAQ/RAG Agent (hiện đang lỗi, chưa chạy được)

Entry point: [`src/main.py`](file:///e:/P-148/src/main.py) → FastAPI riêng, expose `/api/v1` từ `src/api/routes.py`.

```mermaid
flowchart TD
    U([Người dùng gửi tin]) --> API[src/main.py\n/api/v1/...]
    API --> GRAPH[build_agent_graph\nsrc/agent/graph.py]
    GRAPH --> SCOPE[scope_node\nsrc/agent/scope/service.py]
    SCOPE -->|out_of_domain / unsupported_entity| FAST[fast_response_node]
    SCOPE -->|need_clarification| CLAR[clarification_node]
    SCOPE -->|chitchat, no retrieval| FAST
    SCOPE -->|supported_catalog| EVID[collect_evidence_node\nsrc/agent/evidence/]
    EVID --> COMPOSE[compose_response_node\nsrc/agent/response/]
    FAST --> GROUND[grounding_node\nsrc/agent/grounding/]
    CLAR --> GROUND
    COMPOSE --> GROUND
    GROUND -->|fail| FALLBACK[safe_fallback]
    GROUND -->|pass| FINAL[finalize_node]
    FINAL --> RESP([AgentResponse])
```

### Trạng thái kết nối hai luồng

**Không có kết nối nào.** Không có code nào ở `app/` gọi sang `src/` hoặc ngược lại. Đây là hai project Python riêng, chỉ tình cờ nằm chung một repository.

---

## 2. Luồng A – Phân tích Từng Thành phần

### 2.1 NLU: Rule-based routing (`app/nlu/rules.py`)

`route(text)` là hàm phân loại intent bằng regex/keyword thuần túy, không gọi model. Nó trả về `IntentResult` hoặc `None`.

**Các intent được hỗ trợ qua rule**: `recommend_vehicle`, `vehicle_info`, `compare_vehicles`, `battery_policy`, `installment_info`, `find_showroom`, `compare_with_gasoline`, `complaint`, `smalltalk`, v.v.

Ví dụ điều kiện rule trong [`app/graph.py` L356-358](file:///e:/P-148/app/graph.py#L356-L358):
```python
found = None if safety_classification_required else route(text)
if found:
    return {"classification": found, "source": "rule", "pre_mask": pre_mask}
```

Nếu `route()` trả `None`, luồng tiếp tục xuống Jev.

### 2.2 Slot Extraction (`app/nlu/slots.py`)

`extract_slots(text)` phân tích regex để bóc các slot: `budget_million`, `daily_km`, `user_type`, `needs`, `amount_candidates`.

Ví dụ bóc `daily_km` và `budget_million` qua regex số + unit:
```python
# app/nlu/slots.py L52-76
def _number_spans(text: str) -> list[dict[str, Any]]:
    spans: list[dict[str, Any]] = []
    for match in _NUMBER.finditer(text):
        unit_match = _WORD.match(text, match.end())
        unit = unit_match.group(1) if unit_match else ""
        ...
```

`AmountRole` có thể là `purchase`, `deposit`, `per_month`, hoặc `unknown`. Khi `unknown`, luồng yêu cầu làm rõ trước khi search xe.

**Bitmask** (`compute_mask`): Slot đã điền được encode thành bitmask 3 bit: bit 0 = `user_type`, bit 1 = `daily_km`, bit 2 = `budget`. Dùng để quyết định recommendation_plan.

### 2.3 Intent Classification – Jev (`app/nlu/classifier.py`)

Jev là model trên OpenRouter (`typesafe/jev-router`). Được gọi khi rule không match. Trả về `IntentResult` với `confidence`.

```python
# app/graph.py L628-631
prediction = CLASSIFIER.classify(
    text,
    {"slots": prior, "last_models": state.get("last_models", [])},
)
```

Nếu `confidence < intent_confidence_min` (default 0.6) → intent = `"unclear"`.

### 2.4 GPT Fallback Intent (`app/nlu/intent_llm.py`)

Chỉ gọi khi Jev trả `unclear` hoặc fail, và còn budget model call:

```python
# app/graph.py L184-201
def _llm_intent_fallback(text: str, state: dict):
    """Use the configured GPT classifier only when Jev cannot resolve intent."""
    ...
    if state.get("total_model_calls", 0) + jev_calls >= settings.max_model_calls_per_conversation:
        return None
```

Dùng `eval/cases.jsonl` (tối đa 26 dòng đầu) làm few-shot examples. Model: `cfg.intent_model` (default `"gpt-6-luna"`).

### 2.5 Gate (`_gate`) – Kiểm tra đủ slot chưa

Sau khi có classification và slots, gate quyết định có đủ để chạy tool không:

```python
# app/graph.py L901-958
required = {
    "vehicle_info": [],
    "installment_info": ["model"],
    "find_showroom": ["location"],
    "compare_vehicles": ["models"],
    "compare_with_gasoline": ["model"],
    "recommend_vehicle": [],
}
```

Với `recommend_vehicle`: gọi `recommendation_plan(mask, budget_kind)` (từ `app/nlu/workflow.py`) để xác định còn thiếu slot nào. Nếu thiếu → `clarify=True` → đi vào `ask_clarify`.

### 2.6 Tool Dispatch (`_execute` trong `app/graph.py`)

Bảng tool call theo intent:

| Intent | Tool được gọi |
|--------|--------------|
| `recommend_vehicle` | `search_vehicles` |
| `vehicle_info` (giá rẻ) | `get_cheapest_vehicles` |
| `vehicle_info` (tổng quan) | `get_catalog_overview` |
| `vehicle_info` (màu) | `get_catalog_colors` |
| `vehicle_info` (safety) | `search_policy_rag` + `get_vehicle` |
| `vehicle_info` (model cụ thể) | `get_vehicle` |
| `compare_vehicles` | `compare_vehicles` |
| `battery_policy` | `search_policy_rag` + `get_battery_policy` + (`get_catalog_overview`) |
| `installment_info` | `estimate_installment` |
| `compare_with_gasoline` | `compare_with_gasoline` |
| `find_showroom` | `find_showrooms` |
| `installment_request` / `deposit_request` | `handoff_to_human` |
| `complaint` | `create_complaint_ticket` |

Nguồn: [`app/graph.py` L1101-1303](file:///e:/P-148/app/graph.py#L1101-L1303).

### 2.7 Response Generation

**Bước 1 – Template/rule draft**: `reply_for(r, result, s)` từ `app/templates.py` luôn tạo ra một draft trước.

**Bước 2 – LLM Executor** (gọi khi đủ điều kiện):
```python
# app/graph.py L1321-1328
if (
    state.get("total_model_calls", 0) + ... < settings.max_model_calls_per_conversation
    and bool(get_settings().openai_api_key.strip())
    and r.intent.value in ("recommend_vehicle", "vehicle_info", ...)
    and result  # có tool results
    and not has_ambiguous_lookup
    and not has_deterministic_calculation
):
```

Executor nhận intent + evidence JSON, gọi `phrase()` từ `app/executor.py`. Không nhận raw message của user — chỉ nhận evidence. Model: `cfg.executor_model` (default `"gpt-6-luna"`).

**Bước 3 – Verifier**: `verify(draft, evidence)` kiểm tra các số trong response có xuất hiện trong evidence không. Nếu fail + executor_used → retry 1 lần với `repair=True`. Nếu vẫn fail → dùng safe fallback:
```python
# app/graph.py L1416
draft = "Chưa thể xác nhận các thông tin này từ catalog. Tôi có thể chuyển nhân viên hỗ trợ."
```

---

## 3. Thiết kế Tiết kiệm Chi phí

### 3.1 Model Budget Per Conversation
```python
# app/config.py L38-39
max_cost_per_conversation_usd: float = Field(0.25, ...)
max_model_calls_per_conversation: int = Field(20, ...)
```

Khi đạt giới hạn, tắt Jev, tắt GPT fallback, tắt LLM executor. Gate nhận `jev_pending:model_budget_exhausted` và hỏi clarification dạng text thô.

### 3.2 Hai lớp Classifier (Jev → GPT)

- **Jev** (OpenRouter): rẻ hơn, nhanh hơn. Gọi trước.
- **GPT** (`intent_llm.py`): đắt hơn. Chỉ gọi khi Jev `unclear` hoặc crash, và còn budget:

```python
# app/graph.py L192-195
if (
    state.get("total_model_calls", 0) + jev_calls >= settings.max_model_calls_per_conversation
    or state.get("total_cost_usd", 0) >= settings.max_cost_per_conversation_usd
):
    return None
```

### 3.3 Skip LLM Executor cho một số intent

Các intent `installment_info` khi không có model, `find_showroom`, các lượt clarify, `history recall`, `quick_menu` — không gọi LLM executor. Template text được trả thẳng.

### 3.4 Skip LLM Executor cho tính toán có công thức

```python
# app/graph.py L1317-1320
has_deterministic_calculation = any(
    key in result
    for key in ("estimate_installment", "compare_with_gasoline", "estimate_ownership_cost")
)
```

Nếu tool đã trả kết quả tính toán xác định (trả góp, so sánh xăng), không cần LLM soạn lại — dùng template.

### 3.5 Cost Tracking

Mỗi lượt: `total_cost_usd` và `total_model_calls` được cộng dồn vào `ConversationState` và persist qua session.

---

## 4. Luồng B – Phân tích FAQ/RAG Module

### 4.1 Cấu trúc

```
src/
  agent/
    graph.py          ← LangGraph async graph (Luồng B)
    contracts.py      ← Pydantic contracts (ScopeDecision, EvidenceBundle, ...)
    scope/
      service.py      ← classify_scope() — NLU của Luồng B
      rules.py        ← DOMAIN_TERMS, normalize_text
      entity_resolver.py
      premise.py
      semantic_classifier.py
    evidence/         ← collect_evidence()
    response/
      faq.py          ← Deterministic FAQ matching bằng regex + FAQDefinition
      __init__.py     ← compose_response(), match_faq()
    grounding/
      __init__.py     ← validate_grounding(), validate_citations()
      fallback.py     ← safe_fallback()
    llm/
      gateway.py      ← LLMGatewayError
    state.py          ← AgentState TypedDict
  api/
    routes.py         ← FastAPI router (không rõ nội dung chi tiết)
  services/
    data_repository.py
  config.py
  db/
    seed.py, session.py
  main.py             ← FastAPI app, /api/v1, seeding DB
```

### 4.2 FAQ Matching (`src/agent/response/faq.py`)

Deterministic, không dùng LLM. Mỗi `FAQDefinition` có `examples`, `patterns` (regex), `required_fact_keys`, `required_policy_ids`, `template`.

Ví dụ một FAQ definition:
```python
# src/agent/response/faq.py L51-61
FAQDefinition(
    faq_id="battery_rental_monthly_fee",
    examples=["Phí thuê 1/2 pin bao nhiêu?", ...],
    patterns=[
        r"(?:phi|gia).{0,20}thue.{0,20}pin",
        r"thue.{0,20}(?:1|2|mot|hai).{0,10}pin.{0,20}bao nhieu",
        r"thue.{0,20}pin.{0,35}(?:thang|bao nhieu|het bao|gia|tien)",
    ],
    required_policy_ids=["battery_rental_2026"],
    template="battery_rental_monthly_fee",
),
```

Tổng cộng (tính đến dòng đã đọc) có hơn 10 FAQDefinition cho các chủ đề: danh sách xe, thuê pin, đổi pin tại trạm, bảo hành, v.v.

### 4.3 Scope Classifier (`src/agent/scope/service.py`)

`classify_scope()` phân loại câu hỏi thành `ScopeDecision` với field `scope ∈ {supported_catalog, common_domain, unsupported_entity, out_of_domain}` và `answerability`.

Dùng `resolve_entities()` để nhận diện tên xe, `detect_premise_flags()` để phát hiện thông tin giả định sai (ví dụ: xe không có feature đó), `classify_query_semantically()` khi cần semantic fallback.

### 4.4 Lý do Luồng B đang lỗi

Không đọc được file lỗi cụ thể trong session này. Dựa trên cấu trúc code:
- `src/main.py` gọi `from src.db.seed import init_db, seed_stores, seed_vehicles` — nếu database chưa setup hoặc schema sai sẽ crash khi start.
- `src/agent/graph.py` L280: `agent_graph = build_agent_graph()` được gọi tại module level — nếu bất kỳ dependency nào trong `DEFAULT_DEPENDENCIES` import fail, toàn bộ module crash khi import.
- Không rõ chính xác lỗi nào — **không suy đoán thêm**.

---

## 5. Quản lý State và Slot

### 5.1 ConversationState (`app/nlu/schema.py`)

```python
class ConversationState(BaseModel):
    session_id: str
    slots: dict = {}
    last_models: list[str] = []
    history: list[dict] = []
    pending_clarification: dict | None = None
    pending_handoff: str | None = None
    total_cost_usd: float = 0.0
    total_model_calls: int = 0
```

`slots` là dict thô, lưu các key:
- `user_type`: `"HSSV"` / `"NGUOI_DI_LAM"` / `"SHIPPER"`
- `budget_million`, `daily_km`, `budget_kind`
- `model`, `models`, `location`, `color`, `exclude_models`
- `_last_intent`, `_last_recommendation_reply` (reply của lần recommend cuối)
- `_mask` (bitmask slot), `_amount_role_pending`

### 5.2 pending_clarification

Dict dạng `{"intent": "recommend_vehicle", "missing": ["budget"]}`. Lượt tiếp theo, `_intent()` đọc `pending` để ưu tiên resolve slot còn thiếu (ví dụ: nếu pending `find_showroom` và user nhập tên tỉnh, tự động map thành location).

### 5.3 Session Persistence

`app/persistence.py` dùng SQLite (`data/intent_pipeline.db`). Mỗi lượt save `ConversationRow`, `MessageRow`. State của conversation được serialize/deserialize qua `ConversationState.model_dump()` / `model_validate()`.

---

## 6. Xử lý Out-of-Scope

### 6.1 Luồng A

Rule layer: nếu `route()` không match và Jev/GPT trả `"unclear"` → gate thấy `clarify=True, missing=["intent"]` → `ask_clarify` trả:
```python
# app/graph.py L1039
return "Bạn muốn tư vấn chọn xe, hỏi thông tin mẫu xe hay tìm cửa hàng?"
```

Không có explicit out-of-domain detection — bất kỳ câu nào mà rule + Jev + GPT đều không rõ đều nhận câu hỏi clarification chung. Không có "từ chối" explicit với câu hỏi hoàn toàn ngoài domain.

### 6.2 Luồng B

`classify_scope()` trả `scope="out_of_domain"` → `route_after_scope()` → `fast_response_node` (không cần collect evidence). `compose_response()` xử lý với empty bundle, dùng FAQ match hoặc fallback.

---

## 7. Catalog Retrieval

### 7.1 Nguồn dữ liệu

```python
# app/tools/catalog.py L27-28
@lru_cache
def catalog():
    return json.loads(
        (ROOT / "data_v4/structured/vehicles.json").read_text(encoding="utf-8")
    )["vehicles"]
```

File tĩnh `data_v4/structured/vehicles.json`. Không có database query. Dùng `@lru_cache` — đọc 1 lần lúc đầu, giữ trong memory. Không có hot-reload khi file thay đổi.

Tương tự với `policies()` từ `data_v4/policies/policies.json`.

### 7.2 Search Vehicle Logic

`search_vehicles(user_type, budget_million, daily_km, ...)` trong `app/tools/catalog.py` — lọc xe theo user_type, budget (thêm 20% budget relaxed nếu không tìm được), daily_km. Không rõ chi tiết scoring algorithm mà không đọc thêm catalog.py.

### 7.3 RAG (`app/tools/rag.py`)

`search_policy_rag(query, vehicle_id, top_k)` — đọc từ `data_v4/rag/processed/rag_chunks.jsonl`, tính similarity (không rõ method — không đọc hết rag.py trong session này). Trả `top_k` chunks.

---

## 8. Các Pattern Cứng / Hardcoded

### 8.1 Vietnamese keyword lists

Hàng chục list keyword hardcode trong `_intent()` (app/graph.py), `route()` (nlu/rules.py), `_gate()`, `_execute()`:

```python
# app/graph.py L221
is_affirmative = normalized_text.strip() in (
    "co", "co chu", "vang", "da", "u", "ok", "oke", "duoc", "co nha"
)
```

```python
# app/graph.py L259-261
is_general_other_request = any(marker in normalized_text for marker in (
    "loai xe khac", "dong xe khac", "xe khac", "mau khac", ...
))
```

### 8.2 Hardcoded vehicle list trong verifier

```python
# app/guardrails.py L103-106
_MODEL_NAMES = (
    "Amio S2", "ZGoo", "Feliz 2025", "Viper", "Kyo", "Evo", "Kinet", "Flazz Max",
    "Feliz II", "Vero X", "Evo Grand",
)
```

Danh sách này không tự động sync với catalog JSON. Thêm mẫu xe mới phải sửa tay cả hai chỗ.

### 8.3 Hardcoded recommendation card

```python
# app/graph.py L1607-1612
rep_models = [
    ("vinfast-amio", "Dòng xe học sinh - sinh viên, nhỏ gọn, không cần bằng lái."),
    ("vinfast-feliz-2025", "Dòng xe phổ thông gia đình, cân bằng chi phí và cốp rộng."),
    ("vinfast-evo-grand", "Dòng xe cao cấp đi xa, tầm hoạt động vượt trội."),
    ("vinfast-zgoo", "Dòng xe đô thị nhỏ gọn, giá thành tiết kiệm."),
]
```

Được dùng khi intent là `vehicle_info` với `get_catalog_overview` — xe gợi ý cứng, không dynamic.

### 8.4 Executor system prompt hardcode giá và tên model

```python
# app/executor.py L41-48
# - **Amio / Amio S**: **11.600.000 VND**, tầm hoạt động **65 km/lần sạc**.
# - **Amio S2**: **12.000.000 VND**, tầm hoạt động **65 km/lần sạc**.
# - **ZGoo**: **13.300.000 VND**, tầm hoạt động **70 km/lần sạc**.
# - **Flazz**: **14.200.000 VND**, tầm hoạt động **70 km/lần sạc**.
# - **Evo Lite Neo**: **14.400.000 VND**, tầm hoạt động **78 km/lần sạc**.
```

Giá và tầm hoạt động trong system prompt của LLM executor là **hardcode literal** trong Python string, không lấy từ catalog JSON. Nếu catalog cập nhật, prompt này không tự động thay đổi.

### 8.5 Showroom data từ JSON tĩnh

`find_showrooms` đọc từ `data/operational/dealer_locations.json`. Nếu file thiếu hoặc location không match → trả `{'locations': [], ...}`. Đây là lý do lỗi showroom mà user report ở đầu conversation.

---

## 9. 15 Test Cases Thực tế (Dựa trên Code)

| # | Input | Intent Rule/Classifier | Gate | Tool Gọi | Path |
|---|-------|----------------------|------|----------|------|
| 1 | `"cho tôi xem xe giá rẻ nhất"` | `vehicle_info` (rule: `gia re`) | pass | `get_cheapest_vehicles` | rule → LLM |
| 2 | `"tôi muốn mua xe, ngân sách 15 triệu"` | `recommend_vehicle` (slot: budget) | thiếu user_type, daily_km → ask | — | rule → ask_clarify |
| 3 | `"tôi là sinh viên, đi 30km/ngày"` | `recommend_vehicle` (slots) | thiếu budget → ask | — | rule → ask_clarify |
| 4 | `"ngân sách 15 triệu"` (sau turn 3) | `recommend_vehicle` (pending budget resolved) | pass | `search_vehicles` | rule → LLM |
| 5 | `"có"` (sau hỏi chỗ sạc) | `recommend_vehicle` `consultative_feedback:affirmative` | pass | `search_vehicles` (với customer_feedback) | rule → LLM |
| 6 | `"Amio giá bao nhiêu?"` | `vehicle_info` (rule: model + gia) | pass | `get_vehicle` inquiry_focus=price | rule → LLM |
| 7 | `"tìm showroom ở Hà Nội"` | `find_showroom` (rule: slot location) | pass | `find_showrooms("ha noi")` | rule → template |
| 8 | `"pin có mấy loại?"` | `vehicle_info` (rule: may loai) | pass | `get_catalog_overview` + `search_policy_rag` inquiry_focus=battery_types | rule → LLM |
| 9 | `"xe điện có bị cháy không?"` | `vehicle_info` (keyword: chay no) | pass | `search_policy_rag` inquiry_focus=fire_safety | rule → LLM |
| 10 | `"trả góp Amio bao nhiêu một tháng?"` | `installment_info` slot model=amio | pass | `estimate_installment("amio")` | rule → template (không LLM vì deterministic) |
| 11 | `"so sánh Amio và ZGoo"` | `compare_vehicles` slot models=[amio,zgoo] | pass | `compare_vehicles(["amio","zgoo"])` | rule → LLM |
| 12 | `"xe khác đi"` (sau recommend) | `recommend_vehicle` reason=recommendation_reentry_choice | ask | — | rule → ask_clarify |
| 13 | `"xe máy xăng Honda"` | unclear (Jev không nhận ra) | clarify | — | jev → ask_clarify |
| 14 | `"xe bị lỗi, thất vọng quá"` | `complaint` (detect_complaint + Jev) | pass | `create_complaint_ticket` + handoff | jev → tool |
| 15 | `"thuê pin tháng bao nhiêu?"` | `battery_policy` (rule) | pass | `search_policy_rag` + `get_battery_policy` inquiry_focus=battery_rental | rule → LLM |

> **Chú ý**: Các test case này được suy luận từ code path, chưa chạy thực tế trong session này.

---

## 10. Hạn chế Đã Biết

### 10.1 Hardcode giá trong executor prompt không sync với catalog
File: `app/executor.py` L41-50. Giá và model name hardcoded literal. Nếu VinFast ra mẫu mới hoặc đổi giá, phải sửa cả `data_v4/structured/vehicles.json` **và** `app/executor.py` riêng.

### 10.2 Dealer locations không match
`data/operational/dealer_locations.json` — cấu trúc `locations: []` rỗng hoặc logic match tên tỉnh không chính xác. Kết quả: mọi query showroom trả về `locations: []` dù user nhập đúng tỉnh.

### 10.3 Luồng B hoàn toàn disconnected
`src/` và `app/` là hai server riêng. Không có API bridge, không có shared session store. Nếu chạy cả hai cùng lúc, user sẽ giao tiếp với một trong hai, không có cách nào route sang luồng kia.

### 10.4 Luồng B hiện lỗi khi start
`src/main.py` lifespan gọi `init_db()`, `seed_vehicles()`, `seed_stores()`. Nếu fail → server không start. `agent_graph = build_agent_graph()` ở module level trong `src/agent/graph.py` — import failure ở bất kỳ dependency nào cũng khiến toàn bộ `src` package unimportable.

### 10.5 Catalog đọc từ file tĩnh, không reload
`@lru_cache` trên `catalog()` — nếu cập nhật `vehicles.json` lúc server đang chạy, phải restart. Không có invalidation mechanism.

### 10.6 Verifier không check tên model, chỉ check số
`verify()` dùng `_numeric_values()` để so sánh số trong response với số trong evidence. Không verify tên model, URL. LLM có thể hallucinate tên xe nhưng verifier không bắt được.

### 10.7 GPT Fallback intent không có few-shot nếu thiếu file
```python
# app/nlu/intent_llm.py L23-24
path = Path(__file__).resolve().parents[2] / "eval/cases.jsonl"
if path.exists():
    ...
```
Nếu `eval/cases.jsonl` không tồn tại, GPT fallback vẫn gọi nhưng không có ví dụ. Hiệu quả phân loại sẽ giảm.

### 10.8 Không có explicit out-of-domain refusal trong Luồng A
Câu hỏi hoàn toàn ngoài domain (ví dụ: "hôm nay trời thế nào?") → Jev trả `unclear` → clarification chung "Bạn muốn tư vấn chọn xe, hỏi thông tin mẫu xe hay tìm cửa hàng?" thay vì từ chối rõ ràng.

### 10.9 `max_tool_steps` giới hạn 5 nhưng một số intent gọi 3 tool
Intent `battery_policy` không có model có thể gọi tới 3 tool: `search_policy_rag` + `get_battery_policy` + `get_catalog_overview`. Còn `vehicle_info` với safety + model cụ thể cũng có thể 2 tool. Không gần giới hạn nhưng cần theo dõi nếu thêm tool.

### 10.10 `pending_clarification` có thể stale
Logic xóa pending phức tạp (L1625-1638 graph.py). Một số edge case khi user chuyển topic đột ngột có thể để lại pending cũ không xóa đúng → lượt tiếp theo bị route sai intent.

---

## Phụ lục: File Map Nhanh

| File | Vai trò |
|------|---------|
| `app/main.py` | FastAPI entry point Luồng A, JWT auth, rate limit, SSE streaming |
| `app/graph.py` | Toàn bộ orchestration graph Luồng A (1692 dòng) |
| `app/executor.py` | Gọi LLM sinh response từ evidence JSON |
| `app/guardrails.py` | Tool input validation + số-based verifier |
| `app/verifier.py` | Verify response (wrapper của guardrails) |
| `app/templates.py` | Template/rule-based response (không dùng LLM) |
| `app/config.py` | Tất cả settings, CostAssumptions |
| `app/nlu/rules.py` | Deterministic intent routing |
| `app/nlu/classifier.py` | Jev adapter + FakeClassifier/UnavailableClassifier |
| `app/nlu/intent_llm.py` | GPT fallback intent classifier |
| `app/nlu/slots.py` | Regex slot extraction + bitmask |
| `app/nlu/workflow.py` | recommendation_plan, quick_menu |
| `app/nlu/schema.py` | Pydantic models: IntentResult, ConversationState |
| `app/tools/catalog.py` | search_vehicles, get_vehicle, get_catalog_* |
| `app/tools/rag.py` | search_policy_rag từ jsonl chunks |
| `app/tools/calculations.py` | estimate_installment, compare_with_gasoline |
| `app/tools/hitl.py` | handoff_to_human, create_complaint_ticket |
| `data_v4/structured/vehicles.json` | Catalog xe tĩnh |
| `data_v4/policies/policies.json` | Chính sách pin, bảo hành |
| `data_v4/rag/processed/rag_chunks.jsonl` | RAG chunks |
| `src/agent/graph.py` | LangGraph graph Luồng B (async) |
| `src/agent/scope/service.py` | classify_scope() Luồng B |
| `src/agent/response/faq.py` | Deterministic FAQ matching Luồng B |
| `src/main.py` | FastAPI entry point Luồng B |
