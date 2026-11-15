# US-012 — tìm cửa hàng

- **Một việc:** tìm và chọn cửa hàng theo khu vực/vị trí, xem địa chỉ và liên hệ khi dữ liệu đã xác minh.
- **Phạm vi 2026-10-10:** chỉ bốn showroom Huy Hiệu tại Hà Nội: Ô Chợ Dừa, Đại La, Ngọc Hồi, Lai Xá. Không mở rộng luồng Agent.
- **Bố cục:** danh sách và bản đồ Leaflet/OpenStreetMap, responsive; luôn hiển thị toàn bộ ghim có tọa độ hợp lệ. Chọn danh sách/ghim đồng bộ; lọc tên/địa chỉ không dấu.
- **Ưu tiên web điện thoại:** từ 320–430px, thứ tự tìm kiếm/định vị → bản đồ gọn → danh sách; thao tác chính và gọi/chỉ đường cao tối thiểu 44px. Một ngón cuộn trang, bật di chuyển khi muốn kéo bản đồ; đổi chiều/màn hình phải cập nhật kích thước và khung ghim. Thông báo tiles nằm ngoài nền, có nút thử tải lại.
- **Nghiệm thu:** tải đủ bốn cửa hàng, có số điện thoại/lịch công bố/nguồn; dùng Geolocation khi người dùng bấm nút hoặc chọn điểm trên bản đồ. Gần nhất theo đường chim bay, không nhận là quãng đường đi xe. Google Maps chỉ đường bằng URL, không API key.
- **API:** `GET /api/v1/stores`; `POST /api/v1/tools/stores/nearby` với latitude/longitude/radius_km/limit. Xử lý từ chối vị trí, timeout, lỗi API/tiles và không kết quả; giữ danh sách khi tìm gần nhất lỗi.
- **Vận hành:** tiles dựa trên dữ liệu OSM có attribution, tải theo viewport, không tải trước/offline; dùng cho quy mô nhỏ, không cam kết SLA. HTTPS hoặc localhost cho định vị.

## Sửa lỗi nền và định vị — 2026-10-10

- Ảnh theo viewport đi qua endpoint cùng origin của Next, upstream cố định `tile.openstreetmap.de` do mạng triển khai sinkhole/reset `tile.openstreetmap.org`; định danh P148 Huy Hiệu, giữ Referer hợp lệ, cache theo header upstream, TLS verification và không tải sẵn tiles. Endpoint giữ status 403/429/5xx riêng, phân biệt network/timeout và log cause gốc.
- Canvas ngoài Leaflet phải là paint/clipping boundary để tile, marker và pane đang transform khi zoom không vẽ ra ngoài. Resize/đổi chiều gọi `invalidateSize` và refit ghim sau một animation frame; toolbar và danh sách vẫn cuộn bình thường.
- Kiểm tra HTTPS, API, Permissions Policy; chỉ xin vị trí sau click. Không suy luận code 1 là khách từ chối: đọc quyền thực tế nếu có, phân biệt quyền trang bị chặn, quyền đã granted nhưng hệ thống chặn, unavailable và timeout. Thay đổi quyền xóa thông báo cũ; callback cũ không ghi đè lựa chọn mới.
- Nghiệm thu: ảnh PNG Hà Nội thật qua HTTP endpoint + cache/validation/lỗi upstream; ma trận quyền và callback lỗi/success; regression Leaflet/StrictMode; typecheck/build. Không coi giả lập là GPS thật trên máy khách.

## Tinh gọn thao tác — 2026-10-13

- Bỏ tìm theo tên/địa chỉ, “Di chuyển bản đồ” và “Xem tất cả cửa hàng”; danh sách luôn hiện đủ bốn điểm, gần nhất đứng trước sau khi chọn vị trí.
- Thêm “Tìm trạm sạc gần bạn” và “Tìm trạm đổi pin gần bạn” qua Google Maps search URL, không API key; dùng điểm đã chọn nếu có.
- Trên mobile bản đồ không chiếm cử chỉ cuộn trang; desktop kéo bản đồ trực tiếp. Giới hạn hai download tile upstream đồng thời để tránh burst kết nối trên mạng triển khai.
