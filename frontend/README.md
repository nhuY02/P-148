# Xe X frontend

Để setup và chạy backend + frontend từ thư mục gốc bằng một lệnh, xem [RUNBOOK.md](../RUNBOOK.md): `powershell -NoProfile -ExecutionPolicy Bypass -File .\run.ps1`.

Frontend Next.js gọi backend FastAPI cho chat, catalog, đề xuất, tính chi phí/trả góp, điểm bán, xác thực và yêu cầu nhân viên. Các file mock frontend trước đây đã được gỡ; khi API không dùng được, giao diện báo lỗi thay vì thay bằng dữ liệu giả.

## Chạy trên Windows

Đặt `NEXT_PUBLIC_API_BASE_URL` trỏ tới backend đang chạy (xem `.env.example`), rồi chạy từ thư mục này:

    pnpm install --frozen-lockfile
    pnpm dev

Mở URL local do Next.js in ra, thường là http://localhost:3000. Kiểm tra bằng `pnpm run typecheck` và `pnpm run build`. Nếu cổng 3000 bận, chạy `pnpm exec next dev -p 3001`.

## Ranh giới dữ liệu và API

API contract triển khai được ghi tại [specs/api-contracts.md](specs/api-contracts.md). Catalog dùng data package trong repo; campaign, dịch vụ, cửa hàng và calculator dùng các bundle operational/config. `GET /auth/me` và API leads dùng JWT; tài khoản đăng ký công khai luôn là customer, quyền staff do backend quản lý.

Chat gọi backend JSON từng lượt. Graph hiện stateless, chưa lưu lịch sử hội thoại và không stream. Các phép tính là ước tính theo giả định/nguồn trả về. Yêu cầu tư vấn được ghi vào backend và nhân viên có thể cập nhật trạng thái; không có thanh toán hoặc tự duyệt tín dụng. Trang cửa hàng yêu cầu tọa độ để tìm gần nhất, và mở Maps theo cấu hình truy vấn thay vì dựng marker giả.

Nguồn và ngày xác minh cần được xem cùng số liệu. Khi thiếu URL backend, mất mạng hoặc API lỗi, UI hiện trạng thái lỗi/rỗng; không có fallback mock.
