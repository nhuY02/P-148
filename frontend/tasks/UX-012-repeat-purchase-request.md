# UX-012 — Gửi tiếp yêu cầu tư vấn mua xe

## Mục tiêu

Cho phép khách gửi nhiều yêu cầu tư vấn mua xe trong cùng một lần mở trang `/deposit`.

## Yêu cầu

- Sau khi backend lưu thành công, hiển thị xác nhận và giữ nguyên dữ liệu cho tới khi người dùng chọn tạo yêu cầu mới.
- Khi mở `/deposit` lần đầu, hai dropdown bắt đầu ở “Chọn mẫu xe” và “Chọn điểm bán”; không tự điền sẵn kể cả khi có mã xe trên URL.
- Hiển thị xác nhận đã lưu cùng liên kết đến lịch sử yêu cầu.
- Nút “Tạo yêu cầu mới” không submit form; nó bỏ xác nhận cũ, xóa cả mẫu xe và điểm bán để hai dropdown về trạng thái mặc định, giữ họ tên/số điện thoại, cuộn về đầu trang và báo người dùng cần chọn lại cả hai.
- Mẫu xe và điểm bán đều bắt buộc. Khi thiếu một trong hai, submit không gọi API và nêu rõ trường cần chọn.
- Sau khi chọn cả hai trường, người dùng chủ động gửi yêu cầu mới; không điều hướng hoặc tải lại trang.
- Giữ nguyên contract/backend, xác thực và nghiệp vụ tạo lead.

## Kiểm tra

- Typecheck và production build đạt.
- Typecheck và production build đạt sau khi thêm mặc định cho cả hai dropdown và bắt buộc chọn mẫu xe/điểm bán. Kiểm tra tương tác trình duyệt dùng mock API chưa hoàn tất do runner bị treo khi chờ request.
