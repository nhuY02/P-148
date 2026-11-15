# Xe X Database Schema Documentation

> Tài liệu đặc tả cấu trúc cơ sở dữ liệu lõi (Core Database Schema) cho hệ thống VinFast Xe X AI Sales Advisor.  
> Hỗ trợ cả SQLite (Development & Local Testing) và PostgreSQL / Neon (Production).

---

## 1. Sơ đồ Quan hệ Thực thể (Entity-Relationship Diagram)

```mermaid
erDiagram
    APP_USERS ||--o{ CONVERSATIONS : "initiates"
    APP_USERS ||--o| CUSTOMER_PROFILES : "has"
    APP_USERS ||--o{ LEADS : "assigned/reviews"
    CONVERSATIONS ||--o{ MESSAGES : "contains"
    CONVERSATIONS ||--o{ LEADS : "generates"
    VEHICLES ||--o{ LEADS : "interested_in"
    DEALER_LOCATIONS ||--o{ LEADS : "preferred_showroom"

    APP_USERS {
        uuid id PK
        string email UK
        string hashed_password
        string role "customer | staff"
        string full_name
        timestamp created_at
    }

    CONVERSATIONS {
        uuid id PK
        uuid user_id FK
        string status "active | closed | escalated"
        text summary
        jsonb state_json
        timestamp created_at
        timestamp updated_at
    }

    MESSAGES {
        uuid id PK
        uuid conversation_id FK
        string role "user | assistant | system | tool"
        text content
        jsonb metadata_json
        timestamp created_at
    }

    CUSTOMER_PROFILES {
        uuid user_id PK, FK
        jsonb profile_data "budget, daily_km, charging"
        timestamp updated_at
    }

    VEHICLES {
        string vehicle_id PK
        string model
        string variant
        string vehicle_type
        bigint price_vnd
        bigint price_with_battery_vnd
        numeric range_standard_km
        numeric range_max_km
        numeric charging_time_standard_hours
        string battery_type
        boolean recommendation_eligible
        string sale_status
        jsonb raw_data
        timestamp created_at
    }

    DEALER_LOCATIONS {
        string location_id PK
        string dealer_id
        string name
        string address
        string province_city
        float latitude
        float longitude
        string phone
        string opening_hours
        boolean sales_supported
        boolean active
        jsonb raw_data
    }

    LEADS {
        uuid lead_id PK
        uuid conversation_id FK
        uuid user_id FK
        string status "pending_review | contact_attempted | approved"
        string reason_code
        string vehicle_id FK
        string preferred_branch_id FK
        string customer_name
        string customer_phone
        text conversation_summary
        jsonb payload
        uuid reviewed_by FK
        timestamp reviewed_at
        timestamp created_at
    }
```

---

## 2. Chi tiết các Bảng Lõi (Core Tables)

### 2.1 Bảng `app_users` (Quản lý người dùng & phân quyền)
| Cột | Kiểu | Ràng buộc | Mô tả |
|---|---|---|---|
| `id` | VARCHAR(36) | PRIMARY KEY | Định danh duy nhất (UUID) |
| `email` | VARCHAR(255) | UNIQUE, NOT NULL | Email định danh người dùng |
| `hashed_password` | VARCHAR(255) | NOT NULL | Mật khẩu băm an toàn (PBKDF2-HMAC-SHA256) |
| `role` | VARCHAR(20) | NOT NULL | Vai trò: `customer` (khách hàng) hoặc `staff` (nhân viên) |
| `full_name` | VARCHAR(100) | NULLABLE | Tên đầy đủ người dùng |
| `created_at` | TIMESTAMP | DEFAULT now() | Thời gian tạo tài khoản |

### 2.2 Bảng `vehicles` (Catalog sản phẩm xe điện)
| Cột | Kiểu | Ràng buộc | Mô tả |
|---|---|---|---|
| `vehicle_id` | VARCHAR(50) | PRIMARY KEY | Mã xe chuẩn (vd: `vinfast-evo`) |
| `model` | VARCHAR(100) | NOT NULL, INDEX | Tên mẫu xe (vd: Evo, Feliz) |
| `variant` | VARCHAR(100) | NULLABLE | Phiên bản (vd: Lite, Grand) |
| `vehicle_type` | VARCHAR(50) | NULLABLE | Phân loại xe (electric_scooter) |
| `price_vnd` | BIGINT | NULLABLE | Giá xe cơ bản niêm yết (VNĐ) |
| `price_with_battery_vnd` | BIGINT | NULLABLE | Giá kèm pin (VNĐ) |
| `range_standard_km` | FLOAT | NULLABLE | Quãng đường 1 lần sạc tiêu chuẩn |
| `charging_time_standard_hours` | FLOAT | NULLABLE | Thời gian sạc đầy tiêu chuẩn (giờ) |
| `battery_type` | VARCHAR(50) | NULLABLE | Công nghệ pin (LFP, Li-ion, v.v.) |
| `recommendation_eligible` | BOOLEAN | DEFAULT TRUE | Có đủ điều kiện đề xuất tự động không |
| `sale_status` | VARCHAR(20) | DEFAULT 'active'| Trạng thái mở bán (active/discontinued) |
| `raw_data` | JSON / JSONB | NULLABLE | Dữ liệu gốc đầy đủ từ catalog |

### 2.3 Bảng `dealer_locations` (Đại lý & Showroom)
| Cột | Kiểu | Ràng buộc | Mô tả |
|---|---|---|---|
| `location_id` | VARCHAR(50) | PRIMARY KEY | Mã showroom (vd: `huy-hieu-o-cho-dua`) |
| `dealer_id` | VARCHAR(50) | NULLABLE | Mã đại lý chủ quản |
| `name` | VARCHAR(200) | NOT NULL | Tên showroom hiển thị |
| `address` | VARCHAR(300) | NOT NULL | Địa chỉ đầy đủ |
| `province_city` | VARCHAR(100) | NULLABLE | Tỉnh / Thành phố |
| `latitude` | FLOAT | NULLABLE | Tọa độ vĩ độ |
| `longitude` | FLOAT | NULLABLE | Tọa độ kinh độ |
| `phone` | VARCHAR(50) | NULLABLE | Số điện thoại liên hệ |
| `opening_hours` | VARCHAR(100) | NULLABLE | Khung giờ mở cửa phục vụ |
| `sales_supported` | BOOLEAN | DEFAULT TRUE | Có bán xe & hỗ trợ lái thử |
| `active` | BOOLEAN | DEFAULT TRUE | Điểm bán đang hoạt động |

### 2.4 Bảng `conversations` & `messages` (Lịch sử hội thoại)
- `conversations`: Lưu phiên tương tác giữa khách hàng và AI Advisor. Lưu trữ `state_json` snapshot để phục hồi ngữ cảnh tư vấn đa lượt.
- `messages`: Lưu tuần tự từng lượt nói (`user`, `assistant`, `system`, `tool`) kèm metadata trích dẫn nguồn.

### 2.5 Bảng `leads` (Hồ sơ chuyển tiếp nhân viên / Đơn trả góp)
- Thu thập yêu cầu tư vấn chuyên sâu, lái thử xe, hoặc hồ sơ vay trả góp từ chatbot.
- Được bảo mật thông tin liên hệ khách hàng (`customer_name`, `customer_phone`).
- Phân luồng cho nhân viên tư vấn (`reviewed_by`, `reviewed_at`, `status`).

---

## 3. Seed Data

Không có tài khoản Staff/Admin mặc định. Tài khoản vận hành được quản lý trong `app_users`; mật khẩu lưu dưới dạng PBKDF2-HMAC-SHA256 hash có salt riêng. Có thể cấp bootstrap account một lần bằng biến môi trường; không commit thông tin đăng nhập vào source code.
