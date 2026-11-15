# US-008 — tạo yêu cầu trả góp

- **Một việc:** khách xác nhận phương án và tạo yêu cầu `pending_review`.
- **Nghiệm thu API hiện hành:** `POST /api/v1/leads` với `kind=installment`, auth khách và dữ liệu lưu backend; trả mã và trạng thái `pending_review`, nhân viên xử lý tại `/staff`.
- Khách tự gửi từ form hoặc nhờ AI thu thập dữ liệu. AI trình bản tóm tắt và chỉ tạo đơn sau lượt xác nhận riêng; thông tin liên hệ, nghề nghiệp/thu nhập tự khai cần đầy đủ.
- Cả hai đường dùng cùng dịch vụ tạo lead và mã bản nháp để chống gửi trùng khi thử lại/chuyển cách thực hiện.
- Không thu CCCD, không thu tiền và không tự duyệt tín dụng. Lỗi xác thực hoặc lưu đơn phải được nói rõ, không báo tạo thành công.

- **Sửa theo video 2026-10-16:** lưu chế độ AI hỗ trợ theo phiên; khi model lỗi, hỏi trường thiếu cụ thể, không lặp menu chọn phương thức. Chỉ hiện action hiện hành. Quay lại chat từ form phải giữ conversation ID, lịch sử và request key.

- **Sửa video cuối 2026-10-16:** giữ điện thoại hợp lệ tại server; thu nhập ngắn như “30 củ” theo câu hỏi đang thu thập được ghi nhận đúng 30 triệu/tháng. Đủ dữ liệu thì server tạo preview chờ xác nhận, không lặp retry do model. Kiểm thử từ thu nhập đến preview và xác nhận bằng dữ liệu giả trong DB kiểm thử.
