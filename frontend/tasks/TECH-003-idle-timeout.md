# TECH-003 — Idle timeout theo vai trò

Yêu cầu và lựa chọn của người dùng 2026-10-16: khách 30 phút, nhân viên/admin 15 phút không hoạt động thì hết phiên.

- Backend lưu thời hạn idle riêng cho từng token trong DB; từ chối token quá hạn ở REST, chat/SSE và WebSocket. Endpoint báo hoạt động chỉ gia hạn phiên chưa hết hạn, không thể hồi sinh phiên cũ.
- JWT vẫn có hạn tuyệt đối 7 ngày; idle không kéo dài hạn tuyệt đối. Cấu hình CUSTOMER_IDLE_TIMEOUT_SECONDS=1800, STAFF_IDLE_TIMEOUT_SECONDS=900, ADMIN_IDLE_TIMEOUT_SECONDS=900.
- Chỉ hoạt động chủ động ở vùng vai trò đang dùng mới gửi POST /auth/activity: pointerdown, keydown, wheel, touchmove đáng tin cậy khi trang hiển thị. Không tính mousemove, poll, websocket ping, focus, mở/reload trang. Gộp báo hoạt động tối đa 15 giây; gần hạn gửi ngay. Thời gian server nhận báo là căn cứ; không nhận thời gian tùy ý từ client.
- GET /auth/session xác minh và đồng bộ thời gian còn lại, không gia hạn. Các tab cùng vai trò chia sẻ deadline; vai trò khác độc lập. Đổi token bỏ qua phản hồi muộn của token cũ.
- Đóng trình duyệt/sleep/offline không dừng đồng hồ. Khi trở lại kiểm tra trước gia hạn; hết hạn xóa token đúng vai trò, bỏ màn hình riêng và thông báo ở trang đăng nhập.
- Token cũ chưa có bản ghi idle phải đăng nhập lại một lần sau triển khai. Không khởi tạo deadline mới từ token cũ trên request để tránh kéo dài phiên cũ.
- Lỗi mạng giữ phiên đến deadline đã xác minh, không tự gia hạn offline. Không xóa dữ liệu nghiệp vụ hoặc lead.

Kiểm tra: giả lập đồng hồ server/client, ranh giới timeout, poll/socket không gia hạn, hoạt động không hồi sinh, idle/absolute, tab và vai trò độc lập, đổi tài khoản, migration, regression auth/chat; typecheck/build. Không xác nhận deployment từ kiểm tra local.

Kết quả: 53 backend tests, 33 frontend tests, typecheck và production build 22 routes đạt. Docker backend local đã nạp bản mới, PostgreSQL head=0008, idle_seconds=1800/900/900, health=200. EC2 chưa triển khai. Không gọi provider ngoài khi kiểm thử.
