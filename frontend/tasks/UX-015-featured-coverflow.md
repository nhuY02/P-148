# UX-015 — Sáu mẫu xe nổi bật với Coverflow

## Yêu cầu đã chốt

Phần Một số mẫu xe nổi bật chỉ chọn 4–6 mẫu, tự xoay vòng. Mẫu chính nổi lên ở giữa, hai mẫu bên cạnh nhỏ hơn và hơi mờ. Không gọi cả 19 mẫu là nổi bật.

## Triển khai

- Chọn 6 ID hiện có: Amio, Evo, Feliz II, Evo Grand, Viper, Kinet. Đây là lựa chọn biên tập để giới thiệu nhiều kiểu xe, không phải xếp hạng bán chạy/lượt yêu thích.
- Chỉ lấy ảnh/thông số/nguồn từ catalog, không tạo xe hoặc số liệu giả khi tải lỗi.
- Mỗi 3,5 giây đưa mẫu kế tiếp ra giữa, xoay vòng liên tục. Có trước/sau, chọn mẫu, vuốt và phím mũi tên.
- Dừng tự chuyển khi hover/focus, tab ẩn hoặc prefers-reduced-motion. Thẻ chính mở chi tiết; chọn thẻ bên cạnh để đưa ra giữa.
- Có link xem tất cả mẫu căn bên phải trên desktop và điện thoại; giữ tiêu đề “Một số mẫu xe nổi bật”, bỏ dòng mô tả bên dưới theo yêu cầu ngày 2026-10-18, không gắn nhãn bán chạy.
- Giữ hero và toàn bộ catalog. Kiểm tra build, dữ liệu chọn lọc và trình duyệt desktop/điện thoại.

## Trạng thái

Đã tích hợp. Typecheck/build 24 routes và 2 unit tests đạt. Browser xác nhận sáu mẫu, autoplay, vòng lặp, phím mũi tên, chọn thẻ bên và focus; 1366px/480px không tràn ngang. Logic vuốt ngang/bỏ qua vuốt dọc kiểm bằng unit test; chưa thử thao tác vuốt trên thiết bị cảm ứng thật. Ảnh: ../reports/featured-coverflow-desktop.png và featured-coverflow-mobile.png. Chưa triển khai EC2.
