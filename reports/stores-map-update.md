# Bàn giao bản đồ cửa hàng — 2026-10-10

## Đã triển khai

- Trang `/stores` tải cả bốn showroom Huy Hiệu tại Hà Nội qua `GET /api/v1/stores`.
- Leaflet 1.9.4 + OpenStreetMap: bốn ghim đánh số cố định theo dataset; ghim và lựa chọn danh sách đồng bộ, popup tên/địa chỉ, zoom, xem tất cả. Map nạp client-only để không lỗi SSR/window.
- Tìm tên/địa chỉ có hoặc không dấu; bộ lọc chỉ ảnh hưởng danh sách, vẫn giữ bốn ghim.
- `Dùng vị trí của tôi` hỏi quyền khi bấm; không tự xin quyền khi tải trang. Có chọn điểm xuất phát trên map, xóa vị trí và tìm lại. Vị trí không lưu vào localStorage/database của tính năng này; gửi tọa độ tới tool backend để tính khoảng cách.
- `POST /api/v1/tools/stores/nearby`: sắp theo khoảng cách đường chim bay, đánh dấu gần nhất. Không giới hạn 100 km khiến người ở xa bị mất cả bốn cửa hàng. Frontend chỉ nhận kết quả nằm trong danh sách catalog đã tải.
- Nút chỉ đường mở `https://www.google.com/maps/dir/?api=1&destination=...`; gửi origin nếu đã chọn, nếu chưa Google Maps cho chọn điểm xuất phát. Không gọi API Google, không key/billing.
- Có phone link, giờ công bố, nguồn/ngày; không suy diễn mở cửa hiện tại. Lỗi API, từ chối vị trí, timeout hoặc tile lỗi có thông báo; không xóa danh sách khi tool lỗi. Request cũ không ghi đè kết quả mới/xóa vị trí.
- Sửa `store_locator.py`: `parents[3]` thành `parents[2]`, đọc đúng `data_v4/operational/dealer_locations.json` tại gốc project.

## Nguồn và dữ liệu

Địa chỉ/điện thoại/giờ theo https://xemaydienvinfast.vn/he-thong-cua-hang, đối chiếu 2026-10-10. Tọa độ từ các ghim Google Maps đã kiểm tra tên/địa chỉ/liên hệ, lưu `coordinate_source_url` theo từng điểm. Địa chỉ phường/xã giữ theo công bố hiện tại. Đây là snapshot có thể cập nhật trong JSON, không geocoding lúc chạy.

| Cửa hàng | Tọa độ (lat, lng) | Điện thoại | Giờ công bố |
| --- | --- | --- | --- |
| 85 Ô Chợ Dừa | 21.0199319, 105.8270167 | 070.345.8585 | 08:00–20:00 |
| 109 Đại La | 20.9960892, 105.8472751 | 038.315.6969 | 08:00–18:00 |
| 09 Ngọc Hồi | 20.9619, 105.84231 | 0383.008.558 | 08:00–18:00 |
| 281 Vạn Xuân, Lai Xá | 21.0636957, 105.718578 | 032.521.8789 | 08:00–18:00 |

## Chi phí

Leaflet miễn phí/mã nguồn mở; Maps URLs không cần Google API key. Không thêm dịch vụ/API trả phí vào project. OSM standard tile server không tính phí theo lượt trong cấu hình này, nhưng phục vụ best-effort, có giới hạn năng lực và chính sách sử dụng. Quy mô demo/nhóm nhỏ phù hợp; khi lưu lượng lớn cần chọn nhà cung cấp tiles phù hợp, không cam kết miễn phí vô hạn. Hạ tầng deploy hiện tại vẫn do nhóm chi trả như trước.

Giữ attribution OSM thấy được, tải trực tiếp HTTPS theo viewport, để trình duyệt cache theo server. Không prefetch/offline/tải hàng loạt. Nguồn: https://leafletjs.com/ ; https://operations.osmfoundation.org/policies/tiles/ ; https://developers.google.com/maps/documentation/urls/get-started .

## Kiểm chứng

- `pnpm run typecheck`: PASS.
- `pnpm run build`: PASS, 18 routes, `/stores` prerender được; Leaflet tải client-only. Cảnh báo nhiều lockfiles có sẵn ở root/frontend, không ảnh hưởng kết quả.
- `python -m unittest tests.test_tools.test_store_locator_dataset -v`: PASS (2 tests, bốn origin riêng trong subtests). Kiểm tra thực sự load file tại root, có đúng bốn điểm Hà Nội và mỗi origin tại showroom chọn chính showroom đó.
- DOM QA với jsdom, React StrictMode và Leaflet thật: PASS bốn ghim/danh sách, số pin, attribution; filter không dấu/empty; đồng bộ list/pin; link Google và origin; Geolocation giả lập thành công/từ chối; click map; lỗi nearby giữ danh sách; bỏ response cũ sau xóa vị trí; GET lỗi/retry; tile error và unmount cleanup. API danh sách fixture đọc dataset, kết quả nearby lấy từ tool Python thật. Không phải kiểm tra trực quan trình duyệt hoặc GPS thật.
- Chưa chạy toàn bộ backend/deploy của nhóm. ZIP gốc thiếu `src/services`; người dùng cho biết đã chạy lại backend nên gói này chỉ sửa tool/data, không chép đè các sửa chữa backend của nhóm. Thử pytest toàn bộ chưa thực hiện được (môi trường hiện tại thiếu pytest); regression được chạy bằng unittest, không import Agent.

## Kiểm tra sau khi áp dụng

Mở `/stores`: đủ bốn ghim và cửa hàng; chọn ghim/tiêu đề; tìm `dai la`; dùng vị trí hoặc chọn điểm; gần nhất xuất hiện cùng khoảng cách đường chim bay; bấm chỉ đường; kiểm tra mobile. Nếu GET stores vẫn trống, kiểm tra file `data_v4/operational/dealer_locations.json` tại root và container mount `/app/data_v4`. Nếu gần nhất lỗi, xác nhận `src/tools/store_locator.py` đã rebuild trong Docker. Định vị cần HTTPS hoặc localhost.

## Chỉnh theo xác nhận data_v4

Reader cửa hàng, tool và seed đọc `data_v4/operational/dealer_locations.json`. Compose mount `./data_v4:/app/data_v4:ro`. Dùng script `update_maps_data_v4.py` để sửa literal trong catalog/seed/compose của bản local, thay vì chép toàn bộ các file đó. Script kiểm tra trước khi ghi, giữ backup cho từng file đã sửa và có thể chạy lặp. Chỉ thay đường dẫn dữ liệu cửa hàng, không chuyển hàng loạt các endpoint dữ liệu khác.

Kiểm tra thêm: compile Python đạt; hai unittest tool/data đạt; tạm bỏ dataset ở `data/` rồi chạy reader catalog thực tế (trích hàm, không khởi động FastAPI/Agent) và tool đều trả bốn cửa hàng từ v4; ID hai kết quả khớp nhau. Script chạy hai lần, lần sau không đổi file. UI dùng API như cũ nên không đổi code UI hoặc cần build lại kiểm chứng chỉ vì đổi nguồn dataset.
