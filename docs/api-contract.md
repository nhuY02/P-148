# Xe X API Contract (OpenAPI 3.1)

> Đặc tả giao diện lập trình ứng dụng (API Contract) chính thức của hệ sinh thái VinFast Xe X AI Sales Advisor.  
> Base URL: `/api/v1`

---

## 1. Authentication & Security
- **Type**: Bearer JWT Token
- **Header**: `Authorization: Bearer <token>`
- **Roles**:
  - `customer`: Khách hàng tra cứu, tư vấn xe, tạo đơn đặt cọc / yêu cầu trả góp.
  - `staff`: Nhân viên tư vấn showroom / duyệt hồ sơ trả góp / xem dashboard leads.

---

## 2. API Endpoints

### 2.1 Chat & Tư vấn AI

#### `POST /api/v1/chat`
Gửi tin nhắn tư vấn tới AI Agent (Hỗ trợ cả chế độ JSON thông thường và Server-Sent Events).

**Headers:**
- `Content-Type: application/json`
- `Accept: application/json` hoặc `Accept: text/event-stream` (nếu stream)

**Request Body (`ConsultationChatRequest`):**
```json
{
  "message": "Tôi muốn tìm xe điện đi làm hàng ngày 30km, ngân sách tầm 25 triệu",
  "conversation_id": "c7a8b9e1-2345-4a67-8901-abcdef123456",
  "stream": false,
  "metadata": {
    "channel": "web_mobile",
    "referrer": "homepage_banner"
  }
}
```

**JSON Response (200 OK):**
```json
{
  "conversation_id": "c7a8b9e1-2345-4a67-8901-abcdef123456",
  "response": "Chào bạn, với ngân sách 25 triệu và quãng đường 30 km/ngày, mẫu **VinFast Evo** là lựa chọn tối ưu nhất với giá 22.000.000 VNĐ và tầm vận hành lên tới 205 km...",
  "intent": "recommend_vehicle",
  "recommendations": [
    {
      "vehicle_id": "vinfast-evo",
      "model": "Evo",
      "variant": null,
      "price_vnd": 22000000,
      "price_with_battery_vnd": null,
      "range_standard_km": 205.0,
      "charging_time_hours": 10.0,
      "battery_type": "LFP",
      "source_url": "https://shop.vinfastauto.com/vn_vi/xe-may-dien-vinfast-evo-200.html",
      "verified_at": "2026-03-15"
    }
  ],
  "citations": [
    {
      "source_url": "https://shop.vinfastauto.com/vn_vi/xe-may-dien-vinfast-evo-200.html",
      "title": "Bảng thông số kỹ thuật VinFast Evo",
      "verified_at": "2026-03-15",
      "confidence": 0.98
    }
  ],
  "needs_handoff": false,
  "suggested_actions": [
    "So sánh chi phí sạc điện với xăng",
    "Xem chính sách trả góp",
    "Tìm showroom lái thử gần nhất"
  ]
}
```

**SSE Streaming Response (`Accept: text/event-stream` hoặc `stream: true`):**
```http
HTTP/1.1 200 OK
Content-Type: text/event-stream
Cache-Control: no-cache
Connection: keep-alive

event: message_start
data: {"conversation_id": "c7a8b9e1-...", "intent": "recommend_vehicle"}

event: token
data: {"delta": "Chào bạn, "}

event: token
data: {"delta": "với ngân sách 25 triệu..."}

event: recommendation
data: {"vehicles": [{"vehicle_id": "vinfast-evo", "model": "Evo", "price_vnd": 22000000}]}

event: done
data: {"conversation_id": "c7a8b9e1-...", "status": "completed"}
```

---

### 2.2 Đơn hàng & Hồ sơ tư vấn (Orders / Leads)

#### `POST /api/v1/orders`
Tạo đơn đặt cọc thử xe hoặc yêu cầu tư vấn trả góp từ phiên chat.

**Request Body:**
```json
{
  "conversation_id": "c7a8b9e1-2345-4a67-8901-abcdef123456",
  "order_type": "installment", 
  "vehicle_id": "vinfast-evo",
  "customer_name": "Nguyễn Văn A",
  "phone": "0912345678",
  "email": "nguyenvana@gmail.com",
  "preferred_store_id": "dealer-hanoi-01",
  "payload": {
    "down_payment_pct": 20,
    "term_months": 12
  }
}
```

**Response (201 Created):**
```json
{
  "order_id": "ord-883910-2026",
  "status": "pending_review",
  "order_type": "installment",
  "vehicle_id": "vinfast-evo",
  "preferred_store_id": "dealer-hanoi-01",
  "created_at": "2026-09-30T07:00:00Z"
}
```

#### `GET /api/v1/orders` (Staff only)
Danh sách đơn chờ duyệt và lead tư vấn.

#### `GET /api/v1/orders/{order_id}`
Chi tiết trạng thái đơn hàng.

---

### 2.3 Công cụ tính toán (Tools API)

#### `POST /api/v1/tools/cost-comparison`
Tính toán so sánh chi phí vận hành xe điện và xe xăng.

**Request Body:**
```json
{
  "daily_km": 30.0,
  "gasoline_price_vnd": 23500,
  "electricity_price_kwh": 2100,
  "vehicle_id": "vinfast-evo"
}
```

**Response (200 OK):**
```json
{
  "daily_km": 30.0,
  "monthly_km": 900.0,
  "ev_cost_vnd_per_km": 84,
  "gas_cost_vnd_per_km": 470,
  "ev_monthly_cost_vnd": 75600,
  "gas_monthly_cost_vnd": 423000,
  "monthly_savings_vnd": 347400,
  "yearly_savings_vnd": 4168800
}
```

#### `POST /api/v1/tools/installment`
Tính toán phương án trả góp hàng tháng.

**Request Body:**
```json
{
  "vehicle_price_vnd": 22000000,
  "down_payment_percent": 20,
  "loan_term_months": 12,
  "annual_interest_rate": 0.08
}
```

**Response (200 OK):**
```json
{
  "loan_amount_vnd": 17600000,
  "down_payment_vnd": 4400000,
  "monthly_installment_vnd": 1530667,
  "total_interest_vnd": 768000,
  "total_payable_vnd": 22768000
}
```

#### `POST /api/v1/tools/store-locator`
Tìm đại lý / showroom gần nhất theo tọa độ GPS bằng công thức Haversine.

**Request Body:**
```json
{
  "latitude": 21.0285,
  "longitude": 105.8542,
  "limit": 3
}
```

**Response (200 OK):**
```json
{
  "stores": [
    {
      "location_id": "dealer-hanoi-01",
      "name": "VinFast Showroom Tràng Tiền",
      "address": "Số 1 Tràng Tiền, Hoàn Kiếm, Hà Nội",
      "distance_km": 1.2,
      "phone": "024 3939 1234",
      "opening_hours": "08:00 - 21:00"
    }
  ]
}
```

---

### 2.4 Quản lý Catalog Xe (Vehicles)

#### `GET /api/v1/vehicles`
Danh sách mẫu xe đang bán.

#### `GET /api/v1/vehicles/{vehicle_id}`
Chi tiết thông số kỹ thuật đầy đủ của một mẫu xe.

---

### 2.5 Xác thực (Authentication)

#### `POST /api/v1/auth/login`
Đăng nhập nhận JWT Token.

**Request Body:**
```json
{
  "email": "staff@example.invalid",
  "password": "secure_password"
}
```

**Response (200 OK):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 86400,
  "user": {
    "user_id": "8b329a1b-...",
    "email": "staff@example.invalid",
    "role": "staff"
  }
}
```

#### `GET /api/v1/auth/me`
Lấy thông tin người dùng hiện tại từ token.
