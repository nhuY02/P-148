# UX-004 — Phân trang catalog xe

## Mục tiêu

Giảm độ dài trang catalog bằng cách chỉ hiển thị một nhóm xe tại một thời điểm.

## Phạm vi

- Hiển thị tối đa 6 xe mỗi trang, với điều hướng trước/sau và các số trang.
- Hiển thị phạm vi kết quả đang xem và tổng số kết quả sau lọc.
- Tìm kiếm và lọc mẫu vẫn áp dụng trên toàn bộ catalog; thay đổi bộ lọc đưa về trang đầu.
- Điều khiển phân trang có trạng thái bàn phím, tên truy cập được và dùng được trên màn hình hẹp.

## Ngoài phạm vi

- Không thay đổi nguồn API, thứ tự xe hay giao diện chi tiết xe.
- Không thêm tải vô hạn hoặc lựa chọn số xe mỗi trang.

## Nghiệm thu

- Chỉ tối đa 6 thẻ xe hiển thị cùng lúc.
- Nút trang đổi đúng kết quả; nút trước/sau bị khóa ở hai đầu.
- Thay đổi tìm kiếm/lọc hiển thị đúng kết quả và quay về trang 1.
- Trạng thái trang hiện tại và dải kết quả được thông báo rõ.
