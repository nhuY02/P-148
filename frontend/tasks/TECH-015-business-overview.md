# TECH-015 — Biểu đồ tổng quan nghiệp vụ


**2026-10-20 / TECH-015 — Tổng quan nghiệp vụ:** ba biểu đồ từ dữ liệu hồ sơ thật: yêu cầu theo ngày (đặt cọc/trả góp/tư vấn), trạng thái hiện tại của hồ sơ tạo trong khoảng chọn, top 5 mẫu xe theo số hồ sơ. Bộ lọc 7/30 ngày hoặc khoảng tùy chọn tối đa 366 ngày, ngày theo giờ Việt Nam. Tổng số hồ sơ và khách gửi thay đổi theo bộ lọc; số tài khoản/nhân viên/admin và báo lỗi hiện tại được ghi rõ riêng, không hiểu là dữ liệu phát sinh trong khoảng. Không có chỉ số mua thành công/doanh thu vì chưa có luồng xác nhận bán xe; không gán duyệt/tiếp nhận thành bán thành công.

Nghiệm thu: API chỉ admin, aggregate trong DB, khoảng ngày theo UTC+7 và biên đầu/cuối chính xác; ngày không phát sinh có giá trị 0; thống kê trạng thái hiện tại, không lịch sử thay đổi trạng thái; số lượt là số hồ sơ, không phải số xe bán/khách duy nhất trừ chỉ số Khách gửi yêu cầu. Biểu đồ có nhãn/nguồn/phạm vi, xem số liệu bằng bàn phím, loading/empty/error và chặn phản hồi cũ. Dữ liệu thật từ backend, không tạo hồ sơ thật khi kiểm thử. Giữ phong cách card/token Tabler hiện có, không cần thư viện biểu đồ mới cho cột/thanh đơn giản. Chỉ local, không deploy EC2.

**Trạng thái: hoàn tất local.** API aggregate SQL và ba biểu đồ SVG/HTML đã tích hợp; không thêm dependency hay migration. Bộ lọc không hợp lệ chưa được áp dụng; lỗi tải xóa kết quả cũ, có thử lại; bỏ qua phản hồi muộn. Số hệ thống hiện tại tách khỏi số liệu theo ngày.

Bổ sung sau phản hồi người dùng: sửa HTTP query preset days=7/30 bị 422 do Literal số không nhận chuỗi query. Hai ca regression tái hiện trước sửa, 19 ca thống kê đạt sau sửa; route trong container/PostgreSQL thật trả 200, đủ 7/30 ngày. Đã restart backend local, không triển khai EC2.

Kiểm chứng: 46 ca backend liên quan đạt, external_provider_attempts=0; typecheck/build đạt. Chromium fixture 1366/390 kiểm bộ lọc, bàn phím/bảng dữ liệu, retry, phản hồi muộn, không tràn ngang/pageerror. PostgreSQL thật đọc 7 ngày được 52 hồ sơ/11 khách, tổng theo ngày khớp. Ảnh: reports/business-overview-{1366,390}.png. Chi tiết cách tính: ../../docs/business-overview.md. Chưa deploy EC2.
