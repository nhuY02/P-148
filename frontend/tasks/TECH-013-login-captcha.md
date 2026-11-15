# TECH-013 — Xác minh bổ sung khi đăng nhập đáng ngờ

- Trạng thái: đang triển khai; chưa có cấu hình Turnstile thật, chưa kích hoạt bảo vệ thật.
- Phạm vi: ba cổng đăng nhập customer/staff/admin, không đổi đăng ký.
- CAPTCHA xuất hiện khi tài khoản sai từ 3 lần trong cửa sổ 15 phút, hoặc IP gửi trên 3 lượt đăng nhập/60 giây. Ngưỡng khóa tài khoản 5 lần/10 phút và giới hạn IP 15 lượt/60 giây được giữ.
- Backend xác minh Turnstile; kiểm thành công, hostname cho phép, action đăng nhập và dữ liệu ràng buộc email/cổng. Không tin kết quả chỉ từ giao diện. Lỗi dịch vụ dừng thử mật khẩu, không tự bỏ qua CAPTCHA.
- Giao diện chỉ tải widget khi backend yêu cầu; thông báo dễ hiểu, token chỉ ở bộ nhớ, không tự gửi mật khẩu sau xác minh. Đổi email, token hết hạn hoặc đã sử dụng phải xác minh mới. Khóa tài khoản được ưu tiên hơn widget.
- Cấu hình thiếu/khóa thử không được coi là đã bảo vệ production. Cần site key công khai, secret key chỉ ở backend và danh sách hostname trước khi bật.
- Kiểm tra: backend dùng dữ liệu thử riêng và giả lập Siteverify; FE test/typecheck/build, browser desktop/mobile bằng fixture. Không khóa tài khoản thật, không dùng khóa thử cho người dùng thật.

## Đã tích hợp, chờ kích hoạt thật
- BE/FE hoàn tất, default tắt do người dùng chưa có cấu hình thật. Không dùng khóa thử cho production; hướng dẫn docs/login-captcha.md tại gốc project.
- 26 BE CAPTCHA tests và 29 auth/lockout/portal regression liên quan đạt; 81 Node tests, typecheck, production build 24 routes đạt.
- Browser fixture 6 tổ hợp vai trò × desktop/mobile đạt, không đụng tài khoản thật. Ảnh reports/login-captcha-*.png có nhãn kiểm thử.
- File FE: LoginCaptcha, use-login-captcha, AuthView/StaffAccessView, auth-api/proposed-api, globals.css và tests. Phần BE là yêu cầu full-stack của người dùng: services/login_captcha, auth_routes, config và .env.example.
- Chưa có site key/secret/hostname, chưa xác minh với widget production, chưa deploy EC2. Bước tiếp theo: chủ website tạo cấu hình Turnstile và đặt biến backend rồi tạo lại container.
