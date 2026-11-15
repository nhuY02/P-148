# TECH-004 — Admin tạo tài khoản nội bộ trực tiếp

Yêu cầu 2026-10-16: tạo tài khoản nhân viên từ admin, không cần đăng ký khách rồi nâng quyền.

- Mục Tài khoản & phân quyền có nút mở form họ tên, email, mật khẩu và xác nhận mật khẩu; chọn Nhân viên (mặc định) hoặc Quản trị viên theo các quyền hiện hữu.
- POST /api/v1/admin/accounts chỉ cho admin còn phiên hợp lệ. Tài khoản mới đăng nhập bằng luồng tương ứng và áp dụng idle timeout hiện có; theo TECH-005 phải đổi mật khẩu được cấp trước khi vào nghiệp vụ.
- Email chuẩn hóa trim/lowercase, kiểm tra định dạng; không áp giới hạn domain của đăng ký khách cho tài khoản do admin cấp. Từ chối email trùng (kể cả tài khoản bị khóa), không ghi đè/nâng role tài khoản đã có.
- Mật khẩu theo yêu cầu hiện có: 8–128 ký tự, chữ hoa/thường, số và ký tự đặc biệt. Chỉ lưu hash; không đưa password/hash vào response hoặc audit log. API không trả JWT của tài khoản vừa tạo.
- Tạo user và nhật ký admin trong cùng transaction, bắt xung đột unique khi hai yêu cầu cùng email. Tạo thành công cập nhật danh sách ngay và xóa ô mật khẩu; disable submit khi gửi, giữ form khi lỗi xác định. Lỗi kết nối không tự gửi lại.
- Giữ giao diện sáng, font/màu/button/form hiện hữu, bố cục form theo card + list CRUD; không thêm framework hay đổi các tab khác.

Kiểm tra: admin tạo và nhân viên đăng nhập/nhận đúng quyền; khách/staff/guest/anonymous/idle không tạo được; password/hash không lộ; input, duplicate, race unique, audit transaction; frontend states/typecheck/build; kiểm tra UI nếu môi trường cho phép. Không tạo tài khoản thử trong DB thật.

Kết quả: 42 backend tests và 37 frontend tests đạt; typecheck/build 22 routes đạt. Browser QA DB riêng xác nhận tạo → xuất hiện danh sách → nhân viên đăng nhập được, duplicate và confirmation mismatch. Viewport override không áp dụng kích thước 375px thực tế nên chưa xác nhận mobile. Backend Docker local đã reload, endpoint/health xác nhận; EC2 chưa triển khai.


**2026-10-20 / TECH-004:** nút Kích hoạt và Vô hiệu hóa trong bảng tài khoản cùng kích thước, giữ nguyên thao tác/quyền.
