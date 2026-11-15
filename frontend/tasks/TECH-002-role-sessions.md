# TECH-002 — Phiên độc lập theo vai trò

Yêu cầu 2026-10-16: đăng nhập admin/nhân viên không đẩy nhau ra; cơ chế tab, hết hạn và đăng xuất nhất quán.

## Hợp đồng

- Ba vùng customer/staff/admin có token riêng. Đăng nhập chỉ thay phiên cùng vai trò; đăng xuất chỉ kết thúc phiên đang dùng.
- Các tab cùng origin chia sẻ phiên cùng vai trò. Tab mới tiếp tục phiên hợp lệ; URL không mang thông tin xác thực. Profile/trình duyệt khác cần đăng nhập.
- Đổi tài khoản cùng vai trò làm màn hình liên quan bỏ dữ liệu cũ và tải lại. Vai trò khác không bị tác động.
- Backend xác minh chữ ký, hạn token, tài khoản còn hoạt động và vai trò hiện tại. Logout thu hồi đúng token ở DB.
- 401 kết thúc đúng token bị từ chối, không xóa token mới do phản hồi cũ. 403 là thiếu quyền; lỗi mạng/5xx giữ phiên và cho thử lại.
- Giữ hạn JWT hiện có 7 ngày, không tự gia hạn. Frontend kiểm tra hạn khi vào trang, focus và định kỳ; server quyết định quyền.
- Giữ Bearer API/storage hiện hữu để tương thích; chưa chuyển sang HttpOnly cookies/BFF. Không coi đây là toàn bộ hardening bảo mật.

## Kiểm tra

Regression ba vai trò, logout từng vai trò, đổi cùng vai trò, hạn token, 401 cũ, lỗi mạng, logout/replay phía server, khóa/đổi quyền tài khoản; typecheck/build. Chỉ xác nhận remote sau bằng chứng deploy.
