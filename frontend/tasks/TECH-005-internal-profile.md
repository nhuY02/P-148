# TECH-005 — Tài khoản cá nhân nội bộ

Yêu cầu 2026-10-16: nhân viên nhận biết tài khoản đang dùng, xem thông tin và đổi mật khẩu; tài khoản do admin cấp phải đổi mật khẩu lần đầu.

- `/staff/account` và `/admin/account` dùng đúng phiên từng vai trò. Header hiện họ tên + vai trò và liên kết tài khoản. Email/họ tên/vai trò chỉ đọc; quyền quản lý vẫn ở admin.
- Trang có trạng thái tải, lỗi/thử lại; form mật khẩu hiện tại, mật khẩu mới và xác nhận, quy tắc hiện có. Không lưu mật khẩu trình duyệt/state sau thành công. Chặn gửi lặp, thông báo lỗi rõ.
- Cờ DB `must_change_password` mặc định false cho tài khoản cũ/đăng ký khách, true khi admin tạo mới (staff/admin). Phiên bắt buộc đổi chỉ được xem tài khoản, duy trì idle, đổi mật khẩu hoặc đăng xuất; API nghiệp vụ và socket bị chặn phía server.
- Đổi mật khẩu xác minh mật khẩu hiện tại, không cho dùng lại, không nhận email/role/user_id từ client. Thay hash và xóa mọi phiên cũ của chính user trong một transaction; cấp phiên mới cho tab đang đổi. Audit chỉ lưu hành động, không chứa mật khẩu/hash.
- Giữ giao diện sáng, layout ngang/brand hiện hữu; hai card thông tin và bảo mật, một cột trên mobile. Dùng references Tabler settings/card/form làm hướng dẫn; Hermes CLI/MCP không có trên máy.
- Kiểm chứng API quyền, lần đầu, mật khẩu sai/yếu/trùng, phiên cũ vô hiệu, không ảnh hưởng user khác, hồi quy auth/idle/admin; frontend test/typecheck/build và browser desktop/narrow.

Trạng thái: đã tích hợp và kiểm chứng local. 65 backend tests về tài khoản/quyền/phiên và 237 native chat/calculator regression đạt (external_provider_attempts=0); 41 frontend tests, typecheck, build 24 routes đạt. Browser DB riêng xác nhận nhận diện admin/nhân viên, chuyển bắt buộc đổi mật khẩu và không bỏ qua bằng link khu vực làm việc; viewport thực tế 375px không tràn ngang. Đổi mật khẩu/rotation kiểm bằng API và form harness. Migration 0009 đã nạp trên Docker local, health=200; chưa triển khai EC2.
