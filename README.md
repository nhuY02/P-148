# Xe X — app runtime

Backend chuẩn của toàn bộ dự án đã được hợp nhất duy nhất về `app/`, chạy bằng FastAPI, PostgreSQL/Alembic, LangGraph và Data v4. Thư mục legacy `src/` và cấu hình alembic cũ ở thư mục gốc đã được loại bỏ hoàn toàn sau khi hợp nhất.

## Cài đặt và chạy local

Yêu cầu Python 3.11 trở lên.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --port 8000
```

API health: <http://localhost:8000/health>. Swagger: <http://localhost:8000/docs>.
Khi `DATABASE_URL` không được đặt, runtime dùng SQLite tại `data/intent_pipeline.db`; PostgreSQL được cấu hình qua URL SQLAlchemy. Runtime tự động chạy migration `app/` bằng Alembic tại startup (`init_db()`).

## Thử hội thoại bằng CLI

Trong cửa sổ PowerShell khác, từ thư mục repo chạy:

```powershell
.\.venv\Scripts\python.exe -m app.cli
```

Nhập tin nhắn sau dấu nhắc `Bạn >`; CLI in phản hồi và đường xử lý. Gõ `/reset` để bắt đầu phiên mới hoặc `/quit` để thoát. Mặc định CLI dùng provider được cấu hình trong `.env`; chạy `python -m app.cli --offline` để chỉ thử rule/template mà không gọi Jev hoặc GPT. Phiên CLI chỉ lưu trong bộ nhớ của tiến trình, không ghi vào database.

## Cấu hình model

- Jev phân loại intent qua OpenRouter Decisions API: `TYPESAFE_API_KEY`, `TYPESAFE_API_URL`, `TYPESAFE_MODEL_NAME`, `TYPESAFE_TIMEOUT_SECONDS`.
- GPT tạo câu trả lời dựa trên tool evidence: `OPENAI_API_KEY`, `OPENAI_BASE_URL`, `EXECUTOR_MODEL`, `LLM_TIMEOUT_SECONDS`, `LLM_MAX_OUTPUT_TOKENS`.
- Nếu Jev chưa cấu hình hoặc lỗi, pipeline hỏi lại; không tự đoán intent. Nếu GPT không khả dụng, pipeline dùng template. Test và eval mặc định dùng fake, không cần API key.
- Giá token phải được khai báo ở các biến `INTENT_*_COST_PER_MILLION` và `EXECUTOR_*_COST_PER_MILLION`. Thiếu usage hoặc giá thì `cost_usd` là `null`/unavailable, không báo 0 giả. `MAX_COST_PER_CONVERSATION_USD` cùng `MAX_MODEL_CALLS_PER_CONVERSATION` và `MAX_TOOL_STEPS` giới hạn sử dụng.
- Các giả định tính toán nghiệp vụ chỉ dùng khi có giá trị, nguồn và ngày hiệu lực; nếu thiếu, tool trả `not_configured`.

Không commit `.env`. Tạo API key và đặt secret trong secret manager hoặc môi trường triển khai; không đưa key vào image, log hay tài liệu.

## Quyền truy cập và dữ liệu

Phiên đăng nhập tài khoản có hạn JWT tuyệt đối 7 ngày và idle timeout riêng: khách 30 phút, nhân viên/admin 15 phút. Cấu hình bằng `CUSTOMER_IDLE_TIMEOUT_SECONDS`, `STAFF_IDLE_TIMEOUT_SECONDS`, `ADMIN_IDLE_TIMEOUT_SECONDS`. Backend lưu hạn idle theo từng token trong `access_sessions`; `POST /api/v1/auth/activity` gia hạn khi người dùng tương tác, `GET /api/v1/auth/session` chỉ kiểm tra hạn. Polling, WebSocket ping, reload và focus không gia hạn. Đóng trình duyệt/offline không dừng đồng hồ. Sau migration `0008_access_session_idle`, token cũ chưa có bản ghi phiên phải đăng nhập lại một lần. Các vai trò và các lần đăng nhập khác nhau giữ deadline độc lập; tab cùng token chia sẻ deadline.

Trong `APP_ENV=development`, chat UI có thể bắt đầu guest session: backend cấp JWT session cho lượt đầu và frontend gửi lại JWT đó khi chat tiếp. Khóa ký ngẫu nhiên trong process được dùng nếu `JWT_SECRET_KEY` chưa cấu hình; guest session hết hiệu lực khi process restart. Môi trường `production` luôn yêu cầu Bearer JWT HS256 còn hạn, có `sub` là user ID ổn định, ký bởi cùng `JWT_SECRET_KEY` của issuer đăng nhập. Session cũ chưa có owner không thể bị nhận làm của người gọi đầu tiên. `session_token` chỉ được chấp nhận như Bearer JWT đã xác minh, không phải quyền truy cập độc lập.

Staff queue vẫn yêu cầu `STAFF_API_KEY`; thiếu key thì endpoint staff từ chối truy cập. Rate limit `/chat` cấu hình bằng `RATE_LIMIT_REQUESTS` và `RATE_LIMIT_WINDOW_SECONDS`; limiter hiện lưu trong bộ nhớ từng process, vì vậy production nhiều worker cần rate limit ở gateway/load balancer.

Tin nhắn được redaction một số dạng số điện thoại/giấy tờ trước khi lưu, nhưng đây không phải mã hóa. Retention/xóa dữ liệu và mã hóa ứng dụng chưa được chốt; cần cấu hình mã hóa và retention ở hạ tầng DB theo chính sách tổ chức. Handoff chỉ lưu tóm tắt tối thiểu và model nếu có.

## Kiểm thử và eval offline

Chat native dùng `compare_with_gasoline` để thu thập dữ liệu và gọi chung `calculate_operating_cost` với trang Chi phí. Phạm vi là tiền năng lượng trên cùng quãng đường; không có catalog xe xăng để gán thông số cho từng mẫu. Khách chọn dữ liệu xe đang dùng (tiêu hao hoặc tiền xăng/quãng đường) hay giả định dự án. Giá snapshot cũ chỉ dùng khi khách chọn giá tham chiếu và luôn kèm ngày/nhãn không phải giá hiện hành. Các đầu vào được giữ trong `native_memory.energy_draft`; thiếu đầu vào hỏi tiếp, không yêu cầu reset phiên. Hạn chế nguồn dữ liệu xe điện suy ra từ năng lượng pin/tầm chạy cùng cấu hình và hiệu suất sạc vẫn được nêu rõ.

```powershell
python -m pytest --noconftest tests/test_intent_pipeline.py tests/test_req11_16.py tests/test_session_ownership.py tests/test_calculation_tools.py tests/test_contracts.py tests/test_read_only_tools.py tests/test_catalog_repository.py tests/test_rule_workflow.py tests/test_conversation_persistence.py tests/test_jev_adapter.py tests/test_intent_classifier.py tests/test_slot_extraction.py -q
python eval/run.py
```

Eval cần ít nhất 50 case trong `eval/cases.jsonl`, ép classifier và provider về fake/offline, rồi ghi `eval/report.json` và `eval/report.md`. Bộ 57 case hiện có do dự án tự soạn; nó không thay thế file DOCX nguồn chưa có trong repo. Báo cáo không được xem là chứng minh an toàn tuyệt đối.

## Docker

Build và chạy container local:

```sh
docker build -t xe-x-agent .
docker run --rm --env-file .env -v ./data:/app/data -p 127.0.0.1:8000:8000 xe-x-agent
```

Compose dành cho môi trường phát triển có PostgreSQL; hãy điền `POSTGRES_PASSWORD` bằng giá trị riêng trước khi chạy:
```powershell
docker compose up -d
```
Khi khởi động, hệ thống chạy migration Alembic. Không có tài khoản nhân viên/admin mặc định. Nếu cần tạo bootstrap account, cung cấp cả email và mật khẩu qua các biến `STAFF_EMAIL`/`STAFF_PASSWORD` hoặc `ADMIN_EMAIL`/`ADMIN_PASSWORD`; mật khẩu được băm trước khi lưu trong database. Seed chỉ tạo tài khoản nếu email chưa tồn tại, không ghi đè role hoặc mật khẩu đang lưu.

### Triển khai trên AWS EC2
Khi triển khai Docker trên AWS EC2:
1. Đặt `APP_ENV=production` trong biến môi trường EC2.
2. Tạo chuỗi bí mật ngẫu nhiên cho `JWT_SECRET_KEY` (ví dụ `openssl rand -hex 32`). Runtime từ chối khởi động nếu thiếu `JWT_SECRET_KEY` hoặc dùng secret mặc định cũ.
3. Đặt mật khẩu an toàn cho `POSTGRES_PASSWORD` và chỉ cấu hình biến bootstrap nhân viên/admin khi cần tạo tài khoản ban đầu. Không commit `.env`.
4. Cấu hình `CORS_ORIGINS` trỏ chính xác về domain frontend (không dùng wildcard `*`).
5. Dữ liệu PostgreSQL được lưu trữ bền vững trên Docker volume `postgres_data` (hoặc mount vào EBS volume gắn trên EC2).

### Kiểm thử bảo mật và hợp đồng API
```powershell
python -m pytest tests/test_auth_security.py tests/test_leads_security.py tests/test_api_contract_characterization.py -v
```

## Câu hỏi còn mở

- Quy trình nâng cấp DB có sao lưu/rollback và xác nhận migration trên dữ liệu production.
- Retention và encryption key management.
- Giá token/provider usage của Jev và GPT nếu cần báo chi phí chính xác.
- Bộ câu hỏi nguồn DOCX, assumptions nghiệp vụ và nguồn dữ liệu dealer/showroom.
