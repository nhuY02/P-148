# TECH-001 — nối data package qua backend vào frontend

- **Mục tiêu:** dùng data package hiện hành qua API backend trong các luồng catalog/tư vấn/chi phí/điểm bán/tài khoản/yêu cầu; bỏ mock frontend.
- **Đã làm:** thêm endpoint catalog, so sánh, đề xuất, campaign/service/store/config lookup và leads; cập nhật đồng bộ DB; nối service/frontend; gỡ các module mock và dữ liệu xe/cửa hàng/hàng đợi giả.
- **Contract:** [API đang triển khai](../specs/api-contracts.md); base URL cấu hình bằng `NEXT_PUBLIC_API_BASE_URL`.
- **Quyết định:** UI không fallback sang fixture khi API lỗi; giá trị phải theo nguồn; chat JSON stateless; request/approval/tài khoản phải qua backend RBAC.
- **Nghiệm thu cần có:** typecheck/build; server FastAPI khởi động với DB được cấu hình; smoke test catalog, chat, calculators, auth/leads bằng API thật; kiểm tra UI khi API lỗi.
- **Trạng thái:** code nối luồng đã thực hiện; build và runtime backend cần xác nhận riêng theo môi trường.
