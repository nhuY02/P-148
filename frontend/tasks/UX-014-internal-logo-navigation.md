# UX-014 — Logo điều hướng đúng khu vực nội bộ

## Yêu cầu

Logo DaiDaiDi trong khu vực admin dẫn về `/admin`; khu vực nhân viên (kể cả báo lỗi) dẫn về `/staff`. Trang khách giữ `/`. Nhãn truy cập mô tả đúng đích đến. Giữ phiên theo vai trò hiện hành, không chuyển token admin/staff sang phiên khách.

## Kiểm tra

Typecheck và production build; kiểm tra đường dẫn được truyền vào BrandMark theo layout.

## Trạng thái

Đã sửa. Typecheck và production build 24 routes đạt; kiểm HTML qua HTTP xác nhận logo admin → /admin, nhân viên → /staff, trang khách → / cùng aria-label tương ứng.
