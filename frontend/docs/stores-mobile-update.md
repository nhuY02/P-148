# Cửa hàng cho web điện thoại — 2026-10-10

## Phạm vi

Theo xác nhận của nhóm, khách truy cập bằng web trên điện thoại. Đợt này chỉnh trang `/stores` theo hai screenshot và vùng chạm header/menu dùng chung. Giữ bộ bốn cửa hàng và nguồn `data_v4`. Không tuyên bố đã nghiệm thu lại toàn bộ các trang khác.

## Các sửa đổi

- Controls có ô tìm kiếm và hai nút định vị/chọn điểm trước map trong DOM. CSS grid: trên desktop controls/results bên trái, map bên phải; ở ≤800px controls → map → results. Tiêu đề và mô tả ngắn hơn để vào thao tác sớm.
- Mobile input tìm kiếm 16px, cao 48px; hai action buttons ≥48px, title/gọi/chỉ đường/source/retry/header/menu ≥44px. Header gap 2px và chữ brand gọn dưới 360px. Không tự ẩn overflow để che lỗi bố cục.
- Map cao clamp(240px, 40svh, 320px), fallback 270px; attribution giữ thấy được. Thanh công cụ nằm ngoài canvas; zoom/marker vùng chạm 44px. Notice tile nằm dưới map, không che ghim.
- Trên điện thoại một ngón cuộn trang; bật Di chuyển bản đồ để kéo, Khóa di chuyển để trở lại. Pin và chọn điểm vẫn dùng được khi khóa. Khi bật chọn điểm, tạm khóa kéo để chạm chính xác. Desktop giữ kéo thông thường.
- Không tự bật popup khi chọn pin trên điện thoại; thông tin nằm ở danh sách. Nhấn title danh sách/chọn điểm sẽ đưa map vào viewport; reduced motion dùng auto. Resize/đổi chiều refit bounds cho toàn bộ ghim/origin.
- Thẻ cửa hàng có hai action links Gọi điện / Chỉ đường, phone hiển thị riêng, aria-label chỉ rõ cửa hàng; URL Google và tool gần nhất vẫn như trước.
- Tile failure được theo dõi theo tile đang hiển thị; nút Tải lại bản đồ dùng Leaflet redraw một lần theo yêu cầu người dùng, lỗi được xóa khi lần tải thành công. Không tự lặp/prefetch/chuyển provider.

## Kiểm chứng

`pnpm run typecheck` và `pnpm run build`: PASS, 18 routes.
DOM QA với React StrictMode và Leaflet thật: PASS thứ tự DOM, 4 pins, 8 links gọi/chỉ đường, search không dấu/empty, chọn list/pin, không popup phone, directions/origin, geolocation giả lập thành công/từ chối, chọn điểm, API lỗi/retry, stale response, tile error/retry/recovery, attribution, cleanup.
Giả lập viewport/matchMedia ở 320/360/375/390/416/430 và 1024: PASS chế độ kéo phù hợp mobile/desktop và resize. Đây là test hành vi DOM, không phải layout engine hoặc màn hình điện thoại thật.

Browser QA đã thử mở localhost:3000/stores nhưng môi trường browser trả ERR_CONNECTION_REFUSED; chưa kiểm tra pixel layout/screenshot bản sửa. Hai screenshot đầu vào cho thấy lỗi tải tiles trên máy nhóm, chưa có status cụ thể từ Network/Img để kết luận nguyên nhân. Đợt này cải thiện retry/trình bày lỗi; không tuyên bố kết nối tile server trên máy nhóm đã được sửa.

## Kiểm tra ở máy nhóm

Mở `/stores` ở 320/375/390/416/430px và trên điện thoại thật: controls phải trước map, không tràn ngang; input focus không tự zoom chữ; gọi/chỉ đường mở đúng app/tab; trang cuộn khi kéo một ngón trên map bị khóa; bật di chuyển thì kéo map được; chọn điểm/pin vẫn chính xác; xoay điện thoại giữ toàn bộ ghim trong khung khi refit; thông báo không che attribution. Nếu tiles vẫn trống, kiểm tra requests thuộc bộ lọc Img trong Network (không dùng Fetch/XHR vì tile là ảnh).
