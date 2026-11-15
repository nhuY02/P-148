# Khóa đăng nhập tạm theo tài khoản

- Nhập sai mật khẩu 5 lần trong cửa sổ 15 phút: khóa đăng nhập 10 phút, tính từ lần sai thứ 5.
- Dùng chung cho khách hàng, nhân viên, admin và mọi địa chỉ IP. Email được chuẩn hóa chữ thường và bỏ khoảng trắng đầu/cuối.
- Lần sai thứ 5 và các lần thử trong thời gian khóa trả HTTP 429, thông báo tiếng Việt và header Retry-After (giây còn lại).
- Thử lại khi đang khóa không kéo dài thời gian khóa. Mật khẩu đúng cũng chưa được đăng nhập khi còn khóa.
- Hết hạn khóa tự cho thử lại; đăng nhập thành công ở đúng cổng xóa bộ đếm. Đúng mật khẩu nhưng sai cổng không xóa bộ đếm.
- Bộ đếm và hạn khóa lưu trong app_users qua migration 0011; PostgreSQL khóa hàng trong giao dịch để tuần tự hóa các lần đăng nhập đồng thời. Restart backend không xóa trạng thái.
- Giữ nguyên giới hạn IP 15 lượt/60 giây. Khóa đăng nhập không đổi is_active, không thu hồi các phiên đã đăng nhập và không yêu cầu admin mở khóa.

Kiểm tra trên một tài khoản thử riêng: sai 4 lần nhận lỗi thông tin đăng nhập; sai lần thứ 5 nhận thông báo khóa 10 phút; đổi mạng hoặc sang cổng khác vẫn bị khóa; sau 10 phút dùng đúng mật khẩu tại đúng cổng đăng nhập được. Không dùng tài khoản đang làm việc để thử khóa.

Kiểm thử tự động: tests/test_account_login_lockout.py dùng database SQLite riêng và đồng hồ giả; không thử sai mật khẩu trên tài khoản thật. Các bài kiểm thử SQLite không thay thế kiểm tra tranh chấp khóa hàng trên PostgreSQL.
