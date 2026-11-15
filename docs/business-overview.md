# Thống kê yêu cầu mua xe — TECH-015

Trong Admin → Tổng quan, chọn 7 ngày, 30 ngày hoặc khoảng ngày tùy chọn, rồi bấm **Xem thống kê**. Khoảng ngày bao gồm cả hai đầu, tối đa 366 ngày, theo múi giờ Việt Nam (UTC+7).

- **Yêu cầu theo ngày:** số hồ sơ được tạo trong ngày, chia đặt cọc, trả góp, tư vấn mua xe; ngày không có hồ sơ vẫn hiện 0.
- **Tình trạng hồ sơ:** trạng thái hiện tại của những hồ sơ được tạo trong khoảng chọn. Đây không phải lịch sử trạng thái theo từng ngày.
- **Mẫu xe được quan tâm:** tối đa 5 mẫu có nhiều hồ sơ nhất; một khách có thể gửi nhiều hồ sơ. Các mẫu còn lại được cộng ở chú thích. Phần trăm tính trên tổng hồ sơ, làm tròn đến số nguyên nên tổng phần trăm hiển thị có thể lệch 100%.
- **Khách gửi yêu cầu:** số tài khoản không trùng, tính từ người gửi hồ sơ trong khoảng chọn.
- **Thông tin hệ thống hiện tại:** tổng tài khoản, nhân viên/admin được bật, hồ sơ đang chờ và báo lỗi chưa hoàn tất. Nhóm này không phụ thuộc bộ lọc ngày và không đo số người đang trực tuyến.

Các số liệu được tổng hợp bằng SQL từ bảng hồ sơ hiện có, không tạo bảng/migration hay ghi dữ liệu. Trạng thái tiếp nhận/chấp thuận sơ bộ không được tính là bán xe thành công. Chưa có chỉ số xe đã bán hoặc doanh thu khi chưa có luồng xác nhận hoàn tất giao dịch.

API: `GET /api/v1/admin/business-overview?days=30`, hoặc dùng đồng thời `start_date=YYYY-MM-DD&end_date=YYYY-MM-DD`. Chỉ tài khoản admin được đọc; dữ liệu trả về là tổng hợp, không có nội dung hồ sơ, email hay thông tin liên hệ khách hàng.

## Kiểm chứng local ngày 20/10/2026

- 46 kiểm tra backend liên quan đạt (17 ca thống kê mới, cùng Langfuse và theo dõi dùng thử); không gọi nhà cung cấp AI/telemetry thật.
- Typecheck và production build frontend đạt.
- Chromium với dữ liệu giả có nhãn, context riêng ở 1366px/390px: biểu đồ, bảng số liệu bằng bàn phím, bộ lọc 7/30/tùy chọn, ngày sai, lỗi tải/thử lại và phản hồi muộn đều đạt; không tràn ngang trang hay lỗi JavaScript.
- Tổng hợp chỉ đọc trên PostgreSQL local: 52 hồ sơ trong 7 ngày tại thời điểm kiểm tra, gồm 19 đặt cọc, 8 trả góp, 25 tư vấn; 11 tài khoản gửi. Tổng theo ngày khớp tổng hồ sơ.
- Không tạo hồ sơ thử thật, không triển khai EC2. Backend local được tạo lại với `BACKEND_HOST_PORT=8001` trong môi trường lệnh để khớp URL frontend; không thay khóa hoặc nội dung `.env`. Khi tạo lại Docker lần sau cần giữ cùng cấu hình cổng.
