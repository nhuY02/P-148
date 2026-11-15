# UX-010 — Khôi phục giao diện đăng nhập và đăng ký

## Mục tiêu

Đảm bảo hai route auth tiếp tục dùng giao diện độc lập sau khi build lại frontend/backend.

## Yêu cầu đã chốt

- `/login` và `/register` không dùng header/footer navigation công khai; chỉ giữ nhận diện thương hiệu.
- Cùng một layout chia đôi: phần giới thiệu và form tài khoản.
- Nền gradient xanh xám dịu, không chói; nhãn trường căn trái, tiêu đề form căn giữa.
- Form vừa trong một viewport desktop phổ biến, không tạo thanh cuộn trang.
- Không có nhãn “Tài khoản”, câu backend, hoặc liên kết “Tư vấn” trên form.
- Giữ nguyên luồng gọi API, tên trường, validation, điều hướng sau đăng nhập/đăng ký và link chuyển giữa hai form.

## Kiểm tra

- Production build hoàn tất.
- Mở trực tiếp `/login` và `/register` tại `localhost:3000`, kiểm tra nội dung/accessibility tree và ảnh chụp ở 1280×720; cả hai trang không hiển thị header/footer navigation và nằm gọn trong viewport.
