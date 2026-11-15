# API contracts — backend hiện có

**Trạng thái:** các endpoint dưới đây đã được cài trong backend hiện tại và frontend đang gọi qua `NEXT_PUBLIC_API_BASE_URL`. Chúng dùng JSON; chat không dùng SSE và chưa lưu hội thoại phía server.

| Luồng | Endpoint | Nguồn / hành vi |
| --- | --- | --- |
| Đăng ký/đăng nhập/tài khoản | `POST /api/v1/auth/register`, `POST /auth/login`, `GET /auth/me` | JWT; đăng ký chỉ tạo role `customer`; staff cần tài khoản do quản trị cấp. |
| Chat | `POST /api/v1/chat`, `POST /api/v1/chat/stream` | Cùng pipeline và kết quả; endpoint stream gửi SSE `progress` theo các stage rule-based, Jev, công cụ và LLM, kết thúc bằng event `complete` hoặc `error`. Client gửi JSON và Bearer token như endpoint JSON. |
| Catalog | `GET /api/v1/vehicles`, `GET /vehicles/{id}`, `POST /vehicles/compare` | `data/structured/vehicles.json`; URL nguồn được làm giàu từ source registry. |
| Đề xuất | `POST /api/v1/recommendations` | Chấm điểm xác định theo catalog, mục đích, ngân sách, quãng đường và điều kiện sạc. |
| Chi phí/trả góp/điểm gần nhất | `GET /tools/cost/profiles`, `POST /tools/cost/estimate`, `POST /tools/installment/estimate`, `POST /tools/stores/nearby` | Dữ liệu và cấu hình trong data package; kết quả là ước tính. Điểm gần nhất cần tọa độ người dùng. |
| Điểm bán/dịch vụ/ưu đãi | `GET /stores`, `/services`, `/campaigns`, `/external-lookups` | `data/operational/` và `data/config/`; giữ nguồn/ngày xác minh. Google Maps dùng truy vấn ngoài, không giả vị trí trạm. |
| Yêu cầu và hàng đợi | `POST /api/v1/leads`, `GET /leads/mine`, `GET /leads`, `PATCH /leads/{id}/status` | Ghi DB; khách cần JWT, hàng đợi/cập nhật cần role `staff`; không xử lý thanh toán hoặc duyệt tín dụng tự động. |

Backend API thêm prefix `/api/v1` tại app router. FE có một transport JSON dùng timeout, bearer token và `cache: no-store`; lỗi HTTP được trả thành trạng thái lỗi, không dùng mock thay thế.

## Giới hạn tích hợp đã biết

- Chat stream qua SSE tại `/api/v1/chat/stream`; endpoint JSON giữ tương thích với client cũ. Các event progress báo stage đang chạy/bỏ qua/hoàn thành; nội dung cuối vẫn trả theo cùng response contract.
- Catalog/operational data được đọc từ các file dữ liệu tại runtime. Startup đồng bộ catalog xe và điểm bán sang DB; cần xác minh với DB thật trước khi gọi là smoke test thành công.
- Nguồn chương trình và số liệu luôn cần được đọc cùng ngày xác minh/điều kiện; ưu đãi không tự trừ vào giá.
- API lead lưu yêu cầu tư vấn vào backend; không có thanh toán, hồ sơ tín dụng hay cam kết nhân viên.
- Thiếu `NEXT_PUBLIC_API_BASE_URL` hoặc backend lỗi sẽ hiện lỗi; frontend không rơi về dữ liệu demo.
