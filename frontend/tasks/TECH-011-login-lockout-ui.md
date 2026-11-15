# TECH-011 — UI khóa đăng nhập tạm

- Trạng thái: đang triển khai.
- Phạm vi: AuthView login và StaffAccessView cho staff/admin; giữ giao diện đăng ký và returnTo.
- Hợp đồng: lỗi backend có X-Auth-Error: account_locked và Retry-After (giây). CORS cho phép đọc hai header; các lỗi khác giữ nguyên.
- Nghiệm thu: khóa ô mật khẩu và nút gửi, xóa mật khẩu khi bị khóa; email vẫn sửa; đổi email mở form, quay lại email bị khóa vẫn chờ; hết hạn tự mở. Không tự gửi yêu cầu khi hết hạn, không biến 429 theo IP thành khóa tài khoản. Đếm ngược không đọc mỗi giây qua screen reader.
- Kiểm tra: typecheck, kiểm thử metadata lỗi và Chromium qua API fixture ở desktop/mobile, không khóa tài khoản thật.

## Hoàn tất — 2026-10-19
- Đã tích hợp hook use-login-lockout, LoginLockoutNotice vào AuthView/StaffAccessView. Mật khẩu được xóa khi khóa; đếm ngược mm:ss, hết hạn không tự gửi login. Giữ hạn khóa riêng từng email trong màn hình; email vẫn sửa được sau khi nhận phản hồi. Đăng ký giữ nguyên.
- ApiRequestError giữ metadata X-Auth-Error/Retry-After; chỉ 429 account_locked kích hoạt khóa. Backend bổ sung mã header và expose CORS, giữ detail dạng chuỗi tương thích.
- Typecheck đạt; toàn bộ 65 Node tests và 8 backend lockout tests đạt. Chromium: 6 tổ hợp customer/staff/admin × desktop/mobile cùng kiểm tra khóa, đổi email, quay lại email khóa, thời gian 10:00 → 08:59 → mở lại, không tự submit và 429 IP không khóa ô nhập. Đăng ký kiểm riêng đạt. Tất cả API trong browser bị intercept, không khóa tài khoản thật.
- Ảnh frontend/reports/login-lockout-{customer,staff,admin}-{desktop,mobile}.png; script QA tmp/check_login_lockout_ui.py. Backend local đã restart, health ok; CORS expose đúng metadata. Chưa deploy EC2.
