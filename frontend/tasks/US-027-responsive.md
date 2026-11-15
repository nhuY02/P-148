# US-027 — web tiếng Việt, responsive

- **Mục tiêu:** khách dùng các màn hình P0 trên web tiếng Việt và màn hình nhỏ.
- **Việc frontend:** responsive cho transcript, ô nhập chat, thẻ xe và bảng chi phí; đặt liên kết trong câu trả lời chat đến phần thông tin liên quan, gồm anchor trong trang và anchor ở trang đích; giữ khối giới thiệu trên trang chủ, bỏ khối giới thiệu lớn ở /advisor, /vehicles, /cost, /staff để vào chức năng chính ngay; dùng phông sans, màu chữ đủ tương phản; menu ở desktop/mobile chỉ hiện biểu tượng ba gạch, mở theo chiều dọc và có tên truy cập; trạng thái tải/lỗi/thử lại; điều hướng và nhãn có thể dùng bằng bàn phím.
- **Nghiệm thu:** liên kết từ chat mở đúng trang và đúng phần có `id`, gồm thông số mẫu xe, catalog và giả định/kết quả chi phí; có liên kết trong trang đến nhu cầu đã ghi; không tràn ngang hoặc che hành động chính trên màn hình nhỏ; hộp chat ở đầu nội dung trang và có tiêu đề cấp 1; nhãn xanh đọc rõ ở desktop/mobile; đi hết luồng P0 bằng bàn phím; trang chi tiết mở từ liên kết và quay lại được; lỗi có đường thử lại. Chuyển route cuộn về đầu nội dung; header sticky không bị mất và console không còn cảnh báo auto-scroll/smooth-scroll của Next.js. Khi chạy `pnpm dev`, các trang mới xem được giữ trong bộ nhớ biên dịch và cache điều hướng 10 phút để quay lại không phải biên dịch/tải dữ liệu trang ngay; cache dev tách khỏi build.
- **Phụ thuộc:** các màn hình P0 hoàn thành; kiểm tra luồng đầu-cuối ở cổng Demo 1.

- **Cập nhật 2026-10-10:** người dùng xác nhận web điện thoại là giao diện chính. Header dùng nút/menu 44px, giảm gap để giữ một hàng ở 320–430px. Trang cửa hàng theo US-012 chuyển controls trước map và list, input 16px, thao tác chạm lớn; chưa gọi đây là nghiệm thu toàn bộ các màn hình trên điện thoại thật.


**2026-10-20 / US-027 — C1 tải trang và điều hướng:** kiểm tra các trang công khai; xe không tồn tại phải có 404 rõ ràng và liên kết quay lại danh mục. Phân biệt API 404 với mất kết nối/lỗi máy chủ; không biến lỗi tạm thời thành xe không tồn tại. Kiểm tra HTTP, console và điều hướng local trước triển khai.
