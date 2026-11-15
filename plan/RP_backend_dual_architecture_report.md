# BÁO CÁO KIẾN TRÚC TOÀN DIỆN: PHÂN TÍCH HAI HỆ THỐNG BACKEND SONG SONG (APP/ VÀ SRC/)

> **Ngày thực hiện:** 15/10/2026  
> **Nguyên tắc thẩm định:** Chỉ đọc mã nguồn thực tế, không suy đoán, không tô hồng. Trích dẫn chính xác file và số dòng code trong kho mã `e:\P-148`.  
> **Mục tiêu:** Xác định rõ kiến trúc nào đang chạy thật khi deploy, kiến trúc nào là code thừa/chưa tích hợp, đánh giá lỗ hổng bảo mật, toàn vẹn dữ liệu, và đề xuất lộ trình hợp nhất.

---

## MỤC LỤC
1. [Entrypoint thật khi Deploy & Luồng giao tiếp Frontend](#1-entrypoint-thật-khi-deploy--luồng-giao-tiếp-frontend)
2. [Bản đồ phụ thuộc giữa `app/` và `src/`](#2-bản-đồ-phụ-thuộc-giữa-app-và-src)
3. [Danh mục chức năng theo từng bên (Bảng đối chiếu)](#3-danh-mục-chức-năng-theo-từng-bên)
4. [Trùng lặp, Xung đột cấu trúc và Các Lỗ hổng Bảo mật Trọng yếu](#4-trùng-lặp-xung-đột-cấu-trúc-và-các-lỗ-hổng-bảo-mật-trọng-yếu)
   - 4.1. [Các chức năng bị viết hai lần](#41-các-chức-năng-bị-viết-hai-lần)
   - 4.2. [Xung đột tên bảng, Model và Biến môi trường](#42-xung-đột-tên-bảng-model-và-biến-môi-trường)
   - 4.3. [Kiểm toán Bảo mật & Phân quyền thực tế tại Backend](#43-kiểm-toán-bảo-mật--phân-quyền-thực-tế-tại-backend)
   - 4.4. [Ma trận phân quyền truy cập 17 trang Frontend](#44-ma-trận-phân-quyền-truy-cập-17-trang-frontend)
5. [Phần của `src/` có giá trị nên giữ lại](#5-phần-của-src-có-giá-trị-nên-giữ-lại)
6. [Đề xuất Hợp nhất Kiến trúc (Roadmap chi tiết & Phân tích Rủi ro)](#6-đề-xuất-hợp-nhất-kiến-trúc)

---

## 1. ENTRYPOINT THẬT KHI DEPLOY & LUỒNG GIAO TIẾP FRONTEND

### 1.1. Lệnh khởi chạy server thực tế
Mọi cấu hình triển khai, container hóa và script vận hành của dự án đều thống nhất trỏ vào module **`app.main:app`**, hoàn toàn **không** chạy `src.main:app`:

1. **[Dockerfile: Dòng 35](file:///e:/P-148/Dockerfile#L35):**
   ```dockerfile
   CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
   ```
   Đây là lệnh được thực thi khi build và chạy image container backend.

2. **[docker-compose.yml: Dòng 20–29](file:///e:/P-148/docker-compose.yml#L20-L29):**
   ```yaml
   backend:
     build:
       context: .
       dockerfile: Dockerfile
     environment:
       - DATABASE_URL=postgresql://vinfast:vinfast_dev_2026@postgres:5432/vinfast_db
     ports:
       - "127.0.0.1:${BACKEND_HOST_PORT:-8000}:8000"
   ```
   Compose khởi tạo service backend chạy image build từ Dockerfile trên cổng 8000.

3. **[run.ps1: Dòng 127–134](file:///e:/P-148/run.ps1#L127-L134):**
   ```powershell
   Invoke-Compose up --detach --build postgres backend
   ...
   $health = Invoke-RestMethod -Uri "http://localhost:$backendHostPort/health" -TimeoutSec 3
   ```
   Script điều phối kiểm tra kết nối tới Docker Engine, kích hoạt PostgreSQL cùng backend (`app.main:app`) và thăm dò endpoint `/health`.

4. **[README.md: Dòng 3](file:///e:/P-148/README.md#L3):**
   > *"Backend chuẩn của chuỗi REQ-00…REQ-16 là `app/`, chạy bằng FastAPI, LangGraph và Data v4. Thư mục `src/` là runtime cũ; không dùng `src.main:app` để chạy pipeline này."*

5. **render.yaml / Procfile:**
   - **Không tồn tại** file `render.yaml` hay `Procfile` ở thư mục gốc.
   - Thư mục `render_vinfastudio` và `render_vinfastudio_v2` là các thư mục rỗng.

---

### 1.2. Frontend gọi API nào và các endpoint được định nghĩa ở đâu?

- **Base URL:** Cấu hình qua biến môi trường `NEXT_PUBLIC_API_BASE_URL` (mặc định trỏ tới `http://localhost:8000`).
- **Prefix tự động:** Trong transport layer của frontend ([frontend/src/services/proposed-api.ts: Dòng 189](file:///e:/P-148/frontend/src/services/proposed-api.ts#L189)):
  ```typescript
  const url = new URL(`/api/v1${route}`, base);
  ```
  Tất cả các lời gọi API từ client đều tự động thêm tiền tố `/api/v1`.

#### Bảng chi tiết toàn bộ Endpoint Frontend gọi và vị trí xử lý trên Backend:

| Endpoint Frontend gọi | File Frontend gọi | File & Dòng định nghĩa trên Backend | Cơ chế xử lý thực tế |
| :--- | :--- | :--- | :--- |
| `POST /api/v1/chat` | [backend-chat-service.ts: L131](file:///e:/P-148/frontend/src/services/backend-chat-service.ts#L131) | [app/main.py: L281](file:///e:/P-148/app/main.py#L281) | Pipeline LangGraph Luồng A (`_process_turn`) |
| `POST /api/v1/chat/stream` | [backend-chat-service.ts: L80](file:///e:/P-148/frontend/src/services/backend-chat-service.ts#L80) | [app/main.py: L365](file:///e:/P-148/app/main.py#L365) | Luồng A SSE Streaming |
| `GET /api/v1/vehicles` | [proposed-api.ts: L138](file:///e:/P-148/frontend/src/services/proposed-api.ts#L138) | [app/main.py: L417](file:///e:/P-148/app/main.py#L417) | Đọc file `data_v4/structured/vehicles.json` |
| `GET /api/v1/vehicles/{id}` | [proposed-api.ts: L141](file:///e:/P-148/frontend/src/services/proposed-api.ts#L141) | [app/main.py: L422](file:///e:/P-148/app/main.py#L422) | Đọc file `data_v4/structured/vehicles.json` |
| `POST /api/v1/vehicles/compare`| [proposed-api.ts: L142](file:///e:/P-148/frontend/src/services/proposed-api.ts#L142) | [app/main.py: L494](file:///e:/P-148/app/main.py#L494) | Lấy dữ liệu từ hàm `_catalog_rows()` |
| `GET /api/v1/stores` | [proposed-api.ts: L143](file:///e:/P-148/frontend/src/services/proposed-api.ts#L143) | [app/main.py: L504](file:///e:/P-148/app/main.py#L504) | Đọc file `data_v4/operational/dealer_locations.json` |
| `GET /api/v1/services` | [proposed-api.ts: L144](file:///e:/P-148/frontend/src/services/proposed-api.ts#L144) | [app/main.py: L519](file:///e:/P-148/app/main.py#L519) | Trả về dữ liệu từ `frontend_stores()` |
| `GET /api/v1/campaigns` | [proposed-api.ts: L145](file:///e:/P-148/frontend/src/services/proposed-api.ts#L145) | [app/main.py: L524](file:///e:/P-148/app/main.py#L524) | Trả về mảng rỗng `[]` (stub) |
| `GET /api/v1/external-lookups`| [proposed-api.ts: L146](file:///e:/P-148/frontend/src/services/proposed-api.ts#L146) | [app/main.py: L529](file:///e:/P-148/app/main.py#L529) | Trả về Google Maps URL template |
| `POST /api/v1/recommendations`| [proposed-api.ts: L147](file:///e:/P-148/frontend/src/services/proposed-api.ts#L147) | [app/main.py: L550](file:///e:/P-148/app/main.py#L550) | Lọc xe theo budget từ `_catalog_rows()` |
| `GET /api/v1/tools/cost/profiles` | [proposed-api.ts: L170](file:///e:/P-148/frontend/src/services/proposed-api.ts#L170) | [src/api/endpoints/calculators.py: L31](file:///e:/P-148/src/api/endpoints/calculators.py#L31) | Mount vào `app/main.py: L487` qua `include_router` |
| `POST /api/v1/tools/cost/estimate`| [proposed-api.ts: L171](file:///e:/P-148/frontend/src/services/proposed-api.ts#L171) | [src/api/endpoints/calculators.py: L40](file:///e:/P-148/src/api/endpoints/calculators.py#L40) | Mount vào `app/main.py: L487` |
| `POST /api/v1/tools/installment/estimate` | [proposed-api.ts: L173](file:///e:/P-148/frontend/src/services/proposed-api.ts#L173) | [src/api/endpoints/calculators.py: L56](file:///e:/P-148/src/api/endpoints/calculators.py#L56) | Mount vào `app/main.py: L487` |
| `POST /api/v1/tools/stores/nearby`| [proposed-api.ts: L175](file:///e:/P-148/frontend/src/services/proposed-api.ts#L175) | [src/api/endpoints/calculators.py: L75](file:///e:/P-148/src/api/endpoints/calculators.py#L75) | Mount vào `app/main.py: L487` |
| `POST /api/v1/auth/login` | [auth-api.ts: L8](file:///e:/P-148/frontend/src/services/auth-api.ts#L8) | [app/main.py: L601](file:///e:/P-148/app/main.py#L601) | **Bản Mock in-memory** (dict `_USERS`), không check pass |
| `POST /api/v1/auth/register` | [auth-api.ts: L9](file:///e:/P-148/frontend/src/services/auth-api.ts#L9) | [app/main.py: L614](file:///e:/P-148/app/main.py#L614) | **Bản Mock in-memory** (dict `_USERS`), lưu pass trần |
| `GET /api/v1/auth/me` | [auth-api.ts: L10](file:///e:/P-148/frontend/src/services/auth-api.ts#L10) | [app/main.py: L627](file:///e:/P-148/app/main.py#L627) | **Bản Mock in-memory** (decode JWT trả về profile) |
| `POST /api/v1/leads` | [auth-api.ts: L23](file:///e:/P-148/frontend/src/services/auth-api.ts#L23) | [app/main.py: L682](file:///e:/P-148/app/main.py#L682) | **Bản Mock in-memory** (list `_LEADS`), không check token |
| `GET /api/v1/leads/mine` | [auth-api.ts: L25](file:///e:/P-148/frontend/src/services/auth-api.ts#L25) | [app/main.py: L704](file:///e:/P-148/app/main.py#L704) | **Bản Mock in-memory** (trả về toàn bộ `_LEADS`, không lọc ID) |
| `GET /api/v1/leads` | [auth-api.ts: L26](file:///e:/P-148/frontend/src/services/auth-api.ts#L26) | [app/main.py: L709](file:///e:/P-148/app/main.py#L709) | **Bản Mock in-memory** (trả về toàn bộ `_LEADS`, không check role) |
| `PATCH /api/v1/leads/{id}/status` | [auth-api.ts: L27](file:///e:/P-148/frontend/src/services/auth-api.ts#L27) | [app/main.py: L714](file:///e:/P-148/app/main.py#L714) | **Bản Mock in-memory** (update trên list `_LEADS`) |

---

## 2. BẢN ĐỒ PHỤ THUỘC GIỮA `APP/` VÀ `SRC/`

### 2.1. Danh sách import từ `app/` sang `src/`
Trong toàn bộ codebase của `app/`, chỉ có duy nhất **3 vị trí** (4 file import) trỏ sang `src/`:

1. **[app/main.py: Dòng 485](file:///e:/P-148/app/main.py#L485):**
   ```python
   from src.api.endpoints.calculators import router as calculators_router
   app.include_router(calculators_router, prefix="/api/v1")
   ```
   *Mục đích:* Kế thừa router tính toán chi phí, tính trả góp và tìm đại lý lân cận từ `src`.

2. **[app/nlu/intent_llm.py: Dòng 40 & 49](file:///e:/P-148/app/nlu/intent_llm.py#L40):**
   ```python
   from src.rag.embeddings import embedding_service
   ```
   *Mục đích:* Dùng dịch vụ sinh vector embedding để tính khoảng cách cosine giữa câu hỏi người dùng và các mẫu intent khi Jev không phân loại được.

3. **[app/graph.py: Dòng 1096–1097](file:///e:/P-148/app/graph.py#L1096-L1097):**
   ```python
   from src.agent.contracts import Answerability, QueryClass, RetrievalNeed, ScopeDecision, ScopeKind
   from src.agent.response.faq import match_faq
   ```
   *Mục đích:* Thử nghiệm tích hợp chức năng tra cứu FAQ tự động của Luồng B vào pipeline Luồng A.

### 2.2. Danh sách import từ `src/` sang `app/`
- **Kết quả kiểm tra toàn diện:** **0 import**.  
- Không có bất kỳ dòng code nào trong `src/` import ngược lại `app/`. Thư mục `src/` hoàn toàn độc lập và không biết tới sự tồn tại của `app/`.

### 2.3. Danh sách code mồ côi trong `src/` (Không có ai import tới)
Hơn **80% số file trong `src/` là code mồ côi** đối với runtime thật đang chạy:

- **Entrypoint & Router mồ côi:**
  - `src/main.py`: Ứng dụng FastAPI cũ hoàn chỉnh nhưng không bao giờ được chạy.
  - `src/api/routes.py`: Router tổng gom các endpoint cũ, không được mount vào `app.main`.
- **API Endpoints bị bỏ rơi (do `app/main.py` viết đè bằng mock in-memory):**
  - `src/api/endpoints/auth.py`: Chứa logic login/register chuẩn kết nối DB và băm mật khẩu, nhưng bị bỏ rơi.
  - `src/api/endpoints/leads.py`: Chứa quản lý lead chuẩn kết nối DB và kiểm tra role staff, nhưng bị bỏ rơi.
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

### 2.4. Sự tồn tại song song của hai bộ Model, DB Config và Migration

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

## 3. DANH MỤC CHỨC NĂNG THEO TỪNG BÊN

| Chức năng | Nằm ở `app/` | Nằm ở `src/` | Bản đang chạy thật | Bản chưa nối / Code thừa |
| :--- | :--- | :--- | :--- | :--- |
| **Auth (Đăng ký / Đăng nhập)** | [app/main.py: L601](file:///e:/P-148/app/main.py#L601) | [src/api/endpoints/auth.py](file:///e:/P-148/src/api/endpoints/auth.py) | `app/main.py` (Mock RAM) | `src/api/endpoints/auth.py` (chưa nối) |
| **Băm mật khẩu** | Không có (Lưu plaintext) | [src/services/auth_service.py: L27](file:///e:/P-148/src/services/auth_service.py#L27) (PBKDF2-HMAC-SHA256) | `app/main.py` (Plaintext) | `src/services/auth_service.py` (chưa nối) |
| **Quản lý Users (DB)** | Không có model (dùng dict `_USERS`) | [src/models/user.py](file:///e:/P-148/src/models/user.py) (`app_users`) | `app/main.py` (dict `_USERS` trong RAM) | `src/models/user.py` (chưa nối) |
| **Quản lý Leads (Đặt cọc/Trả góp)** | Không có model (dùng list `_LEADS`) | [src/models/lead.py](file:///e:/P-148/src/models/lead.py) & [src/api/endpoints/leads.py](file:///e:/P-148/src/api/endpoints/leads.py) | `app/main.py` (list `_LEADS` trong RAM) | `src/models/lead.py` và `src/api/endpoints/leads.py` (chưa nối) |
| **Conversations / Messages** | [app/persistence.py: L40-L60](file:///e:/P-148/app/persistence.py#L40) | [src/models/conversation.py](file:///e:/P-148/src/models/conversation.py) | `app/persistence.py` (Lưu Postgres) | `src/models/conversation.py` (chưa nối) |
| **Handoffs / LLM Calls** | [app/persistence.py: L61-L86](file:///e:/P-148/app/persistence.py#L61) | Không có | `app/persistence.py` (Lưu Postgres) | Không có |
| **FAQ** | [app/graph.py: L1095](file:///e:/P-148/app/graph.py#L1095) | [src/agent/response/faq.py](file:///e:/P-148/src/agent/response/faq.py) & [src/db/faq_content.json](file:///e:/P-148/src/db/faq_content.json) | `app/graph.py` gọi hàm từ `src` | `src/agent/response/faq.py` (đang lỗi cú pháp contracts) |
| **Nhận diện ý định (NLU)** | [app/nlu/classifier.py](file:///e:/P-148/app/nlu/classifier.py) & [intent_llm.py](file:///e:/P-148/app/nlu/intent_llm.py) | [src/rag/intent.py](file:///e:/P-148/src/rag/intent.py) & [src/agent/scope/](file:///e:/P-148/src/agent/scope/) | `app/nlu/*` (Luồng A chính thức) | `src/rag/intent.py` & `src/agent/scope/` (Code thừa) |
| **Orchestrator (LangGraph)** | [app/graph.py](file:///e:/P-148/app/graph.py) | [src/agent/graph.py](file:///e:/P-148/src/agent/graph.py) & [src/agents/graph.py](file:///e:/P-148/src/agents/graph.py) | `app/graph.py` (Đang chạy thật) | `src/agent/graph.py` & `src/agents/graph.py` (Code thừa) |
| **Catalog xe** | [app/tools/catalog.py](file:///e:/P-148/app/tools/catalog.py) (Đọc JSON Data v4) | [src/tools/catalog.py](file:///e:/P-148/src/tools/catalog.py) & [src/models/vehicle.py](file:///e:/P-148/src/models/vehicle.py) | `app/tools/catalog.py` (Đang chạy thật) | `src/tools/catalog.py` & `src/models/vehicle.py` (Code thừa) |
| **RAG / Vector search** | Không dùng vector store (dùng RAG file JSON) | [src/rag/vector_store.py](file:///e:/P-148/src/rag/vector_store.py), `retriever.py`, `chunker.py` | Không chạy vector DB | Toàn bộ `src/rag/*` (trừ `embeddings.py`) |
| **Tính chi phí / Trả góp** | [app/tools/calculations.py](file:///e:/P-148/app/tools/calculations.py) (Dùng cho AI bot) | [src/tools/cost_calculator.py](file:///e:/P-148/src/tools/cost_calculator.py) & [installment_calculator.py](file:///e:/P-148/src/tools/installment_calculator.py) | **Cả hai:** Bot dùng `app/tools`, Frontend Web dùng `src/tools` qua `/api/v1/tools/*` | Bị phân mảnh 2 nơi |
| **Cửa hàng / Showroom** | [app/main.py: L504](file:///e:/P-148/app/main.py#L504) | [src/tools/store_locator.py](file:///e:/P-148/src/tools/store_locator.py) & [src/models/store.py](file:///e:/P-148/src/models/store.py) | `app/main.py` (API stores) và `src/tools/store_locator.py` (API nearby) | `src/models/store.py` (chưa nối) |

---

## 4. TRÙNG LẶP, XUNG ĐỘT CẤU TRÚC VÀ CÁC LỖ HỔNG BẢO MẬT TRỌNG YẾU

### 4.1. Các chức năng bị viết hai lần

1. **Xác thực người dùng (Auth):**
   - *Bản chạy thật:* [app/main.py: L601-L643](file:///e:/P-148/app/main.py#L601-L643) lưu biến dict `_USERS` trong RAM, mật khẩu lưu trần (plaintext), không băm, tự cấp quyền `staff` nếu email chứa chữ "staff".
   - *Bản chưa dùng:* [src/api/endpoints/auth.py](file:///e:/P-148/src/api/endpoints/auth.py) kết nối PostgreSQL qua `SessionLocal`, băm mật khẩu bằng [src/services/auth_service.py](file:///e:/P-148/src/services/auth_service.py) (PBKDF2 100.000 vòng lặp).

2. **Quản lý đơn yêu cầu (Leads):**
   - *Bản chạy thật:* [app/main.py: L682-L723](file:///e:/P-148/app/main.py#L682-L723) lưu biến list `_LEADS` trong RAM, không lưu ID khách hàng, trả toàn bộ đơn cho bất kỳ ai gọi API.
   - *Bản chưa dùng:* [src/api/endpoints/leads.py](file:///e:/P-148/src/api/endpoints/leads.py) + [src/models/lead.py](file:///e:/P-148/src/models/lead.py) lưu bảng `leads` có khóa ngoại `user_id` và phân quyền kiểm tra `require_staff`.

3. **Bộ máy Agent LangGraph:**
   - *Bản chạy thật:* [app/graph.py](file:///e:/P-148/app/graph.py) (StateGraph của chuỗi REQ-00...REQ-16, xử lý slot extraction, classifier, verifier).
   - *Bản chưa dùng:* `src/agents/graph.py` và `src/agent/graph.py` (2 bản LangGraph cũ của thành viên khác, cấu trúc State khác hoàn toàn).

4. **Công cụ tính toán chi phí / trả góp:**
   - *Bản 1:* [app/tools/calculations.py](file:///e:/P-148/app/tools/calculations.py) được gọi bởi AI Agent khi chat.
   - *Bản 2:* [src/tools/cost_calculator.py](file:///e:/P-148/src/tools/cost_calculator.py) và [src/tools/installment_calculator.py](file:///e:/P-148/src/tools/installment_calculator.py) được gọi bởi giao diện web `/cost` và `/installment`.

---

### 4.2. Xung đột tên bảng, Model và Biến môi trường

1. **Xung đột tên bảng `conversations`:**
   - Trong [app/persistence.py: L40](file:///e:/P-148/app/persistence.py#L40): Bảng `conversations` có các cột: `id`, `status`, `owner_id` (String 100), `state_json`, `created_at`, `updated_at`.
   - Trong [src/models/conversation.py: L15](file:///e:/P-148/src/models/conversation.py#L15): Bảng `conversations` lại có các cột: `id`, `user_id` (ForeignKey trỏ vào `app_users.id`), `status`, `summary`, `state_json`, `created_at`, `updated_at`.
   - *Hậu quả xung đột:* Nếu cả 2 cùng chạy trên một database PostgreSQL, chúng sẽ xung đột cấu trúc cột (`owner_id` vs `user_id`).

2. **Xung đột bảng `messages`:**
   - Trong [app/persistence.py: L55](file:///e:/P-148/app/persistence.py#L55): Python attribute là `session_id`, nhưng mapped column ép tên thành `"conversation_id"`.
   - Trong `src/models/conversation.py`: Dùng quan hệ `relationship("Message", back_populates="conversation")`.

3. **Xung đột biến môi trường cấu hình DB (`DATABASE_URL`):**
   - [app/config.py](file:///e:/P-148/app/config.py): Đọc biến `DATABASE_URL` trực tiếp, nếu thiếu thì fallback sang SQLite local `data/intent_pipeline.db`.
   - [src/config.py](file:///e:/P-148/src/config.py): Tự ghép nối từ `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` nếu `DATABASE_URL` không có.

4. **Xung đột `JWT_SECRET_KEY`:**
   - `app/main.py`: Bản lịch sử từng có secret JWT mặc định; runtime hiện tại cần secret riêng từ biến môi trường.
   - `src/services/auth_service.py`: Nếu thiếu, fallback tự sinh ngẫu nhiên `secrets.token_urlsafe(48)` (khiến token bị vô hiệu hóa ngay khi reload tiến trình).

---

### 4.3. Kiểm toán Bảo mật & Phân quyền thực tế tại Backend

Sau khi đối chiếu trực tiếp từng dòng code tại [app/main.py](file:///e:/P-148/app/main.py), đã phát hiện 6 vấn đề bảo mật nghiêm trọng trên backend đang chạy thật:

1. **API Nhân viên KHÔNG kiểm tra role staff ở Backend (Lỗ hổng Broken Access Control):**
   - Tại [app/main.py: Dòng 709–724](file:///e:/P-148/app/main.py#L709-L724):
     ```python
     @app.get("/api/v1/leads")
     async def list_staff_leads(authorization: str | None = Header(default=None)):
         return _LEADS

     @app.patch("/api/v1/leads/{lead_id}/status")
     async def update_lead_status(lead_id: str, body: LeadStatusUpdateBody, authorization: str | None = Header(default=None)):
         for item in _LEADS:
             if str(item.get("id")) == str(lead_id):
                 item["status"] = body.status
                 return item
         raise HTTPException(status_code=404, detail="Lead not found")
     ```
   - **Thực tế:** Endpoint nhận header `authorization` nhưng **hoàn toàn không decode token, không kiểm tra quyền, không trả về 401 hoặc 403**. Bất kỳ ai (kể cả không có token) gửi request tới `GET /api/v1/leads` đều lấy được toàn bộ danh sách đơn đặt cọc và số điện thoại của khách hàng.

2. **Lộ thông tin chéo giữa các khách hàng (Lỗ hổng BOLA / IDOR):**
   - Tại [app/main.py: Dòng 704–707](file:///e:/P-148/app/main.py#L704-L707):
     ```python
     @app.get("/api/v1/leads/mine")
     async def list_my_leads(authorization: str | None = Header(default=None)):
         return _LEADS
     ```
   - **Thực tế:** Không lọc theo `user_id` từ token. Khách A vào xem lịch sử thì backend trả về toàn bộ đơn của Khách B và Khách C.

3. **API tạo Lead không yêu cầu Token ở Backend:**
   - Tại [app/main.py: Dòng 682–702](file:///e:/P-148/app/main.py#L682-L702) (`POST /api/v1/leads`): Tham số nhận vào chỉ là `body: LeadCreateBody`. **Không có bất kỳ tham số Authorization Header nào**.
   - Frontend ([frontend/src/features/purchase/DepositView.tsx: L72](file:///e:/P-148/frontend/src/features/purchase/DepositView.tsx#L72)) tự chặn bằng Javascript: `if (!isAuthenticated) return;`. Nhưng nếu kẻ tấn công gửi cURL trực tiếp tới `POST /api/v1/leads`, backend vẫn tạo lead bình thường.

4. **Đăng ký tài khoản tự phong quyền Staff (Privilege Escalation):**
   - Tại [app/main.py: Dòng 595](file:///e:/P-148/app/main.py#L595):
     ```python
     class RegisterBody(BaseModel):
         email: str
         password: str
         full_name: str
         role: str = "customer"
     ```
   - Tại [app/main.py: Dòng 617–623](file:///e:/P-148/app/main.py#L617-L623): Backend lấy trực tiếp `body.role` lưu vào user. Nếu client gửi JSON `{"role": "staff"}`, user đó lập tức trở thành nhân viên.
   - Thêm vào đó, tại [app/main.py: Dòng 604](file:///e:/P-148/app/main.py#L604): `role = "staff" if "staff" in body.email.lower() else "customer"`. Bất kỳ ai đăng ký email có chữ "staff" đều được cấp role nhân viên.

5. **`guest_token` trong Chat Advisor:**
   - Tại [frontend/src/services/backend-chat-service.ts: Dòng 42–57](file:///e:/P-148/frontend/src/services/backend-chat-service.ts#L42-L57): `guest_token` được sinh ra tự động ở frontend client dạng JWT không chữ ký hợp lệ để lưu session chat.
   - Token này chỉ dùng gọi `POST /api/v1/chat` và hoàn toàn không có quyền gọi các API nghiệp vụ khác.

6. **Mất sạch dữ liệu sau mỗi lần khởi động lại (In-Memory Loss) & Mật khẩu trần:**
   - Tại [app/main.py: Dòng 588–590](file:///e:/P-148/app/main.py#L588-L590):
     ```python
     _USERS: dict[str, dict] = {}
     _LEADS: list[dict] = []
     ```
   - Dữ liệu tài khoản người dùng và đơn hàng chỉ nằm trong bộ nhớ RAM của tiến trình Python. Mỗi khi Docker hoặc server Render khởi động lại, **toàn bộ tài khoản và đơn đặt cọc/trả góp bị xóa sạch 100%**.
   - Mật khẩu đăng ký được lưu trực tiếp dạng plaintext: `_USERS[body.email] = {"password": body.password}`. Khi đăng nhập, hàm `auth_login` chỉ tạo token mà thậm chí không kiểm tra xem password người dùng nhập có khớp với password đã lưu hay không.

---

### 4.4. Ma trận phân quyền truy cập 17 trang Frontend

Kiểm tra toàn bộ 17 route trong thư mục `frontend/src/features/` và `app/`:

| Tên Trang | URL Path | Cần Đăng nhập? | Hành vi khi chưa đăng nhập |
| :--- | :--- | :---: | :--- |
| **Trang chủ** | `/` | **KHÔNG** | Xem bình thường |
| **Tư vấn AI** | `/advisor` | **KHÔNG** | Trò chuyện bình thường qua `guest_token` |
| **Mẫu xe (Danh sách)** | `/models` | **KHÔNG** | Xem toàn bộ catalog xe |
| **Chi tiết mẫu xe** | `/models/[id]` | **KHÔNG** | Xem thông số kỹ thuật |
| **So sánh xe** | `/compare` | **KHÔNG** | So sánh thông số 2 xe |
| **Tính chi phí lăn bánh**| `/cost` | **KHÔNG** | Tính toán bình thường |
| **Tính phí trả góp** | `/installment`| **KHÔNG\*** | Tính toán bình thường. (\*Bấm gửi hồ sơ cần login) |
| **Đặt cọc xe** | `/deposit` | **CÓ** | Chặn gửi yêu cầu, hiện nút bắt đăng nhập |
| **Danh sách Showroom** | `/dealers` | **KHÔNG** | Xem địa chỉ đại lý |
| **Đặt lịch bảo dưỡng** | `/service` | **KHÔNG** | Xem danh sách trung tâm |
| **Hồ sơ cá nhân** | `/account` | **CÓ** | Chuyển hướng sang `/login` |
| **Lịch sử yêu cầu** | `/history` | **CÓ** | Chuyển hướng sang `/login` |
| **Cổng nhân viên** | `/staff` | **CÓ (Staff)**| Chuyển hướng sang `/login` (yêu cầu role staff) |
| **Đăng nhập / Đăng ký** | `/login` | **KHÔNG** | Form xác thực |
| **Về chúng tôi** | `/about` | **KHÔNG** | Trang tĩnh |
| **Công nghệ Pin/Trạm sạc**| `/battery` | **KHÔNG** | Trang tĩnh |
| **Hỗ trợ khách hàng** | `/support` | **KHÔNG** | Trang tĩnh |

> **Vấn đề UX nghiêm trọng tại trang Đặt cọc (`/deposit`):**  
> Khi khách hàng đã điền xong họ tên, CCCD, chọn xe và bấm *"Đăng nhập để gửi yêu cầu"*, link dẫn trực tiếp sang `/login` mà không kèm query parameter (ví dụ `?redirect=/deposit`). Dẫn tới form bị unmount, **mất sạch dữ liệu khách vừa nhập**, và trang login sau khi đăng nhập xong tự động đưa khách về `/account` ([frontend/src/features/auth/AuthView.tsx: L25](file:///e:/P-148/frontend/src/features/auth/AuthView.tsx#L25)) thay vì quay lại trang đặt cọc!

---

## 5. PHẦN CỦA `SRC/` CÓ GIÁ TRỊ NÊN GIỮ LẠI

### 5.1. File trong `src/` đang được dùng thật (Tuyệt đối KHÔNG xóa)
Các file này đang được runtime chính thức hoặc Frontend gọi trực tiếp:
1. **[src/api/endpoints/calculators.py](file:///e:/P-148/src/api/endpoints/calculators.py):** Được `app/main.py: L485` include trực tiếp vào router chính.
2. **[src/tools/cost_calculator.py](file:///e:/P-148/src/tools/cost_calculator.py):** Được `calculators.py` gọi để phục vụ trang tính chi phí `/cost`.
3. **[src/tools/installment_calculator.py](file:///e:/P-148/src/tools/installment_calculator.py):** Được `calculators.py` gọi để phục vụ trang trả góp `/installment`.
4. **[src/tools/store_locator.py](file:///e:/P-148/src/tools/store_locator.py):** Được `calculators.py` gọi để tìm đại lý theo tọa độ GPS.
5. **[src/rag/embeddings.py](file:///e:/P-148/src/rag/embeddings.py):** Được `app/nlu/intent_llm.py: L40` gọi để tính toán vector embedding.
6. **[src/agent/contracts.py](file:///e:/P-148/src/agent/contracts.py) & [src/agent/response/faq.py](file:///e:/P-148/src/agent/response/faq.py):** Được `app/graph.py: L1096` gọi cho nhánh xử lý FAQ.

### 5.2. File chưa được dùng nhưng RẤT ĐÁNG TÁI SỬ DỤNG
Đây là các file có chất lượng kỹ thuật tốt, giải quyết triệt để các lỗ hổng bảo mật và mất dữ liệu:
1. **[src/services/auth_service.py](file:///e:/P-148/src/services/auth_service.py):**
   - *Đánh giá:* Rất tốt. Băm mật khẩu an toàn với `PBKDF2-HMAC-SHA256`, 16 bytes salt ngẫu nhiên, xác thực password chuẩn `hmac.compare_digest`.
   - *Cần sửa gì để dùng:* Cố định `JWT_SECRET_KEY` đọc từ `app.config.get_settings()`, dùng chung DB Session với `app/persistence.py`.
2. **[src/models/user.py](file:///e:/P-148/src/models/user.py):**
   - *Đánh giá:* Chuẩn SQLAlchemy Declarative. Bảng `app_users` có cột `hashed_password`, `role`, `email` unique index.
   - *Cần sửa gì để dùng:* Đổi kế thừa từ `src.db.base.Base` sang `app.persistence.Base` để gộp vào chung hệ thống migration của `app`.
3. **[src/models/lead.py](file:///e:/P-148/src/models/lead.py):**
   - *Đánh giá:* Chuẩn SQLAlchemy. Bảng `leads` có khóa ngoại `user_id` liên kết `app_users.id`, lưu vết `status`, `customer_name`, `customer_phone`.
   - *Cần sửa gì để dùng:* Đổi kế thừa sang `app.persistence.Base`, điều chỉnh khóa ngoại `conversation_id` khớp với `ConversationRow.id` của `app/persistence.py`.
4. **[src/api/endpoints/auth.py](file:///e:/P-148/src/api/endpoints/auth.py) & [src/api/endpoints/leads.py](file:///e:/P-148/src/api/endpoints/leads.py):**
   - *Đánh giá:* Đã viết sẵn logic xác thực token, phân quyền `require_staff`, và lọc `Lead.user_id == current_user.id`.
   - *Cần sửa gì để dùng:* Thay dependency `get_db` từ `src.db.session` sang `app.persistence.get_session`, mount trực tiếp vào `app/main.py` để thay thế hoàn toàn phần mock in-memory.
5. **[src/db/faq_content.json](file:///e:/P-148/src/db/faq_content.json):**
   - *Đánh giá:* Chứa dữ liệu câu hỏi và câu trả lời FAQ được chuẩn bị sẵn, cần thiết cho việc hoàn thiện Luồng B.

### 5.3. File chắc chắn là code thừa (An toàn để dọn dẹp)
- `src/main.py` (App FastAPI mồ côi)
- `src/api/routes.py` (Router mồ côi)
- `src/agents/` (Toàn bộ thư mục LangGraph cũ)
- `src/agent/graph.py`, `src/agent/orchestrator.py`, `src/agent/state.py`
- `src/guardrails/input_guard.py`, `src/guardrails/output_guard.py`
- `src/observability/logger.py`, `metrics.py`, `tracing.py`
- Các file `.bak` (`catalog.py.before-maps-data-v4.bak`, `seed.py.before-maps-data-v4.bak`)

---

## 6. ĐỀ XUẤT HỢP NHẤT KIẾN TRÚC

### 6.1. Chọn kiến trúc nào làm nền tảng? Lý do?
- **Lựa chọn:** Chọn **`app/` làm kiến trúc nền tảng duy nhất**.
- **Lý do:**
  1. `app/` là runtime chính thức đang chạy trên Docker, kết nối với Frontend Next.js, và đang phục vụ toàn bộ luồng AI Agent (REQ-00 đến REQ-16).
  2. `app/` sở hữu hệ thống NLU chuẩn (Jev + Rule-based + Evaluator) cùng pipeline LangGraph Luồng A đã vượt qua bộ test và eval 57 cases.
  3. `app/` đã có migration Alembic thật (`app/migrations`) đang vận hành trong container Docker với PostgreSQL.

### 6.2. Danh sách file chuyển hoặc tái sử dụng sang kiến trúc nền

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

---

### 6.3. Thứ tự thực hiện và Phân tích Rủi ro

| Giai đoạn | Hành động | Rủi ro có thể xảy ra nếu làm sai | Cách phòng ngừa |
| :--- | :--- | :--- | :--- |
| **Giai đoạn 1** | Tách router calculators và embeddings khỏi `src/` | Giao diện tính chi phí (`/cost`) hoặc NLU fallback bị lỗi import (ModuleNotFoundError) | Chạy kiểm thử pytest `test_calculation_tools.py` và kiểm tra endpoint `/api/v1/tools/*` ngay sau khi chuyển |
| **Giai đoạn 2** | Thêm bảng `app_users` và `leads` vào migration Alembic của `app/` | Xung đột bảng nếu PostgreSQL đã có bảng `conversations` cũ từ trước | Viết migration Alembic chuẩn, dùng lệnh `alembic upgrade head` kiểm tra trên DB local trước |
| **Giai đoạn 3** | Thay thế mock Auth/Leads bằng DB thật | Tài khoản mẫu cũ không đăng nhập được do thiếu seed data | Bản cũ từng tự seed tài khoản; runtime hiện tại không còn tạo tài khoản mặc định |
| **Giai đoạn 4** | Dọn dẹp code thừa trong `src/` | Xóa nhầm file mà một script test hoặc file khác còn import ẩn | Chỉ xóa sau khi đã chạy full test suite (`python -m pytest`) và xác nhận 100% không còn file nào ngoài `src/` import tới |
