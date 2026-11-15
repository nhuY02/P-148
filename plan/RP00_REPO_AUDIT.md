# REQ-00 — Khảo sát repo và xác nhận nền triển khai

## Kết luận điều hành

Repo có sẵn NLU/rule, một LangGraph workflow, catalog/policy tools, verifier, persistence, API staff, auth, eval và nhiều test. Tuy nhiên hiện có **hai đường triển khai không thống nhất** (`app/` và `src/`), còn API entrypoint `src.main` import `src.agent.orchestrator` nhưng thư mục `src/agent/` hiện không có file `.py`. Docker chạy `app.main:app`, trong khi README hướng dẫn chạy `src.main:app`. Vì vậy chưa thể giao REQ-01 trở đi như thể repo là một nền code thống nhất: trước hết cần chủ dự án chốt runtime/đường code chuẩn.

Không chạy test hoặc sửa code trong REQ-00. Nhận định về import được xác định bằng kiểm tra tĩnh; chưa xác minh bằng lệnh chạy ứng dụng.

## 1. Repo, chỉ dẫn và trạng thái hiện tại

- Không có `AGENTS.md` ở root. Có `frontend/AGENTS.md`, phạm vi giới hạn trong `frontend/`, nên không chi phối các requirement backend này.
- README/PRD/project charter còn nội dung template hoặc TODO; một số file được README dẫn chiếu (ví dụ `RUNBOOK.md`) hiện không có trong checkout.
- Working tree đã có nhiều thay đổi trước REQ-00: `app/`, `plan/`, `docs/OPEN_QUESTIONS.md`, eval/test mới là untracked; một số file root bị xóa và `.env.example`, Dockerfile, README có sửa đổi. Không reset, clean, restore hoặc ghi đè các thay đổi này ở requirement sau. File `.env` không được mở/đọc.

## 2. Kiến trúc/mã nguồn đã có

### `app/` pipeline

- Có `app/main.py`, `app/graph.py`, `app/nlu/{normalize,rules,intent_llm,schema}.py`, `app/tools/`, `app/persistence.py`, `app/verifier.py`, templates và executor.
- `app/graph.py` dùng LangGraph; rule-based routing đi trước, sau đó classifier hiện tại gọi OpenAI-compatible client qua `app/nlu/intent_llm.py` nếu rule không phân loại được. Không tìm thấy adapter Jev/TypeSafe trong runtime.
- Có persistence `sessions`, `conversations`, `messages`, `handoffs`, `llm_calls`; `app.persistence.init_db()` dùng `create_all` thay vì Alembic migration. Có giới hạn message length, max turns/session và cost/session; không thấy request/IP rate limiter trong dependency hay code được khảo sát.
- `/staff/handoffs` và resolve dùng `STAFF_API_KEY`. Nhưng chat dùng `session_id` do client gửi, `/sessions/{session_id}` trả state không có xác thực/ownership check trong endpoint hiện tại. PII được redaction bằng regex trước khi lưu message/state/ticket; đây không phải encryption và không thay thế authorization.
- Parser hiện tại trích tiền thành budget số trực tiếp; chưa có `amount_candidate`/`amount_role`/`deposit_amount` như prompt yêu cầu. Complaint keywords nằm trong code; không thấy `config/complaint_keywords.json`.

### `src/` backend/template

- Có FastAPI, SQLAlchemy models, JWT login, `require_role("staff")`, lead queue, catalog/recommendation/calculator endpoints và conversation service.
- `src/api/routes.py` import `src.agent.orchestrator.respond`; các Agent V2 modules được docs mô tả nhưng hiện `src/agent/` chỉ có thư mục con/cache, không có `.py` source. `src/api/endpoints/chat.py` vẫn là TODO. Do đó `src.main` hiện có import path chưa được cung cấp bởi source trong checkout; chưa chạy app để xác nhận runtime failure.
- Alembic được cấu hình nhưng `src/db/migrations/versions/` không có revision thực (chỉ `__init__.py`). `src/db/checkpointer.py` còn TODO. `src/main.py` dùng startup `create/seed` path.
- Auth staff role tồn tại ở `src/`; đây khác cơ chế API key trong `app/`.

### Entry point và cấu hình mâu thuẫn

- `Dockerfile` CMD chạy `uvicorn app.main:app`.
- README hướng dẫn `uvicorn src.main:app`; `src.main` include routes có import thiếu như trên.
- `requirements.txt` có FastAPI, LangGraph, SQLAlchemy, Alembic, psycopg, OpenAI và test tooling; không có SDK Jev/TypeSafe, Chroma đang comment. Không thấy dependency rate limiter.
- `.env.example` cấu hình `INTENT_MODEL`, `EXECUTOR_MODEL`, `INTENT_CONFIDENCE_MIN`, giới hạn cost/history/message/session và các giả định tính toán; model ở `src.config` bị khóa vào `gpt-6-luna`, khác yêu cầu prompt dùng `AGENT_MODEL` cấu hình được. Giá trị assumptions trong env example chưa được business xác nhận theo `docs/OPEN_QUESTIONS.md`.

## 3. Dữ liệu và nguồn sự thật

- `data_v4/structured/vehicles.json` là JSON nested (`schema_version`, `dataset`, `as_of`, `vehicles`), có **19 xe**, `as_of: 2026-10-09`; giá nằm trong `pricing.offers[]`, quãng đường trong `ranges[]`.
- `data_v4/policies/policies.json` có **5 policy**; không phải `data_v4/policies.json`. Có các policy thời hạn/eligibility; không được coi `null` fee là miễn phí hoặc tự suy ra chính sách.
- Không tồn tại các đường dẫn phẳng `data_v4/vehicles.json`, `data_v4/policies.json` như prompt ban đầu ghi; không có `config/assumptions.json`, `config/complaint_keywords.json` hoặc `data/operational/dealer_locations.json`.
- Có `data_v4/rag/` và dữ liệu/chunks, nhưng không có vector store cấu hình trong requirements. Prompt mới loại RAG/vector DB khỏi MVP, nên chưa cần mở lại quyết định vector backend.
- `docs/OPEN_QUESTIONS.md` đã ghi các điểm liên quan: assumptions chưa xác nhận, dealer locations thiếu, showroom URL/default model chưa chốt, PII encryption policy chưa có, catalog schema nested, tài liệu test gốc thiếu và tuổi tối thiểu không có trong data.

## 4. Tests và evaluation có sẵn

- Có test app pipeline (`tests/test_intent_pipeline.py`), test API/tool/RAG/Agent; `tests/conftest.py` cài provider tripwire để pytest không gọi provider thật.
- `eval/cases.jsonl` hiện có **57 case**; có `eval/run.py`, `eval/run_eval.py`, golden suites và report artifacts. `eval/run_eval.py` còn TODO. Không xác nhận coverage hay pass rate trong REQ-00; không chạy tests.
- `docs/OPEN_QUESTIONS.md` nêu file nguồn `bo_cau_hoi_test_ViVi.docx` không có; các 57 case hiện tại là case tự soạn, không được khẳng định thay thế hoàn toàn tài liệu thiếu.

## 5. Mức sẵn sàng theo Requirement ID

| Requirement | Kết quả khảo sát | Ghi chú trước khi giao |
|---|---|---|
| REQ-00 | Hoàn thành discovery | Cần chốt các câu hỏi bên dưới. |
| REQ-01–04 | Có phần tương đương trong `app/` | Chưa giao cho đến khi chốt runtime; adapter schema thực tế phải theo Data V4 nested. |
| REQ-05 | Intent enum/schema có trong `app/nlu/schema.py` | Cần tách contract classifier/probabilities theo yêu cầu Jev; hiện classifier schema trả thêm slots/free text/confidence. |
| REQ-06 | Chưa có Jev adapter | Chỉ làm sau khi có tài liệu chính thức/model/auth. |
| REQ-07 | State persistence hiện có ở `app/` và `src/` | Cần chốt runtime/session ownership; không dùng client-supplied session ID làm authorization. |
| REQ-08–09 | Nhiều tools/calculators có sẵn | Cần khảo sát từng tool/source/config trước khi sửa; assumptions đang là cấu hình mặc định chưa xác nhận. |
| REQ-10–12 | Verifier/HITL/auth hiện có một phần ở hai nhánh | Cần chốt một runtime và role/auth policy; app session endpoint cần ownership control. |
| REQ-13–14 | API, giới hạn và telemetry có một phần | Hai API contract khác nhau; logging ở `src/observability/logger.py` còn TODO. |
| REQ-15 | Có 57 eval case và nhiều tests | Cần rà nội dung/coverage khi đến task eval; không tính sẵn là đạt. |
| REQ-16 | Docker có và chọn `app.main` | README/entrypoint chưa khớp; không deploy ở task này. |

## 6. Chưa làm trong REQ-00

Không sửa code, không chọn runtime thay chủ dự án, không đổi schemas/data, không thêm Jev/LLM dependency, không thay đổi auth/session policy, không chạy test, không migrate DB và không deploy.

Chi tiết câu hỏi cần chủ dự án quyết định nằm trong [`RP_OPEN_QUESTIONS.md`](RP_OPEN_QUESTIONS.md).
