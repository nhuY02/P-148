# UX-008 — Giảm khựng khi chuyển navigation

## Mục tiêu

Giữ bố cục ổn định khi mở trang tài khoản và tránh gọi lại dữ liệu tài khoản khi chỉ chuyển giữa `/account` và `/history`.

## Nguyên nhân đã xác nhận

- `AccountView` hiển thị một dòng tải thay cho toàn bộ trang cho đến khi ba API hoàn thành.
- Mỗi lần đổi route, component được mount lại và gọi lại hồ sơ, yêu cầu của tôi và catalog xe.
- Clip được ghi trong Next.js development (có dấu Dev Tools); lần truy cập route đầu tiên có thể thêm thời gian biên dịch trong môi trường phát triển.

## Phạm vi triển khai

- Hiển thị skeleton có kích thước gần với trang tài khoản trong lần tải đầu.
- Dùng chung snapshot trong bộ nhớ khi điều hướng giữa tổng quan và lịch sử.
- Làm mới snapshot sau khi phiên đăng nhập đổi hoặc backend nhận yêu cầu mới.
- Không đổi giao diện nghiệp vụ, API hay cấu trúc route.

## Nghiệm thu

- Chuyển giữa `/account` và `/history` không hiển thị lại trạng thái chờ sau lần tải đầu.
- Khi tạo yêu cầu mới, lần mở trang tài khoản tiếp theo tải dữ liệu mới.
- Typecheck và production build đạt.

## Giới hạn

Lần mở route đầu trong `next dev` vẫn có thể khựng do biên dịch trang. Kiểm tra trải nghiệm điều hướng ổn định cần đo thêm trên production build hoặc lần truy cập thứ hai.
