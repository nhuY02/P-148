# US-002 — catalog có nguồn

- **Mục tiêu:** khách tra thông số theo mẫu và phiên bản.
- **Việc frontend:** hiện danh sách xếp theo tên mẫu, tìm tên/phiên bản và lọc theo mẫu (không theo cách dùng); hiện giá, pin, sạc, quãng đường cùng nguồn và ngày cập nhật; dữ liệu chưa xác nhận có nhãn minh họa; chi tiết xe chỉ hiện link tới đúng trang sản phẩm VinFast khi bản ghi có URL chính thức đã xác minh.
- **Nghiệm thu:** lọc mẫu xe và tìm tên hoạt động cùng nhau; danh sách tên mẫu theo thứ tự A–Z; không hiển thị số liệu thiếu nguồn/nhãn; có trạng thái tải, rỗng, lỗi và thử lại khi thật sự cần tải; dữ liệu demo có sẵn không thêm thời gian chờ giả; không gán link sản phẩm thật cho mẫu Xe X giả hoặc tự suy URL từ tên.
- **Bố cục:** dùng ảnh sản phẩm do nhóm cung cấp riêng cho từng mẫu xe; tên/phiên bản, giá catalog và thông số chính phải quét nhanh được trên desktop/mobile; giữ nguồn và ngày cập nhật cạnh thẻ.
- **Chi tiết xe:** mở trang riêng `/vehicles/[id]` từ catalog hoặc gợi ý chat; ảnh xe chiếm phần lớn hero nền sáng như trang sản phẩm VinFast, tên mẫu/tagline phía dưới, ba thông số chính, bảng chi tiết, nguồn/ngày cập nhật và CTA cọc/trả góp có sẵn mẫu xe. Không dùng lớp phủ trong thẻ. URL không tồn tại trả 404.
- **Phụ thuộc:** schema catalog và nguồn dữ liệu được team chốt.

## Bổ sung ảnh sản phẩm — 2026-10-10

- Nguồn: 195 ảnh WebP trong `image_motorbike.zip` do nhóm cung cấp; nhóm xác nhận lấy từ https://xemaydienvinfast.vn/san-pham.
- Ánh xạ chính xác 19 `vehicle_id` qua `src/lib/vehicle-images.ts`; ảnh phục vụ từ `public/images/motorbikes/`, không phụ thuộc backend hay tải ảnh từ website nguồn lúc chạy.
- Dùng chung `VehicleVisual` trên thẻ xe, chi tiết và trang chủ; không đặt nút chuyển ảnh bên trong link mở chi tiết.
- Nghiệm thu: ‹ › chuyển ảnh và quay vòng đầu/cuối; vuốt ngang trên điện thoại/kéo ngang bằng chuột; phím ← → khi focus bộ ảnh; số thứ tự; cuộn dọc vẫn được; không đổi mẫu xe ở carousel ngoài khi vuốt ảnh.
- Ảnh dùng `object-fit: contain`; mỗi mẫu mở bằng ảnh toàn xe; fallback khi chưa có ảnh/lỗi ảnh; không tự động chuyển ảnh.
- Phạm vi: chỉ frontend và ảnh; Agent, API tìm cửa hàng, Google Maps để sau.

## Đồng bộ cấu hình pin — 2026-10-13

- Nếu cấu hình thương mại mặc định chưa có bản ghi range, chọn cấu hình có range đã công bố và lấy đồng bộ range, tổng kWh, số pin từ chính cấu hình đó.
- Giữ `sales.included_battery_count` riêng để không hiểu nhầm cấu hình thông số là số pin đã bao gồm trong giá.
- Grand Premia: 262 km / 4,8 kWh / 2 pin; Evo Lite: 165 km / 3,0 kWh / 2 pin.
