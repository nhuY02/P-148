# TECH-010 — Đăng nhập theo cổng và vai trò

Yêu cầu 2026-10-17: tài khoản nhân viên không được đăng nhập từ cổng public. Áp dụng nhất quán cho cả admin.

## Hợp đồng

- `/login` gọi POST `/api/v1/auth/login`: chỉ cấp phiên cho customer.
- `/staff/login` gọi POST `/api/v1/auth/staff/login`: chỉ cấp phiên cho staff.
- `/admin/login` gọi POST `/api/v1/auth/admin/login`: chỉ cấp phiên cho admin.
- Backend dùng vai trò hiện hành trong DB và vai trò cố định của endpoint, không tin role/portal do client gửi. Kiểm credentials trước, sai cổng trả 403 và không tạo access session.
- Các endpoint dùng chung rate limit đăng nhập theo IP; sai mật khẩu/tài khoản không tồn tại vẫn 401.
- FE phòng thủ thêm: không lưu token hoặc điều hướng nếu response khác vai trò của cổng. Giữ returnTo, phiên độc lập và đổi mật khẩu bắt buộc.
- URL nội bộ không được xem là bí mật hoặc thay thế RBAC; API nghiệp vụ tiếp tục kiểm quyền. Không thu hồi phiên hiện có hoặc đổi DB schema trong thay đổi này.

## Kiểm chứng

Ma trận 3 vai trò × 3 endpoint, kể cả vai trò client giả mạo và tài khoản thiếu/khóa/sai mật khẩu; không cấp session khi sai cổng. Regression auth/role/idle/profile/admin/leads. FE kiểm đúng endpoint và không nhận token khác role; typecheck/build/browser API fixture.
