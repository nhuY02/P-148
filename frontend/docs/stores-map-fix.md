# Sửa nền bản đồ và định vị — 2026-10-10

## Lỗi xác nhận trên máy đích

- Resolver mặc định qua router `192.168.1.1` (và DNS ISP `210.245.1.253/.254`) trả cả `tile.openstreetmap.org` lẫn subdomain về `127.0.0.1`/`::1` dù file hosts không có mục OSM.
- Node 24 fetch trực tiếp báo `TypeError: fetch failed`, cause `connect ECONNREFUSED 127.0.0.1:443`; endpoint Next vì vậy trả 504 `tile_network`. DNS 1.1.1.1/8.8.8.8 trả bốn IP Fastly thật nhưng bắt tay TLS trực tiếp bị `ECONNRESET`, nên chỉ ép DNS khác không giải quyết được đường mạng này.
- `https://tile.openstreetmap.de/...` trên cùng máy trả HTTP 200, `image/png` hợp lệ. Đây là upstream cộng đồng OSM không cần API key; không tắt kiểm tra chứng chỉ TLS.

Code cũ gán mọi Geolocation error code 1 thành “Bạn chưa cấp quyền vị trí”. Đây là cách suy luận sai: code này cũng được trả khi hệ điều hành chặn quyền dù quyền trang đã granted, hoặc Permissions Policy chặn tính năng. Code cũ không đọc trạng thái quyền và không xóa thông báo khi quyền thay đổi.

Ảnh đầu vào cho thấy các ghim hiện nhưng nền trống. Không có status request trên máy nhóm nên chưa xác nhận nguyên nhân mạng cụ thể. Tải ảnh OSM Hà Nội bằng định danh ứng dụng thật thành công; không coi kết quả đó là chứng minh mạng trên máy nhóm hoạt động. Nút retry ở gói trước chỉ thử tải lại, chưa giải quyết đường tải.

## Thay đổi

- Leaflet dùng `/map-tiles/{z}/{x}/{y}` cùng origin của frontend. Next server tải PNG từ duy nhất `https://tile.openstreetmap.de`, User-Agent ổn định `P148-HuyHieuMaps/1.0` kèm URL dự án; giữ Referer hợp lệ và bỏ query/hash. Không giả browser UA, tải sẵn hoặc đóng gói tiles. Attribution OSM còn trên bản đồ.
- Cache RAM tối đa 128 tiles mỗi process; request cùng tile đang tải được gộp. TTL theo Cache-Control trừ Age, Expires hoặc fallback 7 ngày; tile hết hạn dùng ETag/Last-Modified để revalidate. Browser nhận thời gian cache còn lại. Không cache lỗi, không gửi Cache-Control/Pragma no-cache upstream. Cache RAM mất khi restart nhưng browser còn cache theo header.
- Endpoint validate z/x/y, max zoom 19, content-type/chữ ký PNG, timeout 12 giây. Trả HTTP/error code phân biệt 403/429/5xx/network/timeout/invalid image; server log `name`, `message`, `code`, `errno`, `syscall`, `address`, `port` và cause lồng nhau. Trình duyệt kiểm tra một tile lỗi mỗi chu kỳ tải để hiện nguyên nhân hữu ích; abort khi unmount, không để chẩn đoán cũ ghi đè chu kỳ mới.
- Canvas ngoài Leaflet có `overflow: hidden`, `contain: paint`, `isolation: isolate`; map cũng clip và tạo stacking context. Tile/marker đang transform khi zoom vẫn bị giới hạn trong canvas. ResizeObserver/window resize được gom theo animation frame trước `invalidateSize` và refit.
- Endpoint ở `/map-tiles` thay vì `/api` để không đụng reverse proxy thường dành `/api` cho backend. Khi deploy, đường `/map-tiles/*` phải đến Next frontend; không cần sửa backend/API/data_v4.
- Chỉ gọi Geolocation khi bấm nút. Kiểm tra secure context, API support và Permissions Policy riêng. Error code 1 đọc PermissionStatus nếu hỗ trợ: granted hiển thị vấn đề truy cập từ hệ thống/trình duyệt; denied nói quyền trang đang bị chặn; unknown/prompt không khẳng định khách từ chối. Code 2/3 có hướng dẫn khác nhau. Timeout lấy vị trí 15 giây, cache vị trí tối đa 60 giây.
- Theo dõi permission change để xóa thông báo cũ; thành công/chọn điểm/xóa vị trí cũng xóa lỗi. Callback cũ không ghi đè lần chọn mới. Console log code/permission/message phục vụ debug; không log hoặc lưu tọa độ.

## Kiểm chứng

- `pnpm run test:stores`: 8 nhóm test PASS. Bao gồm HTTP transport thật vào server test để xác nhận không gửi cache bypass headers; cache/coalescing/304; validate input; 403/429/500/timeout/network/invalid image; log cause gốc; ma trận granted/denied/prompt/unsupported và Permissions Policy.
- Production `pnpm run build`: PASS, 18 routes, có route động `/map-tiles/[z]/[x]/[y]`. TypeScript check PASS.
- Next HTTP đang chạy: `/map-tiles/12/3251/1798` với Referer hợp lệ trả HTTP 200, `image/png`, 24.531 bytes, chữ ký PNG, cache public và ETag hợp lệ.
- DOM React StrictMode và Leaflet thật PASS: 4 ghim/cửa hàng, filter/chọn điểm/list, Google chỉ đường, panning mobile/desktop, API retry/stale, tile error HTTP403/retry/recovery, cleanup. Mock định vị kiểm tra granted vẫn code1, denied, prompt, code2/code3, đổi quyền xóa lỗi, policy chặn, insecure context và callback cũ bị bỏ qua. DOM không tự gọi Geolocation khi mở trang.
- Browser thật trên máy đích đã thấy nền bản đồ; zoom +/− nhiều lần, kéo chuột, chọn ghim/popup, chọn điểm, gần nhất và Google URL có origin đều đạt. Viewport 360, 390, 430, landscape 844×390 và laptop 1366×768 không có cuộn ngang/nền trắng/lệch ghim; attribution còn hiển thị. Đây là viewport emulation, chưa phải thiết bị vật lý; không xin GPS thật.

## Áp dụng

Gói vá chỉ chứa frontend, đặt đè đúng thư mục `frontend` trong P-148 hiện tại; giữ các bản backend đã sửa và toàn bộ data_v4/ảnh. Không có dependency mới, không cần xóa node_modules hoặc sửa .env. Dừng frontend đang chạy rồi khởi động lại. `run.ps1` hiện tại vẫn dùng được, hoặc chạy riêng trong frontend: `npm run dev -- --port 3000`.

Sau restart mở `/stores`. Trong DevTools Network, ảnh sẽ thuộc đường `/map-tiles/...` trên cùng domain. Nếu còn lỗi, status và JSON của request này cùng console `[store-map]` chỉ ra lỗi thực tế. Không sửa tay browser thành cho phép định vị nếu máy/OS đang chặn; đọc thông báo tương ứng và bật dịch vụ Vị trí khi cần.

## File code thay đổi

- `src/features/stores/StoreMap.tsx`
- `src/features/stores/StoresView.tsx`
- `src/features/stores/browser-location.ts` (mới)
- `src/lib/map-tiles.ts` (mới)
- `src/app/map-tiles/[z]/[x]/[y]/route.ts` (mới)
- `tests/store-map.test.cjs` (mới)
- `package.json` (chỉ thêm script test, không đổi dependency)

Tài liệu cập nhật: `WORK_STATUS.md`, `specs/features.md`, `tasks/US-012-stores.md`, `planning/backlog.md`, `planning/sprints/sprint-02.md` và báo cáo này.

Tham chiếu: https://operations.osmfoundation.org/policies/tiles/ ; https://www.openstreetmap.org/copyright ; https://tile.openstreetmap.de/ ; https://www.w3.org/TR/2024/REC-geolocation-20240613/ (Browser permission VS OS permission). Tile server cộng đồng không đảm bảo SLA; server frontend vẫn cần truy cập HTTPS ra ngoài.
