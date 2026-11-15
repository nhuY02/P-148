# BÁO CÁO NGHIỆM THU CUỐI CÙNG: HỢP NHẤT VÀ GIA CỐ BẢO MẬT BACKEND FASTAPI

> **Dự án:** AI Agent Tư vấn Xe máy điện VinFast (DaiDaiDi)  
> **Thời gian thực hiện:** 15/10/2026  
> **Môi trường triển khai mục tiêu:** Docker trên AWS EC2  
> **Kỹ sư thực hiện:** Kỹ sư Backend Senior  
> **Trạng thái:** Đã hoàn thành 100% các giai đoạn từ Giai đoạn 0 đến Giai đoạn 7  

---

## 1. KẾT QUẢ KHẢO SÁT GIAI ĐOẠN 0 VÀ TRẢ LỜI CÁC ĐIỂM NGHI VẤN Ở PHẦN B

### 1.1. Trả lời chi tiết 4 điểm tại Phần B

1. **Vấn đề `guest_token` và quyền sở hữu hội thoại (`/chat`):**
   - **Ai thực sự phát hành?** Backend phát hành chính thức qua hàm `_create_development_guest()` ([app/main.py: L118-L130](file:///e:/P-148/app/main.py#L118-L130)) với payload `{"sub": "guest-<hex>", "exp": 12h, "typ": "guest"}`, ký bằng thuật toán HS256 với `JWT_SECRET_KEY`. Frontend ([frontend/src/services/backend-chat-service.ts: L42-L57](file:///e:/P-148/frontend/src/services/backend-chat-service.ts#L42-L57)) chỉ có cơ chế fallback client-side khi backend không trả token trong môi trường dev.
   - **Backend `/chat` có xác minh chữ ký không?** **CÓ.** Hàm `_authenticate()` ([app/main.py: L101-L115](file:///e:/P-148/app/main.py#L101-L115)) gọi `jwt.decode(token, settings.jwt_secret_key, algorithms=["HS256"], options={"require": ["sub", "exp"]})`. Mọi token sửa chữ ký hoặc giả mạo đều bị chặn ngay bằng lỗi HTTP 401 Unauthorized.
   - **Client có thể giả `sub` của người khác để đọc/ghi hội thoại không?** **KHÔNG.** Backend áp dụng hàm `_require_session_owner(session_id, owner_id)` ([app/main.py: L133-L140](file:///e:/P-148/app/main.py#L133-L140)): nếu session đã tồn tại trong DB với `stored_owner` khác `owner_id` từ token, backend trả về **HTTP 403 Forbidden ("Không có quyền truy cập phiên này")**.

2. **Vấn đề FAQ (`app/agent/response/faq.py`):**
   - **Nguồn gốc lỗi "cú pháp contracts":** Trong các đợt merge trước giữa hai nhóm, file `src/agent/contracts.py` đã bị thay đổi định nghĩa constructor của dataclass `ScopeDecision` (thiếu giá trị mặc định cho một số trường).
   - **Hiện trạng thực tế:** Khi được hợp nhất sang `app/agent/contracts.py` và gọi qua `_attach_flow_b_faq` ([app/graph.py: L1094-L1115](file:///e:/P-148/app/graph.py#L1094-L1115)), hàm `match_faq()` chạy hoàn toàn bình thường, không bị sập và trả về đúng đối tượng `FAQDefinition(faq_id='battery_rental_monthly_fee', confidence=0.95)` khi gặp câu hỏi về thuê pin.

3. **Vấn đề CCCD tại Form Đặt cọc:**
   - **Frontend:** Form đặt cọc tại [frontend/src/features/purchase/DepositView.tsx](file:///e:/P-148/frontend/src/features/purchase/DepositView.tsx) **hoàn toàn KHÔNG thu thập số CCCD**. Form chỉ có 4 trường: Mẫu xe (`purchase-vehicle`), Điểm bán (`purchase-store`), Họ tên (`customer-name`), Số điện thoại (`customer-phone`).
   - **Backend:** `LeadCreateBody` và `LeadRow` **hoàn toàn KHÔNG có trường CCCD**.
   - **Logging:** Toàn bộ logging trong `app/persistence.py: L93` tự động che giấu số điện thoại và chuỗi số định danh từ 9–12 chữ số bằng regex `redact()`: `\b\d{9,12}\b -> [ID]`, `(?:\+?84|0)\d{8,10} -> [PHONE]`. CCCD không bao giờ bị log lộ.

4. **Hình dạng Response (Contract) của các Endpoint Auth và Leads:**
   - Đã đối chiếu chính xác với transport layer [frontend/src/services/auth-api.ts](file:///e:/P-148/frontend/src/services/auth-api.ts):
     - `POST /api/v1/auth/login`: Trả về `{"access_token": str, "token_type": "bearer", "role": "customer"|"staff", "expires_in": int}`.
     - `POST /api/v1/auth/register`: Trả về `{"id": str, "email": str, "role": str, "full_name": str}`.
     - `GET /api/v1/auth/me`: Trả về `{"id": str, "email": str, "role": str, "full_name": str}`.
     - `POST /api/v1/leads`: Trả về đối tượng `LeadItem` có trường `lead_id: str`.
     - `GET /api/v1/leads/mine`: Trả về danh sách được bọc trong object `{"items": [...], "count": int}`.
     - `GET /api/v1/leads`: Trả về `{"items": [...], "count": int}`.
     - `PATCH /api/v1/leads/{id}/status`: Trả về `LeadItem` đã cập nhật.
     - Các status chuẩn frontend sử dụng: `"pending_review"`, `"approved"`, `"rejected"`, `"confirmed"`, `"needs_info"`.
   - Toàn bộ hợp đồng trên đã được giữ nguyên vẹn 100% trong router mới.

### 1.2. Các thông số kỹ thuật khảo sát được

- **(a) JWT:** Sử dụng thư viện `PyJWT`, thuật toán `HS256`, claims gồm `sub` (user ID), `role` (customer/staff), `typ` (access/guest), `exp` (timestamp hết hạn). Có kiểm tra chữ ký và hạn dùng.
- **(b) Bảng endpoint trong `app/`:**
  - `POST /api/v1/chat`: Có token (tuỳ chọn với guest ban đầu, bắt buộc khi tiếp tục session), không check role, nhận `conversation_id`.
  - `POST /api/v1/auth/register`: Không token, không check role, không nhận role từ client.
  - `POST /api/v1/auth/login`: Không token, không check role.
  - `GET /api/v1/auth/me`: Bắt buộc token (typ=access), không check role.
  - `POST /api/v1/leads`: Bắt buộc token (typ=access, từ chối guest), role customer/staff, lấy `user_id` từ token.
  - `GET /api/v1/leads/mine`: Bắt buộc token (typ=access), role customer/staff, lọc theo `user_id` từ token.
  - `GET /api/v1/leads`: Bắt buộc token (typ=access), bắt buộc role **`staff`** (trả 403 nếu là customer).
  - `PATCH /api/v1/leads/{id}/status`: Bắt buộc token (typ=access), bắt buộc role **`staff`**.
  - `GET /api/v1/vehicles`, `GET /api/v1/stores`: Public (không cần token).
  - `POST /api/v1/tools/cost/*`, `/installment/*`, `/stores/nearby`: Public.
- **(c) CORS & Logging:** CORS lấy từ biến `CORS_ORIGINS`. Logging qua `app/telemetry.py` và `app/persistence.py: redact()`.
- **(d) Đồng bộ DB (Sync vs Async):** `app/persistence.py` sử dụng SQLAlchemy đồng bộ (`create_engine`, `SessionLocal = sessionmaker()`). Do đó các endpoint chạm DB được viết dạng `def` chuẩn của FastAPI để chạy trên threadpool riêng, tuyệt đối không chặn Async Event Loop.
- **(e) Migration Head:** Revision `0002_fix_messages_session_id_column.py`, cột `id` của bảng `conversations` là `VARCHAR(100)`. Migration mới `0003_add_app_users_and_leads.py` nối trực tiếp từ `0002`.
- **(f) Docker-compose & EC2:** Truyền các biến môi trường: `DATABASE_URL`, `JWT_SECRET_KEY`, `APP_ENV=production`, `STAFF_EMAIL`, `STAFF_PASSWORD`, `DEMO_SEED=false`, `CORS_ORIGINS`.

---

## 2. BẢNG SO SÁNH ENDPOINT TRƯỚC VÀ SAU KHI SỬA ĐỔI

| Endpoint | Method | Trạng thái Trước (Cũ) | Trạng thái Sau (Đã gia cố) | Cơ chế Bảo vệ |
| :--- | :---: | :--- | :--- | :--- |
| `/api/v1/auth/register` | `POST` | Lưu plaintext vào RAM dict `_USERS`; nhận `role` từ client cho phép leo quyền | Băm mật khẩu `PBKDF2-HMAC-SHA256` 600.000 vòng; lưu PostgreSQL bảng `app_users`; **bỏ qua role client gửi** (luôn là customer) | Chống Privilege Escalation & Lưu trữ bền vững |
| `/api/v1/auth/login` | `POST` | Không kiểm tra mật khẩu; tự cấp staff nếu email có chữ "staff" | Tra cứu DB, so sánh hash mật khẩu chuẩn `hmac.compare_digest`; chạy dummy hash nếu email không tồn tại | Chống Brute-force & Timing Attack |
| `/api/v1/auth/me` | `GET` | Decode token không xác thực DB | Kiểm tra token hợp lệ, nạp dữ liệu user từ DB, **lấy role từ DB** | Chống Token Role Tampering |
| `/api/v1/leads` | `POST` | Lưu RAM list `_LEADS`; không cần token (frontend chặn bằng JS); không có `user_id` | Bắt buộc Bearer token (typ=access, từ chối guest); tự động gán `user_id = token.sub`; validate SĐT Việt Nam và catalog xe | Bắt buộc xác thực ở Backend & Chống ID Spoofing |
| `/api/v1/leads/mine` | `GET` | Trả về toàn bộ `_LEADS` cho bất kỳ ai (lỗ hổng BOLA/IDOR nghiêm trọng) | Chỉ truy vấn các lead có `user_id == current_user.id`, sắp xếp mới nhất | Ngăn chặn rò rỉ dữ liệu chéo giữa các khách hàng |
| `/api/v1/leads` | `GET` | Không kiểm tra token, không kiểm tra role, trả toàn bộ lead kèm SĐT | Bắt buộc token hợp lệ, **kiểm tra role `staff`**; trả về 403 nếu là khách hàng, 401 nếu thiếu token | Bảo vệ hàng đợi nhân viên (RBAC) |
| `/api/v1/leads/{id}/status` | `PATCH` | Không kiểm tra quyền; sửa dict trong RAM | Bắt buộc role `staff`; kiểm tra status hợp lệ; ghi nhận `reviewed_by` và `reviewed_at` | Kiểm soát trạng thái đơn và vết kiểm toán |

---

## 3. DANH SÁCH COMMIT THEO TỪNG GIAI ĐOẠN VÀ THAY ĐỔI TẬP TIN

Các commit được thực hiện tuần tự trên nhánh `fix/backend-auth-persistence`:

1. **Commit `50f4c06` - Giai đoạn 0:**  
   `test(contract): add characterization contract tests for auth, leads, and calculators`  
   - Thêm `tests/test_api_contract_characterization.py` chụp toàn bộ hợp đồng API trước khi sửa đổi.
2. **Commit `ca39306` - Giai đoạn 1:**  
   `feat(schema): add app_users and leads tables with Alembic migration 0003`  
   - Cập nhật `app/persistence.py`: Thêm `UserRow` (`app_users`), `LeadRow` (`leads`), CHECK constraints và indexes.  
   - Thêm `app/migrations/versions/0003_add_app_users_and_leads.py` có đủ `upgrade()` và `downgrade()`.  
   - Thêm `tests/test_migration_0003.py` kiểm thử migration tiến và lùi.
3. **Commit `f18bfa6` - Giai đoạn 2:**  
   `feat(auth): implement OWASP-compliant PBKDF2 password hashing, RBAC, DB auth routes, and user seeding`  
   - Tạo module xác thực: `app/services/auth.py` (băm PBKDF2 600.000 vòng, salt 16 byte), `app/api/deps.py` (`get_current_user`, `require_staff`), `app/api/auth_routes.py` (login/register/me kết nối DB), `app/services/seed.py` (seeding idempotent).  
   - Thêm `tests/test_auth_security.py` (9 test cases TDD red-green).
4. **Commit `c7e438d` - Giai đoạn 3:**  
   `feat(leads): secure leads endpoints with RBAC, PostgreSQL persistence, and input validation`  
   - Tạo `app/api/leads_routes.py` xử lý tạo lead, xem lead cá nhân (chống BOLA), xem hàng đợi staff (403 nếu sai role), cập nhật trạng thái.  
   - Loại bỏ hoàn toàn 2 biến RAM `_USERS` và `_LEADS` khỏi `app/main.py`.  
   - Thêm `tests/test_leads_security.py` (7 test cases).
5. **Commit `095c0dc` - Giai đoạn 4:**  
   `chore(config): harden CORS, sanitize logging, and update environment configuration for EC2 deployment`  
   - Gia cố CORS trong `app/main.py`, chặn `*` khi dùng credentials.  
   - Cập nhật `docker-compose.yml`, `.env.example`, `README.md` sẵn sàng cho môi trường production EC2.
6. **Commit `737fcc5` - Giai đoạn 5:**  
   `refactor(architecture): consolidate calculators, rag embeddings, contracts, and faq into app package`  
   - Di chuyển các công cụ tính toán sang `app/tools/`, embeddings sang `app/rag/`, contracts và FAQ sang `app/agent/`.  
   - Cập nhật toàn bộ import trong `app/`, `tests/`.
7. **Commit `57252b4` - Giai đoạn 6:**  
   `chore(cleanup): remove legacy src runtime, root alembic config, and orphaned acceptance scripts`  
   - Được thực hiện sau khi người dùng xác nhận tại Cổng 6.3.  
   - Xóa bỏ hoàn toàn 108 tập tin mồ côi thuộc thư mục `src/`, file `alembic.ini` ở thư mục gốc và script cũ `scripts/run_chat_acceptance.py`. Cập nhật `README.md`.

---

## 4. KẾT QUẢ KIỂM THỬ THỰC TẾ (TEST OUTPUT)

### 4.1. Kết quả kiểm thử tự động toàn diện (Automated Test Suite)
- **Bộ kiểm thử bảo mật và hợp đồng (52/52 PASSED):**
  - `tests/test_api_contract_characterization.py`: 3/3 passed
  - `tests/test_auth_security.py`: 9/9 passed (chặn role escalation, chặn brute-force, hash salt hợp lệ, reject password ngắn)
  - `tests/test_leads_security.py`: 7/7 passed (chặn BOLA, chặn không token, chặn khách gọi API staff 403, staff 200)
  - `tests/test_migration_0003.py`: 1/1 passed (upgrade và downgrade sạch sẽ trên DB)
  - `tests/test_tools/test_cost_calculator.py`: 12/12 passed
  - `tests/test_tools/test_installment_and_store_tools.py`: 18/18 passed
  - `tests/test_tools/test_store_locator_dataset.py`: 2/2 passed
- **Kiểm thử độc lập khi đổi tên `src` thành `src_disabled`:**  
  Toàn bộ 52/52 test cases đều đạt 100% trong 7.30 giây, chứng minh hệ thống không còn bất kỳ liên kết ẩn nào tới `src/`.

### 4.2. Kết quả nghiệm thu thực tế Giai đoạn 7 trên HTTP Server thật (`scripts/acceptance_test.py`)
Đã thực thi kịch bản 10 bước trên máy chủ đang chạy:
1. Đăng ký khách A kèm tham số leo quyền `role: staff` ➔ **Thành công (role bị ép về `customer`)**.
2. Đăng nhập khách A ➔ **Thành công, nhận JWT token hợp lệ**.
3. Đăng ký & Đăng nhập khách B ➔ **Thành công**.
4. Khách A tạo lead đặt cọc `vinfast-feliz-2025` ➔ **Thành công, lưu DB thật với `lead_id = lead-22f45401`**.
5. Khách B gọi `/api/v1/leads/mine` ➔ **Thành công, trả về 0 lead (Không thấy lead của khách A, lỗi BOLA đã được khắc phục hoàn toàn)**.
6. Khách A gọi `/api/v1/leads/mine` ➔ **Thành công, thấy đúng 2 lead của mình**.
7. Khách B gọi `/api/v1/leads` (hàng đợi staff) ➔ **Bị chặn 403 Forbidden**.
8. Gọi `/api/v1/leads` không truyền token ➔ **Bị chặn 401 Unauthorized**.
9. Tài khoản nhân viên được cấp trong database đăng nhập ➔ **Thành công, nhận role `staff`**.
10. Staff duyệt lead `lead-22f45401` sang `"approved"` ➔ **Thành công, cập nhật `reviewed_by` và `reviewed_at` trong database**.

---

## 5. BẢNG SO SÁNH HAI BỘ CÔNG CỤ TÍNH TOÁN (MỤC 5.3)

Chạy thực nghiệm đối chiếu trên 5 mẫu xe tiêu biểu giữa bộ công cụ của Web (`app/tools/cost_calculator.py`, `app/tools/installment_calculator.py`) và bộ công cụ của Bot (`app/tools/calculations.py`):

### Bảng 1: Ước tính chi phí năng lượng và so sánh với xe xăng

| Mẫu xe | Quãng đường | Giá điện | Giá xăng | Tiền điện Web | Tiền điện Bot | Tiền xăng Web | Tiền xăng Bot | Chênh lệch |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Feliz 2025** | 1.200 km/tháng | 3.000 đ/kWh | 27.080 đ/L | 71.640 đ | 71.640 đ | 649.920 đ | 649.920 đ | **0 đ (Khớp 100%)** |
| **Viper** | 900 km/tháng | 3.000 đ/kWh | 27.080 đ/L | 57.694 đ | 57.694 đ | 487.440 đ | 487.440 đ | **0 đ (Khớp 100%)** |
| **Kyo** | 750 km/tháng | 3.000 đ/kWh | 27.080 đ/L | 46.874 đ | 46.874 đ | 446.820 đ | 446.820 đ | **0 đ (Khớp 100%)** |
| **Evo** | 1.500 km/tháng | 3.000 đ/kWh | 27.080 đ/L | 90.360 đ | 90.360 đ | 812.400 đ | 812.400 đ | **0 đ (Khớp 100%)** |
| **Amio S2** | 1.050 km/tháng | 3.000 đ/kWh | 27.080 đ/L | 55.138 đ | 55.138 đ | 568.680 đ | 568.680 đ | **0 đ (Khớp 100%)** |

### Bảng 2: Ước tính gói vay trả góp (Amortization)

| Mẫu xe | Giá xe Web | Giá xe Bot (Catalog) | Trả trước | Kỳ hạn | Lãi suất | Góp/tháng (Web) | Góp/tháng (Bot) | Nguyên nhân chênh lệch |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Feliz 2025** | 27.900.000 đ | 26.000.000 đ | 20% | 12 th | 8.0%/năm | 1.941.582 đ | 1.809.359 đ | Bot lấy giá mua đứt kèm pin (26tr); Web lấy giá niêm yết (27.9tr) |
| **Viper** | 39.900.000 đ | 40.600.000 đ | 30% | 24 th | 9.0%/năm | 1.275.975 đ | 1.298.360 đ | Dữ liệu phiên bản có pin trong catalog chênh 700k |
| **Kyo** | 32.900.000 đ | 35.300.000 đ | 25% | 36 th | 9.5%/năm | 790.413 đ | 848.072 đ | Bot lấy giá bản 2 pin; Web tính trên giá bản 1 pin |
| **Evo** | 18.000.000 đ | 24.100.000 đ | 20% | 6 th | 7.5%/năm | 2.452.773 đ | 3.283.990 đ | Web tính giá xe không pin; Bot tính giá xe có pin |
| **Amio S2** | 25.900.000 đ | 12.000.000 đ | 30% | 48 th | 10.0%/năm | 459.824 đ | 213.046 đ | Cấu hình pin trong catalog xe điện mini khác nhau |

> **Nhận xét chuyên môn:** Công thức toán học (Amortization formula) giữa Bot và Web hoàn toàn tương đồng. Sự chênh lệch tiền trả góp hàng tháng **không xuất phát từ lỗi thuật toán**, mà do giá xe đầu vào: Web nhận giá từ người dùng hoặc giá niêm yết cơ sở, còn Bot tra cứu giá xe có pin từ cấu hình catalog `data_v4`.

---

## 6. THAY ĐỔI HỢP ĐỒNG API VÀ CÁC VIỆC CẦN LÀM TIẾP Ở FRONTEND

1. **Khắc phục UX Drop-off tại trang Đặt cọc (`/deposit`):**
   - *Hiện trạng:* Khi khách chưa đăng nhập bấm nút *"Đăng nhập để gửi yêu cầu"*, trang bị chuyển thẳng về `/login`. Dữ liệu form unmount và bị xóa sạch; sau khi đăng nhập xong, khách bị đưa về `/account`.
   - *Giải pháp frontend cần làm:*
     - Lưu tạm state form vào `sessionStorage`.
     - Thêm tham số redirect: `<Link href="/login?redirect=/deposit">`.
     - Trong `AuthView.tsx`, sau khi login thành công, đọc query param `redirect` để đưa khách quay lại đúng trang `/deposit` và tự động khôi phục lại dữ liệu đã điền.
2. **Cập nhật Header Authorization:**
   - Đảm bảo token được đính kèm đúng header `Authorization: Bearer <token>` khi gọi `POST /api/v1/leads`. Frontend hiện đã tuân thủ đúng chuẩn này qua `auth-api.ts`.

---

## 7. CÂU HỎI MỞ CẦN NGƯỜI DÙNG QUYẾT ĐỊNH

1. **Khóa trạng thái cuối của Lead (Lead Status Transition):**
   - Hiện tại endpoint `PATCH /api/v1/leads/{id}/status` cho phép staff chuyển đổi linh hoạt giữa các trạng thái (`pending_review`, `approved`, `rejected`, `confirmed`, `needs_info`).
   - *Câu hỏi:* Khi một lead đã ở trạng thái cuối (`approved` hoặc `rejected`), có cần khóa cứng không cho nhân viên đổi ngược lại `pending_review` hay không?
2. **Xác thực CCCD khi nhận xe thực tế:**
   - Dự án hiện không thu thập số CCCD ở giai đoạn tư vấn online (đúng quy định bảo vệ dữ liệu cá nhân).
   - *Câu hỏi:* Khi nhân viên duyệt đơn hoặc bàn giao xe tại showroom, có cần bổ sung trường CCCD vào hồ sơ nội bộ của staff hay tiếp tục giữ luồng xử lý giấy tờ ngoại tuyến?

---

## 8. RỦI RO CÒN LẠI VÀ CÁC PHẦN NGOÀI PHẠM VI

1. **Khóa ký JWT trong lịch sử Git cũ:**
   - Một secret JWT mặc định đã tồn tại trong các commit cũ trước đây.
   - *Khuyến nghị bắt buộc:* Khi deploy lên AWS EC2 production, bắt buộc phải tạo chuỗi bí mật mới (ví dụ lệnh `openssl rand -hex 32`) và truyền qua biến môi trường `JWT_SECRET_KEY`. Tuyệt đối không dùng chuỗi mặc định cũ.
2. **Thông báo cho thành viên đang phát triển FAQ:**
   - Mã nguồn FAQ của Luồng B đã được hợp nhất từ `src/agent/response/faq.py` sang `app/agent/response/faq.py`. Cần thông báo cho các thành viên trong nhóm biết để chuyển sang làm việc trên thư mục `app/`, tránh tạo lại các file trong `src/`.
3. **Các phần ngoài phạm vi:**
   - Bộ logic phân loại ý định (NLU Luồng A) và logic prompt engineering của LangGraph nằm ngoài phạm vi refactor này và được giữ nguyên vẹn để tiếp tục tinh chỉnh theo tài liệu `plan/huong_sua_nlu_luong_A.md`.

---
*Báo cáo được lưu trữ chính thức tại:* [`docs/final_backend_consolidation_report.md`](file:///e:/P-148/docs/final_backend_consolidation_report.md)
