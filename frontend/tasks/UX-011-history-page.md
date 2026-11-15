# UX-011 — Tách trang lịch sử yêu cầu khỏi hồ sơ tài khoản

## Mục tiêu

Trang `/history` tập trung vào các yêu cầu đã gửi; không hiển thị tổng quan hoặc điều hướng hồ sơ.

## Yêu cầu

- Giữ header/footer chung của website.
- Chỉ hiển thị tiêu đề lịch sử, trạng thái tải/lỗi/đăng nhập, danh sách leads hoặc trạng thái rỗng.
- Không hiển thị lời chào hồ sơ, sidebar tài khoản, badge trạng thái tài khoản hay shortcut sang tác vụ khác.
- Tiếp tục yêu cầu đăng nhập và dùng cache/API hiện tại để lấy lịch sử; không đổi backend hay nghiệp vụ gửi yêu cầu.

## Kiểm tra

- Typecheck và production build đạt.
- Kiểm tra `/history` với dữ liệu đã đăng nhập và khi chưa đăng nhập; xác nhận trang không có các khối hồ sơ/tổng quan.
