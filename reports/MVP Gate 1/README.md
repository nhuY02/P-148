# Tư vấn Xe điện — MVP

Tư vấn Xe điện là ứng dụng web tư vấn xe máy điện. Hệ thống hỗ trợ xem catalog, gợi ý và so sánh xe, tính chi phí sử dụng, chat với AI và gửi yêu cầu tư vấn cho nhân viên.

## Công nghệ sử dụng

- Frontend: Next.js 15, React 19, TypeScript, pnpm
- Backend: Python 3.11, FastAPI, LangGraph, OpenAI, SQLAlchemy
- Database: PostgreSQL khi chạy bằng Docker Compose; backend cũng có thể dùng SQLite khi chạy riêng
- Dev tools: Docker Desktop, Docker Compose, PowerShell

Để dùng AI chat cần có `OPENAI_API_KEY`.

## Yêu cầu trước khi chạy

Cần cài:

- Git
- Docker Desktop
- Docker Compose
- Node.js
- pnpm
- Python 3.11 nếu muốn chạy backend riêng

Các lệnh bên dưới được chạy từ thư mục gốc `P-148`, trừ khi có ghi khác.

## Chạy full stack

Mở Docker Desktop trước, sau đó chạy PostgreSQL và backend:

```powershell
if (-not (Test-Path .env)) {
    @("OPENAI_API_KEY=", "CORS_ORIGINS=http://localhost:3000") |
        Set-Content -Encoding ascii .env
}

docker compose up -d --build postgres backend
docker compose ps
Invoke-RestMethod http://localhost:8000/health
```

Nếu cổng `8000` đang được dùng, có thể đổi cổng backend:

```powershell
$env:BACKEND_HOST_PORT = "8001"
docker compose up -d --build postgres backend
```

Khi đó frontend cũng phải trỏ về cổng mới.

Mở PowerShell thứ hai:

```powershell
cd frontend
pnpm install --frozen-lockfile
$env:NEXT_PUBLIC_API_BASE_URL = "http://localhost:8000"
pnpm dev --port 3000
```

Truy cập:

- Frontend: <http://localhost:3000>
- Backend: <http://localhost:8000>
- Swagger: <http://localhost:8000/docs>
- Health check: <http://localhost:8000/health>

Dừng frontend bằng `Ctrl+C`.

Dừng backend và PostgreSQL:

```powershell
docker compose stop backend postgres
```

Lệnh trên giữ nguyên dữ liệu PostgreSQL.

> `run.ps1` hiện có thể gặp lỗi Docker Compose trên một số môi trường do cách script xử lý `DOCKER_CONFIG`. Nếu gặp lỗi, dùng trực tiếp các lệnh `docker compose` ở trên.

## Chạy backend riêng

Nếu chỉ cần backend, có thể dùng SQLite:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

$env:DATABASE_URL = "sqlite:///./data/app.db"

.\.venv\Scripts\python.exe -m uvicorn src.main:app --reload --port 8000
```

Nếu backend chạy trực tiếp trên Windows nhưng PostgreSQL chạy trong Docker, `DATABASE_URL` phải dùng `localhost`:

```text
postgresql://<user>:<password>@localhost:5432/<database>
```

Khi backend chạy bên trong Docker Compose, hostname database là `postgres`:

```text
postgresql://<user>:<password>@postgres:5432/<database>
```

## Chạy frontend riêng

Backend cần chạy trước.

```powershell
cd frontend

if (-not (Test-Path .env.local)) {
    Copy-Item .env.example .env.local
}

pnpm install --frozen-lockfile
pnpm dev --port 3000
```

Kiểm tra `frontend/.env.local`:

```env
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

Nếu backend chạy cổng khác thì sửa URL này cho đúng.

## Biến môi trường

| Biến | Mô tả |
| --- | --- |
| `OPENAI_API_KEY` | API key dùng cho AI chat |
| `DATABASE_URL` | Chuỗi kết nối database |
| `POSTGRES_USER` | User PostgreSQL khi chạy Compose |
| `POSTGRES_PASSWORD` | Password PostgreSQL khi chạy Compose |
| `POSTGRES_DB` | Tên database PostgreSQL |
| `JWT_SECRET_KEY` | Khóa ký JWT |
| `BACKEND_HOST_PORT` | Cổng backend trên máy host, mặc định 8000 |
| `NEXT_PUBLIC_API_BASE_URL` | URL backend mà frontend sử dụng |
| `CORS_ORIGINS` | Danh sách frontend origin được phép gọi API |
| `MODEL_NAME` | Model dùng cho chat |
| `REPAIR_MODEL_NAME` | Model dùng để sửa phản hồi khi cần |

`JWT_SECRET_KEY` nên được đặt cố định. Nếu để trống, backend có thể tạo khóa mới khi khởi động và token cũ sẽ không còn dùng được sau khi restart.

Các secret như API key, JWT key và password database nên đặt trong `.env`, không ghi trực tiếp vào source hoặc README.

## API chính

Backend mount API dưới `/api/v1`, riêng health check nằm ở `/health`.

| Method | Endpoint | Mô tả |
| --- | --- | --- |
| GET | `/health` | Kiểm tra backend |
| GET | `/api/v1/status` | Kiểm tra trạng thái agent |
| GET | `/api/v1/vehicles` | Danh sách xe |
| GET | `/api/v1/vehicles/{vehicle_id}` | Chi tiết xe |
| POST | `/api/v1/vehicles/compare` | So sánh xe |
| POST | `/api/v1/recommendations` | Gợi ý xe |
| GET | `/api/v1/tools/cost/profiles` | Danh sách cấu hình tính chi phí |
| POST | `/api/v1/tools/cost/estimate` | Ước tính chi phí sử dụng |
| POST | `/api/v1/tools/installment/estimate` | Ước tính trả góp |
| POST | `/api/v1/tools/stores/nearby` | Tìm điểm bán gần vị trí |
| GET | `/api/v1/stores` | Danh sách điểm bán |
| GET | `/api/v1/services` | Danh sách dịch vụ |
| GET | `/api/v1/campaigns` | Danh sách ưu đãi |
| POST | `/api/v1/auth/register` | Đăng ký customer |
| POST | `/api/v1/auth/login` | Đăng nhập |
| GET | `/api/v1/auth/me` | Thông tin tài khoản hiện tại |
| POST | `/api/v1/leads` | Tạo yêu cầu tư vấn |
| GET | `/api/v1/leads/mine` | Xem yêu cầu của tài khoản hiện tại |
| GET | `/api/v1/leads` | Staff xem danh sách lead |
| PATCH | `/api/v1/leads/{lead_id}/status` | Staff cập nhật trạng thái lead |
| POST | `/api/v1/chat` | Chat với AI |

## Request mẫu

Đặt URL backend trước:

```powershell
$api = "http://localhost:8000"
```

Nếu backend đang chạy cổng khác, chỉ cần đổi giá trị `$api`.

### Kiểm tra backend

```powershell
Invoke-RestMethod "$api/health"
Invoke-RestMethod "$api/api/v1/status"
```

### Lấy danh sách xe

```powershell
$vehicles = Invoke-RestMethod "$api/api/v1/vehicles"
$vehicles
```

### Gợi ý xe

```powershell
$body = @{
    daily_km = 30
    budget_vnd = 35000000
    purpose = "commute"
    charging_access = $true
} | ConvertTo-Json

Invoke-RestMethod `
    "$api/api/v1/recommendations" `
    -Method Post `
    -ContentType "application/json" `
    -Body $body
```

### So sánh xe

Ví dụ lấy hai xe đầu tiên từ catalog:

```powershell
$vehicles = Invoke-RestMethod "$api/api/v1/vehicles"

$body = @{
    vehicle_ids = @(
        $vehicles.items[0].identity.vehicle_id
        $vehicles.items[1].identity.vehicle_id
    )
} | ConvertTo-Json

Invoke-RestMethod `
    "$api/api/v1/vehicles/compare" `
    -Method Post `
    -ContentType "application/json" `
    -Body $body
```

### Tính chi phí sử dụng

```powershell
$profiles = Invoke-RestMethod "$api/api/v1/tools/cost/profiles"
$p = $profiles.profiles[0]

$body = @{
    vehicle_id = $p.vehicle_id
    configuration_id = $p.configuration_id
    daily_distance_km = 30
    charging_mode = "home"
} | ConvertTo-Json

Invoke-RestMethod `
    "$api/api/v1/tools/cost/estimate" `
    -Method Post `
    -ContentType "application/json" `
    -Body $body
```

`charging_mode` nhận `home` hoặc `public`.

### Tính trả góp

```powershell
$body = @{
    vehicle_price_vnd = 30000000
    down_payment_vnd = 10000000
    months = 24
    annual_interest_rate_percent = 8
} | ConvertTo-Json

Invoke-RestMethod `
    "$api/api/v1/tools/installment/estimate" `
    -Method Post `
    -ContentType "application/json" `
    -Body $body
```

Lãi suất trong ví dụ chỉ là dữ liệu thử, không phải mức lãi suất chính thức.

## Đăng ký và đăng nhập

Đăng ký qua API tạo tài khoản `customer`.

```powershell
$email = "mvp-$([guid]::NewGuid().ToString('N').Substring(0,8))@example.invalid"
$password = "ExampleOnly123!"

$register = @{
    email = $email
    password = $password
    full_name = "Nguoi dung thu"
} | ConvertTo-Json

Invoke-RestMethod `
    "$api/api/v1/auth/register" `
    -Method Post `
    -ContentType "application/json" `
    -Body $register
```

Đăng nhập và lấy JWT:

```powershell
$loginBody = @{
    email = $email
    password = $password
} | ConvertTo-Json

$login = Invoke-RestMethod `
    "$api/api/v1/auth/login" `
    -Method Post `
    -ContentType "application/json" `
    -Body $loginBody

$headers = @{
    Authorization = "Bearer $($login.access_token)"
}
```

Kiểm tra tài khoản hiện tại:

```powershell
Invoke-RestMethod "$api/api/v1/auth/me" -Headers $headers
```

### Tạo lead

```powershell
$lead = @{
    kind = "purchase_advice"
    vehicle_id = $vehicles.items[0].identity.vehicle_id
    amount_vnd = 0
} | ConvertTo-Json

Invoke-RestMethod `
    "$api/api/v1/leads" `
    -Method Post `
    -Headers $headers `
    -ContentType "application/json" `
    -Body $lead

Invoke-RestMethod "$api/api/v1/leads/mine" -Headers $headers
```

## AI chat

Cần cấu hình `OPENAI_API_KEY` để backend gọi model thật.

```powershell
$chatBody = @{
    message = "Tôi đi làm 30 km mỗi ngày, ngân sách 35 triệu, có thể sạc ở nhà. Gợi ý xe phù hợp."
    history = @()
} | ConvertTo-Json -Depth 10

$chat = Invoke-RestMethod `
    "$api/api/v1/chat" `
    -Method Post `
    -ContentType "application/json" `
    -Body $chatBody

$chat.response
```

Chat không bắt buộc đăng nhập. Response có thể trả `conversation_id` và `session_token` để tiếp tục hội thoại.

Nếu chưa cấu hình `OPENAI_API_KEY`, backend có thể dùng fallback thay vì gọi model thật.

## Kiểm tra project

Backend:

```powershell
docker compose config --quiet
.\.venv\Scripts\python.exe -m pytest tests/ -q
.\.venv\Scripts\python.exe -m ruff check src tests
```

Frontend:

```powershell
cd frontend
pnpm run typecheck
```

## Lỗi thường gặp

### Docker chưa chạy

Mở Docker Desktop và kiểm tra:

```powershell
docker version
docker compose version
```

### Cổng 8000 đang bận

Đổi cổng backend:

```powershell
$env:BACKEND_HOST_PORT = "8001"
```

Sau đó cập nhật `NEXT_PUBLIC_API_BASE_URL` và `$api` theo cổng mới.

### Backend không kết nối được database

Kiểm tra container:

```powershell
docker compose ps
```

Nếu backend chạy trong Docker Compose, hostname database là `postgres`.

Nếu backend chạy trực tiếp trên Windows, dùng `localhost`.

### Frontend không gọi được API

Kiểm tra:

- `NEXT_PUBLIC_API_BASE_URL`
- `CORS_ORIGINS`
- backend có đang chạy hay không

### AI chat chỉ trả fallback

Kiểm tra `OPENAI_API_KEY`, kết nối Internet và quota của API.

### JWT không còn hợp lệ sau khi restart

Đặt `JWT_SECRET_KEY` cố định trong `.env`, sau đó đăng nhập lại.

## Bảo mật

- Không commit `.env`.
- Không lưu API key hoặc JWT secret trong source.
- Không đặt secret trong biến `NEXT_PUBLIC_*` vì các biến này được gửi xuống trình duyệt.
- Không dùng password development cho môi trường production.
