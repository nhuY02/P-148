# Báo cáo Kiến trúc: Phân tích Backend Song song (app/ và src/)

> **Ngày thực hiện:** 15/10/2026  
> **Phạm vi:** Đối chiếu trực tiếp mã nguồn thực tế tại kho code `e:\P-148`, hoàn toàn không suy đoán.  
> **Nguyên tắc:** Chỉ đọc code, không sửa, không xóa, không di chuyển bất kỳ file nào.

---

## 1. Entrypoint thật khi deploy

### 1.1. Lệnh chạy server khi khởi động và module được trỏ tới

Mọi cấu hình triển khai và khởi chạy của dự án đều thống nhất trỏ vào **`app.main:app`**, hoàn toàn **không** chạy `src.main:app`. Cụ thể:

1. **[Dockerfile: Dòng 35](file:///e:/P-148/Dockerfile#L35):**
   ```dockerfile
   CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
   ```
   Container backend được build từ Dockerfile này.

2. **[docker-compose.yml: Dòng 20–26](file:///e:/P-148/docker-compose.yml#L20-L26):**
   ```yaml
   backend:
     build:
       context: .
       dockerfile: Dockerfile
     ports:
       - "127.0.0.1:${BACKEND_HOST_PORT:-8000}:8000"
   ```
   Service backend khởi động image build từ Dockerfile nêu trên.

3. **[run.ps1: Dòng 127–134](file:///e:/P-148/run.ps1#L127-L134):**
   ```powershell
   Invoke-Compose up --detach --build postgres backend
   ...
   $health = Invoke-RestMethod -Uri "http://localhost:$backendHostPort/health" -TimeoutSec 3
   ```
   Script điều phối khởi động container Docker (chạy `app.main:app`), sau đó kiểm tra health check tại cổng backend được ánh xạ.

4. **[README.md: Dòng 3](file:///e:/P-148/README.md#L3):**
   > *"Backend chuẩn của chuỗi REQ-00…REQ-16 là `app/`, chạy bằng FastAPI, LangGraph và Data v4. Thư mục `src/` là runtime cũ; không dùng `src.main:app` để chạy pipeline này."*

5. **render.yaml / Procfile:**
   - Không tồn tại trong root của repository.
   - Thư mục `render_vinfastudio` và `render_vinfastudio_v2` là các thư mục rỗng.

---

### 1.2. Frontend gọi API nào và các path đó định nghĩa ở đâu?

- **Base URL:** Được cấu hình qua biến môi trường `NEXT_PUBLIC_API_BASE_URL` (mặc định trỏ về `http://localhost:8000`).
- **Cơ chế tiền tố:** Toàn bộ request trong transport layer của frontend ([frontend/src/services/proposed-api.ts: Dòng 189](file:///e:/P-148/frontend/src/services/proposed-api.ts#L189)) đều tự động ghép prefix `/api/v1` theo cú pháp:
  ```typescript
  const url = new URL(`/api/v1${route}`, base);
  ```

#### Bảng đối chiếu các endpoint Frontend gọi và nơi định nghĩa thực tế trên Backend:

| Endpoint Frontend gọi | File Frontend gọi | Nơi định nghĩa trên Backend | Cơ chế xử lý |
| :--- | :--- | :--- | :--- |
| **`POST /api/v1/chat`** | [backend-chat-service.ts: L131](file:///e:/P-148/frontend/src/services/backend-chat-service.ts#L131) | [app/main.py: L281](file:///e:/P-148/app/main.py#L281) | Chạy qua LangGraph Luồng A (`_process_turn`) |
| **`POST /api/v1/chat/stream`** | [backend-chat-service.ts: L80](file:///e:/P-148/frontend/src/services/backend-chat-service.ts#L80) | [app/main.py: L365](file:///e:/P-148/app/main.py#L365) | Chạy qua LangGraph Luồng A (SSE Streaming) |
| **`GET /api/v1/vehicles`** | [proposed-api.ts: L138](file:///e:/P-148/frontend/src/services/proposed-api.ts#L138) | [app/main.py: L417](file:///e:/P-148/app/main.py#L417) | Đọc trực tiếp từ `data_v4/structured/vehicles.json` |
| **`GET /api/v1/vehicles/{id}`** | [proposed-api.ts: L141](file:///e:/P-148/frontend/src/services/proposed-api.ts#L141) | [app/main.py: L422](file:///e:/P-148/app/main.py#L422) | Đọc trực tiếp từ `data_v4/structured/vehicles.json` |
| **`POST /api/v1/vehicles/compare`** | [proposed-api.ts: L142](file:///e:/P-148/frontend/src/services/proposed-api.ts#L142) | [app/main.py: L494](file:///e:/P-148/app/main.py#L494) | Đọc từ `_catalog_rows()` trong `app/main.py` |
| **`GET /api/v1/stores`** | [proposed-api.ts: L143](file:///e:/P-148/frontend/src/services/proposed-api.ts#L143) | [app/main.py: L504](file:///e:/P-148/app/main.py#L504) | Đọc từ `data_v4/operational/dealer_locations.json` |
| **`GET /api/v1/services`** | [proposed-api.ts: L144](file:///e:/P-148/frontend/src/services/proposed-api.ts#L144) | [app/main.py: L519](file:///e:/P-148/app/main.py#L519) | Trả về dữ liệu từ `frontend_stores()` |
| **`GET /api/v1/campaigns`** | [proposed-api.ts: L145](file:///e:/P-148/frontend/src/services/proposed-api.ts#L145) | [app/main.py: L524](file:///e:/P-148/app/main.py#L524) | Trả về danh sách rỗng (stub) |
| **`GET /api/v1/external-lookups`** | [proposed-api.ts: L146](file:///e:/P-148/frontend/src/services/proposed-api.ts#L146) | [app/main.py: L529](file:///e:/P-148/app/main.py#L529) | Trả về template link Google Maps |
| **`POST /api/v1/recommendations`** | [proposed-api.ts: L147](file:///e:/P-148/frontend/src/services/proposed-api.ts#L147) | [app/main.py: L550](file:///e:/P-148/app/main.py#L550) | Lọc xe theo budget từ `_catalog_rows()` |
| **`GET /api/v1/tools/cost/profiles`** | [proposed-api.ts: L170](file:///e:/P-148/frontend/src/services/proposed-api.ts#L170) | [src/api/endpoints/calculators.py: L31](file:///e:/P-148/src/api/endpoints/calculators.py#L31) | Mount vào `app/main.py: L487` qua `include_router` |
| **`POST /api/v1/tools/cost/estimate`** | [proposed-api.ts: L171](file:///e:/P-148/frontend/src/services/proposed-api.ts#L171) | [src/api/endpoints/calculators.py: L40](file:///e:/P-148/src/api/endpoints/calculators.py#L40) | Mount vào `app/main.py: L487` qua `include_router` |
| **`POST /api/v1/tools/installment/estimate`** | [proposed-api.ts: L173](file:///e:/P-148/frontend/src/services/proposed-api.ts#L173) | [src/api/endpoints/calculators.py: L56](file:///e:/P-148/src/api/endpoints/calculators.py#L56) | Mount vào `app/main.py: L487` qua `include_router` |
| **`POST /api/v1/tools/stores/nearby`** | [proposed-api.ts: L175](file:///e:/P-148/frontend/src/services/proposed-api.ts#L175) | [src/api/endpoints/calculators.py: L75](file:///e:/P-148/src/api/endpoints/calculators.py#L75) | Mount vào `app/main.py: L487` qua `include_router` |
| **`POST /api/v1/auth/login`** | [auth-api.ts: L8](file:///e:/P-148/frontend/src/services/auth-api.ts#L8) | [app/main.py: L601](file:///e:/P-148/app/main.py#L601) | **Bản Mock in-memory** (dict `_USERS`), không check pass |
| **`POST /api/v1/auth/register`** | [auth-api.ts: L9](file:///e:/P-148/frontend/src/services/auth-api.ts#L9) | [app/main.py: L614](file:///e:/P-148/app/main.py#L614) | **Bản Mock in-memory** (dict `_USERS`), lưu pass trần |
| **`GET /api/v1/auth/me`** | [auth-api.ts: L10](file:///e:/P-148/frontend/src/services/auth-api.ts#L10) | [app/main.py: L627](file:///e:/P-148/app/main.py#L627) | **Bản Mock in-memory** (decode JWT trả về profile) |
| **`POST /api/v1/leads`** | [auth-api.ts: L23](file:///e:/P-148/frontend/src/services/auth-api.ts#L23) | [app/main.py: L682](file:///e:/P-148/app/main.py#L682) | **Bản Mock in-memory** (list `_LEADS`), không check token |
| **`GET /api/v1/leads/mine`** | [auth-api.ts: L25](file:///e:/P-148/frontend/src/services/auth-api.ts#L25) | [app/main.py: L704](file:///e:/P-148/app/main.py#L704) | **Bản Mock in-memory** (trả về toàn bộ `_LEADS`, không lọc) |
| **`GET /api/v1/leads`** | [auth-api.ts: L26](file:///e:/P-148/frontend/src/services/auth-api.ts#L26) | [app/main.py: L709](file:///e:/P-148/app/main.py#L709) | **Bản Mock in-memory** (trả về toàn bộ `_LEADS`, không check role) |
| **`PATCH /api/v1/leads/{id}/status`** | [auth-api.ts: L27](file:///e:/P-148/frontend/src/services/auth-api.ts#L27) | [app/main.py: L714](file:///e:/P-148/app/main.py#L714) | **Bản Mock in-memory** (update trên list `_LEADS`) |

---

## 2. Bản đồ phụ thuộc giữa `app/` và `src/`

### 2.1. Import từ `app/` sang `src/`
Trong toàn bộ thư mục `app/`, chỉ có đúng **3 vị trí** (4 file import) trỏ sang `src/`:

1. **[app/main.py: Dòng 485](file:///e:/P-148/app/main.py#L485):**
   ```python
   from src.api.endpoints.calculators import router as calculators_router
   app.include_router(calculators_router, prefix="/api/v1")
   ```
   *Mục đích:* Dùng router tính toán chi phí, trả góp và tìm đại lý lân cận từ `src`.

2. **[app/nlu/intent_llm.py: Dòng 40 & 49](file:///e:/P-148/app/nlu/intent_llm.py#L40):**
   ```python
   from src.rag.embeddings import embedding_service
   ```
   *Mục đích:* Dùng service tạo vector embedding để tính khoảng cách cosine giữa câu hỏi người dùng và các mẫu intent khi Jev không phân loại được.

3. **[app/graph.py: Dòng 1096–1097](file:///e:/P-148/app/graph.py#L1096-L1097):**
   ```python
   from src.agent.contracts import Answerability, QueryClass, RetrievalNeed, ScopeDecision, ScopeKind
   from src.agent.response.faq import match_faq
   ```
   *Mục đích:* Thử nghiệm tích hợp chức năng tra cứu FAQ tự động của Luồng B vào pipeline Luồng A.

### 2.2. Import từ `src/` sang `app/`
- **Kết quả kiểm tra toàn diện:** **0 import**. Không có bất kỳ dòng code nào trong `src/` import ngược lại `app/`. Hai thư mục phát triển hoàn toàn độc lập, `src/` không hề biết đến sự tồn tại của `app/`.

### 2.3. Các file trong `src/` KHÔNG có file nào import tới (Code mồ côi)
Sau khi quét liên kết từ `app/`, `tests/`, `scripts/` và `chat_cli_lab/`, có tới **hơn 80% số file trong `src/` là code mồ côi** đối với runtime thật đang chạy:

- **Entrypoint & Router mồ côi:**
  - `src/main.py`: Ứng dụng FastAPI cũ hoàn chỉnh nhưng không bao giờ được chạy.
  - `src/api/routes.py`: Router tổng cũ gom các endpoint cũ, không được mount vào `app.main`.
- **API Endpoints bị bỏ rơi (do `app/main.py` viết đè):**
  - `src/api/endpoints/auth.py`: Chứa login/register chuẩn kết nối DB và băm pass, nhưng bị bỏ rơi vì `app/main.py` dùng mock.
  - `src/api/endpoints/leads.py`: Chứa quản lý lead chuẩn kết nối DB, bị bỏ rơi vì `app/main.py` dùng mock.
  - `src/api/endpoints/catalog.py`: Endpoints catalog cũ truy vấn SQLAlchemy.
  - `src/api/endpoints/chat.py`, `health.py`, `recommendations.py`, `vehicles.py`.
- **Agent LangGraph cũ (Luồng B bị cô lập):**
  - `src/agents/graph.py`, `src/agents/router.py`, `src/agents/llm_chat.py` và toàn bộ thư mục `src/agents/nodes/*` (`answer_qa.py`, `calculate_cost.py`, `compare_vehicle.py`, `recommend_vehicle.py`, `vehicle_lookup.py`...).
  - `src/agent/graph.py`, `src/agent/orchestrator.py` (chỉ có 1 script test cũ `run_chat_acceptance.py` gọi tới).
- **Hệ thống Guardrails & Observability trùng lặp:**
  - `src/guardrails/input_guard.py`, `src/guardrails/output_guard.py` (không ai dùng, `app/` dùng `app/guardrails.py`).
  - `src/observability/logger.py`, `metrics.py`, `tracing.py` (không ai dùng, `app/` dùng `app/telemetry.py`).
- **File backup tồn đọng:**
  - `src/api/endpoints/catalog.py.before-maps-data-v4.bak`
  - `src/db/seed.py.before-maps-data-v4.bak`

### 2.4. Sự tồn tại song song của hai bộ Model, hai bộ cấu hình DB và hai hệ thống Migration

Dự án đang chứa **2 bộ cấu hình cơ sở dữ liệu song song và xung đột nhau**:

| Tiêu chí | Bộ 1: Thuộc `app/` (Đang chạy thật) | Bộ 2: Thuộc `src/` (Bị cô lập) |
| :--- | :--- | :--- |
| **Engine & Session** | [app/persistence.py: L21-L26](file:///e:/P-148/app/persistence.py#L21-L26) (`engine`, `SessionLocal`) | [src/db/session.py: L14-L21](file:///e:/P-148/src/db/session.py#L14-L21) (`engine`, `SessionLocal`) |
| **Base Class** | `app.persistence.Base` | `src.db.base.Base` |
| **Các Model / Bảng quản lý** | - `SessionRow` (`sessions`)<br>- `ConversationRow` (`conversations`)<br>- `MessageRow` (`messages`)<br>- `HandoffRow` (`handoffs`)<br>- `LLMCallRow` (`llm_calls`) | - `User` (`app_users`)<br>- `Lead` (`leads`)<br>- `Conversation` (`conversations`)<br>- `Message` (`messages`)<br>- `CustomerProfile` (`customer_profiles`)<br>- `Vehicle` (`vehicles`)<br>- `Store` (`stores`) |
| **Alembic Config** | [app/alembic.ini](file:///e:/P-148/app/alembic.ini) | [alembic.ini](file:///e:/P-148/alembic.ini) (nằm ở thư mục gốc) |
| **Thư mục Migration** | [app/migrations/versions](file:///e:/P-148/app/migrations/versions) (có 2 file migration thật `0001_...`, `0002_...`) | [src/db/migrations/versions](file:///e:/P-148/src/db/migrations/versions) (thư mục rỗng, chỉ có `__init__.py`) |
| **Khởi tạo bảng (init)** | `app/persistence.py: init_db()` chạy `alembic upgrade head` lúc startup | `src/db/seed.py: init_db()` gọi `Base.metadata.create_all()` |
| **Hiện trạng runtime** | **Đang kết nối PostgreSQL thật** và tự chạy migration khi Docker khởi động | **Không được gọi trong vòng đời của server thật** |

---

## 3. Danh mục chức năng theo từng bên

Bảng tổng hợp chi tiết hiện trạng mã nguồn của từng chức năng nghiệp vụ:

| Chức năng | Nằm ở `app/` | Nằm ở `src/` | Bản đang chạy thật | Bản chưa nối / Code thừa |
| :--- | :--- | :--- | :--- | :--- |
| **Auth / Đăng ký / Đăng nhập** | [app/main.py: L601-L643](file:///e:/P-148/app/main.py#L601) | [src/api/endpoints/auth.py](file:///e:/P-148/src/api/endpoints/auth.py) | `app/main.py` (Mock in-memory) | `src/api/endpoints/auth.py` (chưa nối) |
| **Băm mật khẩu (Hash)** | Không có (Lưu plaintext trần) | [src/services/auth_service.py: L27](file:///e:/P-148/src/services/auth_service.py#L27) (PBKDF2-HMAC-SHA256) | `app/main.py` (Plaintext) | `src/services/auth_service.py` (chưa nối) |
| **Quản lý Users (DB)** | Không có model (dùng dict `_USERS`) | [src/models/user.py](file:///e:/P-148/src/models/user.py) (Bảng `app_users`) | `app/main.py` (RAM dict `_USERS`) | `src/models/user.py` (chưa nối) |
| **Quản lý Leads (Đặt cọc/Trả góp)** | Không có model (dùng list `_LEADS`) | [src/models/lead.py](file:///e:/P-148/src/models/lead.py) & [src/api/endpoints/leads.py](file:///e:/P-148/src/api/endpoints/leads.py) | `app/main.py` (RAM list `_LEADS`) | `src/models/lead.py` và `src/api/endpoints/leads.py` (chưa nối) |
| **Conversations / Messages** | [app/persistence.py: L40-L60](file:///e:/P-148/app/persistence.py#L40) | [src/models/conversation.py](file:///e:/P-148/src/models/conversation.py) | `app/persistence.py` (Lưu Postgres) | `src/models/conversation.py` (chưa nối) |
| **Handoffs / LLM Calls Telemetry** | [app/persistence.py: L61-L86](file:///e:/P-148/app/persistence.py#L61) | Không có | `app/persistence.py` (Lưu Postgres) | Không có |
| **FAQ Tra cứu câu hỏi thường gặp** | [app/graph.py: L1095-L1130](file:///e:/P-148/app/graph.py#L1095) | [src/agent/response/faq.py](file:///e:/P-148/src/agent/response/faq.py) & [src/db/faq_content.json](file:///e:/P-148/src/db/faq_content.json) | `app/graph.py` gọi hàm từ `src/agent/response/faq.py` | `src/agent/response/faq.py` (Đang bị lỗi khi chạy thực tế) |
| **Nhận diện ý định (NLU)** | [app/nlu/classifier.py](file:///e:/P-148/app/nlu/classifier.py) & [intent_llm.py](file:///e:/P-148/app/nlu/intent_llm.py) (Jev + Rule) | [src/rag/intent.py](file:///e:/P-148/src/rag/intent.py) & [src/agent/scope/](file:///e:/P-148/src/agent/scope/) | `app/nlu/*` (Luồng A chính thức) | `src/rag/intent.py` & `src/agent/scope/` (Code thừa) |
| **Orchestrator (LangGraph)** | [app/graph.py](file:///e:/P-148/app/graph.py) (Pipeline stateful hoàn chỉnh) | [src/agent/graph.py](file:///e:/P-148/src/agent/graph.py) & [src/agents/graph.py](file:///e:/P-148/src/agents/graph.py) | `app/graph.py` (Đang chạy thật) | `src/agent/graph.py` & `src/agents/graph.py` (Code thừa) |
| **Catalog xe** | [app/tools/catalog.py](file:///e:/P-148/app/tools/catalog.py) (Đọc JSON Data v4) | [src/tools/catalog.py](file:///e:/P-148/src/tools/catalog.py) & [src/models/vehicle.py](file:///e:/P-148/src/models/vehicle.py) | `app/tools/catalog.py` (Đang chạy thật) | `src/tools/catalog.py` & `src/models/vehicle.py` (Code thừa) |
| **RAG / Vector search** | Không dùng vector store (dùng RAG file JSON) | [src/rag/vector_store.py](file:///e:/P-148/src/rag/vector_store.py), `retriever.py`, `chunker.py` | Không chạy vector DB | Toàn bộ `src/rag/*` (trừ `embeddings.py` được import lấy hàm) |
| **Tính chi phí / Trả góp** | [app/tools/calculations.py](file:///e:/P-148/app/tools/calculations.py) (Dùng cho AI bot) | [src/tools/cost_calculator.py](file:///e:/P-148/src/tools/cost_calculator.py) & [installment_calculator.py](file:///e:/P-148/src/tools/installment_calculator.py) | **Cả hai:** Bot dùng `app/tools`, Frontend Web dùng `src/tools` qua endpoint `/api/v1/tools/*` | Không có thừa, nhưng bị phân mảnh 2 nơi |
| **Showroom / Cửa hàng** | [app/main.py: L504](file:///e:/P-148/app/main.py#L504) (Đọc JSON operational) | [src/tools/store_locator.py](file:///e:/P-148/src/tools/store_locator.py) & [src/models/store.py](file:///e:/P-148/src/models/store.py) | `app/main.py` (API stores) và `src/tools/store_locator.py` (API nearby) | `src/models/store.py` (chưa nối) |

---

## 4. Trùng lặp và xung đột

### 4.1. Chức năng bị viết hai lần

1. **Xác thực người dùng (Auth):**
   - *Bản chạy thật:* [app/main.py: L601-L643](file:///e:/P-148/app/main.py#L601-L643) lưu biến dict `_USERS` trong RAM, mật khẩu lưu trần (plaintext), không băm, tự cấp quyền `staff` nếu email chứa chữ "staff".
   - *Bản chưa dùng:* [src/api/endpoints/auth.py](file:///e:/P-148/src/api/endpoints/auth.py) kết nối PostgreSQL qua `SessionLocal`, băm mật khẩu bằng `src/services/auth_service.py` (PBKDF2 100.000 vòng lặp).
2. **Quản lý đơn yêu cầu (Leads):**
   - *Bản chạy thật:* [app/main.py: L682-L723](file:///e:/P-148/app/main.py#L682-L723) lưu biến list `_LEADS` trong RAM, không lưu ID khách hàng, trả toàn bộ đơn cho bất kỳ ai gọi API.
   - *Bản chưa dùng:* [src/api/endpoints/leads.py](file:///e:/P-148/src/api/endpoints/leads.py) + [src/models/lead.py](file:///e:/P-148/src/models/lead.py) lưu bảng `leads` có khóa ngoại `user_id` và phân quyền kiểm tra `require_staff`.
3. **Bộ máy Agent LangGraph:**
   - *Bản chạy thật:* [app/graph.py](file:///e:/P-148/app/graph.py) (StateGraph của chuỗi REQ-00...REQ-16, xử lý slot extraction, classifier, verifier).
   - *Bản chưa dùng:* `src/agents/graph.py` và `src/agent/graph.py` (2 bản LangGraph cũ của thành viên khác, cấu trúc State khác hoàn toàn).
4. **Công cụ tính toán chi phí / trả góp:**
   - *Bản 1:* [app/tools/calculations.py](file:///e:/P-148/app/tools/calculations.py) được gọi bởi AI Agent khi chat.
   - *Bản 2:* [src/tools/cost_calculator.py](file:///e:/P-148/src/tools/cost_calculator.py) và [src/tools/installment_calculator.py](file:///e:/P-148/src/tools/installment_calculator.py) được gọi bởi giao diện web `/cost` và `/installment`. Hai file này tính toán độc lập, công thức và dữ liệu đầu vào có thể chệch nhau.

### 4.2. Xung đột tên bảng, tên Model và Biến môi trường

1. **Xung đột tên bảng `conversations`:**
   - Trong [app/persistence.py: L40](file:///e:/P-148/app/persistence.py#L40): Bảng `conversations` có các cột: `id`, `status`, `owner_id` (String 100), `state_json`, `created_at`, `updated_at`.
   - Trong [src/models/conversation.py: L15](file:///e:/P-148/src/models/conversation.py#L15): Bảng `conversations` lại có các cột: `id`, `user_id` (ForeignKey trỏ vào `app_users.id`), `status`, `summary`, `state_json`, `created_at`, `updated_at`.
   - *Hậu quả xung đột:* Nếu cả 2 cùng chạy trên một database PostgreSQL, chúng sẽ xung đột cấu trúc cột (cột `owner_id` vs `user_id`).
2. **Xung đột bảng `messages`:**
   - Trong [app/persistence.py: L55](file:///e:/P-148/app/persistence.py#L55): Python attribute là `session_id`, nhưng mapped column ép tên thành `"conversation_id"`.
   - Trong `src/models/conversation.py`: Dùng quan hệ `relationship("Message", back_populates="conversation")`.
3. **Xung đột biến môi trường cấu hình DB (`DATABASE_URL`):**
   - [app/config.py](file:///e:/P-148/app/config.py): Đọc biến `DATABASE_URL` trực tiếp, nếu thiếu thì fallback sang SQLite local `data/intent_pipeline.db`.
   - [src/config.py](file:///e:/P-148/src/config.py): Tự ghép nối từ `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` nếu `DATABASE_URL` không có.
4. **Xung đột `JWT_SECRET_KEY`:**
   - `app/main.py`: Bản lịch sử từng có secret JWT mặc định; runtime hiện tại cần secret riêng từ biến môi trường.
   - `src/services/auth_service.py`: Nếu thiếu, fallback tự sinh ngẫu nhiên `secrets.token_urlsafe(48)` (khiến token hết hạn ngay khi reload tiến trình).

---

## 5. Phần của `src/` có giá trị nên giữ lại

### 5.1. File trong `src/` đang được dùng thật (Tuyệt đối KHÔNG xóa)
Các file này đang được runtime chính thức hoặc Frontend gọi trực tiếp:
1. **[src/api/endpoints/calculators.py](file:///e:/P-148/src/api/endpoints/calculators.py):** Được `app/main.py: L485` include trực tiếp vào router chính.
2. **[src/tools/cost_calculator.py](file:///e:/P-148/src/tools/cost_calculator.py):** Được `calculators.py` gọi để phục vụ trang tính chi phí `/cost`.
3. **[src/tools/installment_calculator.py](file:///e:/P-148/src/tools/installment_calculator.py):** Được `calculators.py` gọi để phục vụ trang trả góp `/installment`.
4. **[src/tools/store_locator.py](file:///e:/P-148/src/tools/store_locator.py):** Được `calculators.py` gọi để tìm đại lý theo tọa độ GPS.
5. **[src/rag/embeddings.py](file:///e:/P-148/src/rag/embeddings.py):** Được `app/nlu/intent_llm.py: L40` gọi để tính toán vector embedding.
6. **[src/agent/contracts.py](file:///e:/P-148/src/agent/contracts.py) & [src/agent/response/faq.py](file:///e:/P-148/src/agent/response/faq.py):** Được `app/graph.py: L1096` gọi cho nhánh xử lý FAQ.

### 5.2. File chưa được dùng nhưng RẤT ĐÁNG TÁI SỬ DỤNG
Đây là các file có chất lượng kỹ thuật tốt, giải quyết triệt để các lỗ hổng bảo mật và mất dữ liệu hiện tại:
1. **[src/services/auth_service.py](file:///e:/P-148/src/services/auth_service.py):**
   - *Chất lượng:* Rất tốt. Triển khai băm mật khẩu an toàn với `PBKDF2-HMAC-SHA256`, 16 bytes salt ngẫu nhiên, xác thực password chuẩn `hmac.compare_digest`.
   - *Cần sửa gì để dùng:* Cố định `JWT_SECRET_KEY` đọc từ `app.config.get_settings()`, dùng chung DB Session với `app/persistence.py`.
2. **[src/models/user.py](file:///e:/P-148/src/models/user.py):**
   - *Chất lượng:* Chuẩn SQLAlchemy Declarative. Bảng `app_users` có cột `hashed_password`, `role`, `email` unique index.
   - *Cần sửa gì để dùng:* Đổi kế thừa từ `src.db.base.Base` sang `app.persistence.Base` để gộp vào chung hệ thống migration của `app`.
3. **[src/models/lead.py](file:///e:/P-148/src/models/lead.py):**
   - *Chất lượng:* Chuẩn SQLAlchemy. Bảng `leads` có khóa ngoại `user_id` liên kết `app_users.id`, lưu vết `status`, `customer_name`, `customer_phone`.
   - *Cần sửa gì để dùng:* Đổi kế thừa sang `app.persistence.Base`, điều chỉnh khóa ngoại `conversation_id` khớp với `ConversationRow.id` của `app/persistence.py`.
4. **[src/api/endpoints/auth.py](file:///e:/P-148/src/api/endpoints/auth.py) & [src/api/endpoints/leads.py](file:///e:/P-148/src/api/endpoints/leads.py):**
   - *Chất lượng:* Đã viết sẵn logic xác thực token, phân quyền `require_staff`, và lọc `Lead.user_id == current_user.id`.
   - *Cần sửa gì để dùng:* Thay dependency `get_db` từ `src.db.session` sang `app.persistence.get_session`, mount trực tiếp vào `app/main.py` để thay thế hoàn toàn phần mock in-memory.
5. **[src/db/faq_content.json](file:///e:/P-148/src/db/faq_content.json):**
   - *Chất lượng:* Chứa tập dữ liệu câu hỏi và câu trả lời FAQ được chuẩn bị sẵn, rất hữu ích cho việc hoàn thiện logic Luồng B.

### 5.3. File chắc chắn là code thừa (An toàn để dọn dẹp)
Các file này không có bất kỳ kết nối nào tới app runtime thực tế và hoàn toàn bị thay thế bởi `app/`:
- `src/main.py` (App FastAPI mồ côi)
- `src/api/routes.py` (Router mồ côi)
- `src/agents/` (Toàn bộ thư mục LangGraph cũ)
- `src/agent/graph.py`, `src/agent/orchestrator.py`, `src/agent/state.py`
- `src/guardrails/input_guard.py`, `src/guardrails/output_guard.py`
- `src/observability/logger.py`, `metrics.py`, `tracing.py`
- `src/api/compatibility/vehicle_adapter.py`
- Các file `.bak` (`catalog.py.before-maps-data-v4.bak`, `seed.py.before-maps-data-v4.bak`)

---

## 6. Đề xuất hợp nhất (Roadmap thống nhất Backend)

### 6.1. Chọn kiến trúc nào làm nền tảng? Lý do?
- **Lựa chọn:** Chọn **`app/` làm kiến trúc nền tảng duy nhất**.
- **Lý do:**
  1. `app/` là runtime chính thức đang chạy trên Docker, kết nối với Frontend Next.js, và đang phục vụ toàn bộ luồng AI Agent (REQ-00 đến REQ-16).
  2. `app/` sở hữu hệ thống NLU chuẩn (Jev + Rule-based + Evaluator) cùng pipeline LangGraph Luồng A đã vượt qua bộ test và eval 57 cases.
  3. `app/` đã có migration Alembic thật (`app/migrations`) đang vận hành trong container Docker với PostgreSQL.

### 6.2. Kế hoạch chuyển đổi và tái sử dụng từ `src/` sang `app/`

```
┌─────────────────────────────────────────────────────────────────┐
│                      KIẾN TRÚC NỀN TẢNG (app/)                  │
│                                                                 │
│  app/main.py ◄───────── Tiếp nhận các router chuẩn              │
│  app/persistence.py ◄── Tích hợp Model User & Lead             │
│                                                                 │
│  ▲ Tái sử dụng & di dời sang:                                   │
│  ├─ src/services/auth_service.py  ──► app/services/auth.py      │
│  ├─ src/models/user.py, lead.py   ──► app/persistence.py        │
│  ├─ src/tools/cost_calculator.py  ──► app/tools/finance/        │
│  ├─ src/tools/installment_...     ──► app/tools/finance/        │
│  ├─ src/tools/store_locator.py    ──► app/tools/dealers/        │
│  └─ src/rag/embeddings.py         ──► app/nlu/embeddings.py     │
└─────────────────────────────────────────────────────────────────┘
```

1. **Bước 1: Chuyển các công cụ tính toán sang `app/`:**
   - Di chuyển `src/tools/cost_calculator.py`, `installment_calculator.py`, `store_locator.py` vào `app/tools/`.
   - Cập nhật endpoint `app/main.py` để không còn import qua `src.api.endpoints.calculators`.
2. **Bước 2: Chuẩn hóa cơ sở dữ liệu Auth & Leads trong `app/persistence.py`:**
   - Bổ sung `UserRow` (`app_users`) và `LeadRow` (`leads`) vào `app/persistence.py`.
   - Tạo migration Alembic mới: `0003_add_users_and_leads_tables.py` trong `app/migrations/versions/`.
   - Di chuyển thuật toán băm mật khẩu từ `src/services/auth_service.py` vào `app/services/auth.py`.
3. **Bước 3: Thay thế các Mock Endpoint trong `app/main.py`:**
   - Xóa bỏ 2 biến RAM `_USERS` và `_LEADS`.
   - Viết lại các endpoint `/api/v1/auth/login`, `/api/v1/auth/register`, `/api/v1/auth/me`, `/api/v1/leads`, `/api/v1/leads/mine`, `/api/v1/leads/{id}/status` kết nối trực tiếp vào `SessionLocal` của `app/persistence.py`.
   - Bắt buộc kiểm tra JWT token, lọc lead theo `user_id`, và kiểm tra quyền `role == "staff"` trước khi trả dữ liệu hàng đợi.
4. **Bước 4: Sửa UX chuyển hướng tại Frontend:**
   - Tại [frontend/src/features/purchase/DepositView.tsx](file:///e:/P-148/frontend/src/features/purchase/DepositView.tsx): Lưu tạm dữ liệu form vào `sessionStorage` và thêm tham số `?redirect=/deposit` khi bấm nút đăng nhập.
   - Tại [frontend/src/features/auth/AuthView.tsx](file:///e:/P-148/frontend/src/features/auth/AuthView.tsx): Sau khi đăng nhập thành công, kiểm tra query parameter `redirect` để đưa người dùng quay lại đúng trang `/deposit` và tự động khôi phục lại form đã điền.

### 6.3. Thứ tự thực hiện và Phân tích Rủi ro

| Giai đoạn | Hành động | Rủi ro có thể xảy ra nếu làm sai | Cách phòng ngừa |
| :--- | :--- | :--- | :--- |
| **Giai đoạn 1** | Tách router calculators và embeddings khỏi `src/` | Giao diện tính chi phí (`/cost`) hoặc NLU fallback bị lỗi import (ModuleNotFoundError) | Chạy kiểm thử pytest `test_calculation_tools.py` và kiểm tra endpoint `/api/v1/tools/*` ngay sau khi chuyển |
| **Giai đoạn 2** | Thêm bảng `app_users` và `leads` vào migration Alembic của `app/` | Xung đột bảng nếu PostgreSQL đã có bảng `conversations` cũ từ trước | Viết migration Alembic chuẩn, dùng lệnh `alembic upgrade head` kiểm tra trên DB local trước |
| **Giai đoạn 3** | Thay thế mock Auth/Leads bằng DB thật | Tài khoản mẫu cũ không đăng nhập được do thiếu seed data | Bản cũ từng tự seed tài khoản; runtime hiện tại không còn tạo tài khoản mặc định |
| **Giai đoạn 4** | Dọn dẹp code thừa trong `src/` | Xóa nhầm file mà một script test hoặc file khác còn import ẩn | Chỉ xóa sau khi đã chạy full test suite (`python -m pytest`) và xác nhận 100% không còn file nào ngoài `src/` import tới |

---
*Báo cáo được lưu trữ chính thức tại file:* [`docs/dual_backend_architecture_report.md`](file:///e:/P-148/docs/dual_backend_architecture_report.md)
