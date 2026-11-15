# US-010 — tạo yêu cầu cọc mô phỏng

- **Một việc:** khách chọn xe, điểm tiếp nhận và số tiền cọc để tạo yêu cầu chờ nhân viên.
- **Nghiệm thu demo:** không thu tiền; số tiền hợp lệ; yêu cầu được đánh dấu minh họa và xem lại trong phiên.
- **Bố cục:** theo trang đặt xe VinFast: thanh chọn mẫu hẹp + ảnh xe lớn bên trái, cột bước/chọn xe/yêu cầu bên phải trên desktop; mobile xếp dọc. Bước cuối chỉ là trạng thái yêu cầu demo, không vẽ thanh toán thật.
- **Nghiệm thu API hiện hành:** `POST /api/v1/leads` với `kind=deposit`, auth khách và mã yêu cầu thật, trạng thái `pending_review`; đây là đề xuất, không thu tiền.
- **Bổ sung 2026-10-16:** mở form `/installment?kind=deposit` với mẫu xe/số tiền đã biết hoặc nhờ AI lập yêu cầu. AI phải trình họ tên, điện thoại, xe và số tiền để khách xác nhận trước gửi; dùng chung mã bản nháp chống trùng với form.

- **Điều hướng 2026-10-16:** biểu mẫu từ chat mở trong cùng tab, giữ phiên và bản nháp khi quay lại.
