# UX-013 — Banner xe tự chuyển ở trang chủ

## Yêu cầu đã chốt 2026-10-16

Theo hai ảnh tham chiếu của người dùng: banner tràn ngang, nội dung và CTA bên trái đè trên cùng nền, hình xe lớn tự chuyển bên phải; bỏ khung thẻ xe trắng tách rời. Dùng ảnh và dữ liệu catalog hiện có, không tạo thông số mới.

## Nghiệm thu

- Tự chuyển mỗi 2,7 giây theo cập nhật 2026-10-17; ẩn toàn bộ mũi tên, số thứ tự và chấm chọn ở chân banner. Không có nút Tạm dừng theo yêu cầu trước đó.
- Dừng khi hover, focus, tab bị ẩn hoặc người dùng yêu cầu giảm chuyển động.
- Tên xe, liên kết và thông số đồng bộ với ảnh; có trạng thái tải/lỗi và thử lại.
- Desktop banner liền mạch; điện thoại chữ phía trên, xe phía dưới, không tràn ngang.
- Kiểm tra typecheck, production build và trình duyệt nếu có.

## Trạng thái

Đã tích hợp. Typecheck và production build 24 routes đạt. Browser xác nhận autoplay/chuyển tiếp/chọn mẫu/tạm dừng với API local thật; desktop 2560px và một cột ở 480px không tràn ngang. Công cụ viewport chưa cho kiểm chứng đúng 390px. Ảnh: ../reports/hero-slider-preview.png. Dev local cổng 3000; chưa triển khai EC2.


**2026-10-16 / UX-013 căn chỉnh:** desktop giữ căn trái; ở breakpoint điện thoại <=640px, tiêu đề, mô tả, badge và nhóm nút căn giữa theo yêu cầu người dùng.

Kiểm chứng căn chỉnh: build 24 routes đạt; browser 480px căn giữa h1/mô tả/CTA, không tràn ngang; 780px giữ căn trái. Ảnh ../reports/hero-centered-mobile.png.


**2026-10-16 / UX-013 tương tác:** sửa hover/focus/active của link cửa hàng trên nền xanh (không hiện nền trắng làm mất chữ); tự chuyển mỗi 3,5 giây, hiệu ứng mờ nhanh hơn; bỏ nút Tạm dừng ở mép phải theo yêu cầu. Giữ dừng khi hover/focus, tab ẩn và giảm chuyển động.

Kiểm chứng tương tác: production build 24 routes đạt; browser xác nhận link cửa hàng mở /stores, focus nền trong suốt/chữ sáng, không còn nút Tạm dừng, autoplay đổi xe; ảnh ../reports/hero-interactions-fixed.png.

**2026-10-17 / cập nhật:** người dùng yêu cầu ẩn cụm điều khiển khoanh đỏ và rút thời gian tự chuyển còn 2,6–2,8 giây; chọn 2,7 giây. Thu gọn khoảng đệm chân banner khi bỏ điều khiển, đặc biệt trên mobile. Coverflow mẫu nổi bật bên dưới giữ 3,5 giây. Giữ pause khi hover/focus/tab ẩn/reduced motion.

Kiểm chứng cập nhật 2026-10-17: typecheck/build đạt; browser production/API fixture không còn controls, autoplay đo khoảng 2.700 ms; desktop 1366px và mobile 390px không tràn ngang. Ảnh reports/hero-clean-2700-desktop.png và hero-clean-2700-mobile.png. Chưa deploy EC2.
