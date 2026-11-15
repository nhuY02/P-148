# Sprint 02 — Demo 1

**2026-10-19 / US-006:** giữ ô chọn cấu hình một dòng, căn đều chiều cao với ô sạc, kiểm tra tên dài trên desktop/mobile.

**2026-10-19 / US-003:** đồng đều chiều cao thẻ xe trong phản hồi chat, giữ đủ nguồn và lý do, kiểm tra desktop/mobile.

**2026-10-16 / US-006:** so sánh năng lượng điện/xăng trong chat, chung calculator, memory đầu vào, nguồn/giả định và fallback khi lỗi kỹ thuật.

**2026-10-16 / TECH-004:** form + API admin tạo nhân viên và phân quyền trực tiếp; kiểm RBAC, duplicate, audit, mật khẩu, UI và build.

**2026-10-16 / TECH-003:** khách 30 phút, staff/admin 15 phút; kiểm tra hoạt động người dùng, nền, tab, mở lại trình duyệt và token đã hết hạn.

**2026-10-16 / TECH-002:** sửa xung đột phiên admin/nhân viên; kiểm tra đăng nhập/đăng xuất ba vai trò, tab mới và hết hạn theo hợp đồng phiên.

**Bổ sung 2026-10-16:** triển khai hai lựa chọn trả góp/đặt cọc từ chat theo US-007, US-008, US-010: prefill và tạo lead có xác nhận, kiểm backend/adapter/form/build. Không thay chính sách tín dụng.

**Đích:** hoàn thành các US P0 còn lại, rồi nghiệm thu luồng.

1. [US-003](../../tasks/US-003-recommendation.md) — đề xuất xe.
2. [US-004](../../tasks/US-004-battery-range.md) — giải thích pin/sạc/quãng đường.
3. [US-013](../../tasks/US-013-out-of-scope.md) — câu ngoài phạm vi.
4. [US-006](../../tasks/US-006-cost.md) — so sánh chi phí theo quãng đường và bối cảnh sạc, dùng giá điện khách nhập.
5. [US-015](../../tasks/US-015-estimate-warning.md) — cảnh báo ước tính.
6. [US-027](../../tasks/US-027-responsive.md) — web tiếng Việt, responsive và liên kết ngữ cảnh từ chat.

**Cổng cuối:** kiểm tra luồng đầu-cuối, lỗi/timeout, bàn phím, màn hình nhỏ và build. Kiểm tra cuộn khi chuyển route với header sticky và console không còn cảnh báo cuộn. Với `pnpm dev`, đo lần đầu và lần quay lại cùng route để phân biệt biên dịch với tải trang. Ghi rõ fixture/API thật; P1 chờ sau mốc này.


**2026-10-01:** US-001 bổ sung memory phía server theo yêu cầu sửa runtime. Kiểm tra adapter gửi ID/secret, reset hội thoại, typecheck và production build.

**2026-10-10 / US-002:** theo yêu cầu mới, tích hợp bộ ảnh 19 mẫu vào trang chủ/catalog/chi tiết. Nghiệm thu ánh xạ ảnh, thao tác ‹ ›/vuốt/bàn phím, typecheck và build; không mở rộng luồng Agent hoặc bản đồ.

**2026-10-10 / US-012:** theo yêu cầu tiếp theo sau catalog ảnh, triển khai Leaflet/OSM cho bốn showroom Huy Hiệu tại Hà Nội. GET stores + POST nearby, vị trí thiết bị/chọn điểm, chọn ghim/danh sách và Google Maps URL. Nghiệm thu typecheck/build, tool dataset và DOM tương tác đạt; xác nhận trên deployment thật chờ nhóm áp dụng. Không thay đổi luồng Agent.

**2026-10-10 / web điện thoại:** theo hai ảnh phản hồi, US-012 ưu tiên controls → map gọn → cửa hàng; map kéo theo chế độ chủ động, lỗi tile có retry ngoài canvas. US-027 chỉnh vùng chạm header/menu. Typecheck/build đạt; DOM/Leaflet kiểm tra tương tác ở breakpoint điện thoại và desktop; QA trực quan thiết bị thật còn cần nhóm xác nhận.

**2026-10-10 / sửa lỗi Maps thực tế (US-012):** endpoint ảnh cùng origin, định danh OSM/cache đúng header, lỗi có mã HTTP; định vị phân biệt HTTPS/API/policy/quyền trang/quyền hệ thống/unavailable/timeout, bỏ thông báo quyền cũ. Nghiệm thu HTTP PNG thật, test cache/validation/error và ma trận quyền, regression Leaflet, typecheck/build; không nhận GPS giả lập là GPS thật.

**2026-10-10 / nghiệm thu trực tiếp `/stores`:** DNS mạng hiện tại sinkhole OSMF về loopback và reset TLS Fastly; đổi upstream sang OSM.de không key, giữ attribution/header/cache/TLS và log cause gốc. Canvas Leaflet có clip/paint boundary, resize được gom theo frame rồi invalidate/refit. Browser thật đạt các viewport 360/390/430/844-landscape/1366, zoom/kéo/ghim/popup/chọn điểm/gần nhất/Google URL; test, typecheck và build đạt.

**2026-10-13:** sửa mapping cấu hình pin cho Grand Premia/Evo Lite; bỏ tìm tên và toolbar map; thêm link tìm trạm sạc/đổi pin; đổi nhãn hai nút ước tính. Browser thật và frontend test/typecheck/build đạt; không mở luồng Agent.

**2026-10-14 / UX-003:** thêm anchor hỗ trợ trên trang chủ với lựa chọn AI, nhân viên và tổng đài; footer hỗ trợ điều hướng trực tiếp tới `/#ho-tro`.

**2026-10-14 / UX-004:** thêm phân trang đánh số cho `/vehicles`, sáu xe mỗi trang, trạng thái trang/dải kết quả và reset trang khi đổi bộ lọc.

**2026-10-14 / UX-005:** thay dropdown native lọc mẫu bằng menu gọn cao tối đa 248px, cuộn nội bộ và thao tác bàn phím.

**2026-10-14 / UX-006:** thêm FAQ accordion năm chủ đề dưới khu vực hỗ trợ; footer mở anchor, không tuyên bố xếp hạng lượt hỏi vì chưa có telemetry.

**2026-10-14 / UX-007:** tạo trang điều khoản cho luồng tư vấn/tra cứu hiện có; ghi rõ yêu cầu liên hệ không phải giao dịch và đánh dấu dữ kiện đơn vị còn thiếu.

**2026-10-15 / UX-009:** ẩn nút cài đặt chưa có chức năng khỏi navigation dùng chung.

**2026-10-15 / UX-010:** chạy lại production build frontend và khởi động lại server cổng 3000 sau khi Next cũ phục vụ asset không đồng bộ; kiểm tra trực quan `/login` và `/register` ở 1280×720.

**2026-10-15 / UX-011:** tách trang lịch sử khỏi bố cục hồ sơ/tổng quan; xác minh route có tiêu đề và lịch sử, không còn sidebar/khối hồ sơ.

**2026-10-15 / UX-012:** giữ form liên hệ mua xe hoạt động sau khi gửi và cho phép tạo yêu cầu kế tiếp tại chỗ; xác minh trạng thái sau khi API lưu thành công.

**2026-10-16 / US-001, US-014:** bổ sung giữ phiên khi hết hạn mức, chuyển nhân viên có xác nhận và nguồn tư vấn. Hai task giữ riêng trong tasks/US-001-intake.md và tasks/US-014-grounded-numbers.md; adapter tests và typecheck đã đạt.


**2026-10-16 / sửa vòng lặp trả góp:** nghiệm thu chọn AI → thu thập từng bước → tóm tắt → xác nhận; fallback không lặp menu. Tự điền chuyển trong cùng tab và quay lại cùng conversation ID/bản nháp; kiểm tra desktop và mobile.


**2026-10-16 / nghiệm thu thẻ xe:** giữ thẻ ở lượt gợi ý/xem mẫu, không có thẻ ở trả góp, hỏi tiếp màu/pin hay xác nhận hồ sơ; câu trả lời mới hiện từ đầu.


**2026-10-16 / video hoàn thiện hồ sơ:** nghiệm thu nghề nghiệp → thu nhập → preview → xác nhận; không lặp [PHONE]/retry. Kiểm SSE CRLF/chunk/complete trước lỗi đóng luồng, không tự gửi lại tin nhắn.


**2026-10-16 / TECH-005:** tài khoản cá nhân nội bộ `/staff/account`, `/admin/account`, nhận diện người đăng nhập và đổi mật khẩu; tài khoản mới do admin cấp bắt buộc đổi mật khẩu lần đầu, backend chặn nghiệp vụ cho đến khi hoàn tất. Theo tasks/TECH-005-internal-profile.md.


**2026-10-16 / UX-013:** banner trang chủ tràn ngang theo ảnh tham chiếu: chữ/CTA trái, ảnh xe tự chuyển trên cùng nền xanh, bỏ thẻ trắng; giữ dữ liệu catalog, thêm tạm dừng và hỗ trợ giảm chuyển động. Theo task UX-013-hero-slider.md.


**2026-10-16 / TECH-006:** Theo dõi dùng thử trong admin: ghi danh tài khoản khách, số liệu hoạt động từ lúc ghi danh, mở trang/kết quả tách biệt, phản hồi có trạng thái. Không tự đặt KPI hay tự chọn UE; xem tasks/TECH-006-trial-monitoring.md.


**2026-10-16 / TECH-006 điều chỉnh:** khách mới đăng ký tự động có trong Theo dõi dùng thử và Nhật ký admin, cùng transaction tạo tài khoản. Bỏ bước/form nhập email; không tự ghi danh nhân viên/admin hoặc hồi tố tài khoản cũ.


**2026-10-16 / UX-014:** logo nội bộ điều hướng theo khu vực: admin → /admin, nhân viên/báo lỗi → /staff; nhãn truy cập đúng đích, giữ phiên vai trò độc lập. Theo tasks/UX-014-internal-logo-navigation.md.


**2026-10-16 / UX-013 căn chỉnh:** desktop giữ căn trái; ở breakpoint điện thoại <=640px, tiêu đề, mô tả, badge và nhóm nút căn giữa theo yêu cầu người dùng.


**2026-10-16 / UX-013 tương tác:** sửa hover/focus/active của link cửa hàng trên nền xanh (không hiện nền trắng làm mất chữ); tự chuyển mỗi 3,5 giây, hiệu ứng mờ nhanh hơn; bỏ nút Tạm dừng ở mép phải theo yêu cầu. Giữ dừng khi hover/focus, tab ẩn và giảm chuyển động.


**2026-10-16 / UX-015:** phần mẫu nổi bật chọn 6 mẫu Amio/Evo/Feliz II/Evo Grand/Viper/Kinet từ catalog; Coverflow tự chuyển 3,5 giây, mẫu giữa nổi rõ và hai bên nhỏ/mờ; điều khiển tay/vuốt/bàn phím và link xem toàn bộ xe. Đây là lựa chọn biên tập, không phải bán chạy. Theo tasks/UX-015-featured-coverflow.md.

## UX-016 — Nhãn tài khoản nội bộ

Header admin và nhân viên hiển thị một dòng “Tài khoản” thay tên và vai trò hai dòng; giữ liên kết đến trang tài khoản tương ứng và điều kiện đăng nhập.


**2026-10-17 / TECH-007:** khắc phục QA A-05/A-06: JWT thông báo chuyển từ query URL sang frame xác thực đầu; docs API chỉ development; security headers FE/BE, giữ geolocation. Hợp đồng và kiểm tra: frontend/tasks/TECH-007-production-security.md.


**2026-10-17 / TECH-008:** theo yêu cầu thêm cảnh báo Console một lần và CSP script nonce theo request, strict-dynamic, chặn inline handler; dev chỉ nới eval. HTML render động/no-store, giữ API/WS/map/geolocation. Xem tasks/TECH-008-script-security.md.


**2026-10-17 / TECH-009:** đăng nhập quay lại trang đích nội bộ hợp quyền, mặc định khách về trang chủ; giữ đích qua đăng ký, bản nháp form và guest chat, không tự gửi hồ sơ. Giữ bước đổi mật khẩu bắt buộc. Xem tasks/TECH-009-login-return.md.


**2026-10-17 / UX-013:** ẩn mũi tên/số thứ tự/chấm chọn chân banner theo ảnh người dùng; autoplay 2,7 giây, thu gọn padding dưới. Coverflow bên dưới giữ nguyên. Xem tasks/UX-013-hero-slider.md.


**2026-10-17 / UX-017:** đổi nhãn menu More thành Khác; giữ hành vi và liên kết. Xem tasks/UX-017-navigation-label.md.


**2026-10-17 / TECH-010:** tách endpoint đăng nhập customer/staff/admin; backend chặn sai vai trò trước cấp phiên, FE chỉ lưu đúng role. Giữ returnTo/đổi mật khẩu bắt buộc. Xem tasks/TECH-010-login-portals.md.


**2026-10-18 / UX-015:** bỏ dòng mô tả dưới mục Một số mẫu xe nổi bật ở trang chủ theo yêu cầu; giữ tiêu đề và link xem toàn bộ mẫu xe.

**2026-10-18 / UX-015:** căn phải liên kết Xem tất cả mẫu xe trong mục mẫu nổi bật trên cả desktop và điện thoại bằng margin-left tự động.

- TECH-011 (2026-10-19): bổ sung UI khóa đăng nhập tạm cho cả ba cổng theo phản hồi backend; kiểm tra bằng fixture, không khóa tài khoản thật.

- TECH-011 hoàn tất local: typecheck + 65 FE tests + 8 BE tests đạt, browser desktop/mobile cả ba cổng đạt qua fixture; chưa deploy EC2.

- TECH-012: bổ sung ràng buộc số và quan hệ với giá catalog; kiểm chứng trên dữ liệu thử riêng, chưa deploy EC2.

- TECH-012 hoàn tất local (2026-10-19): 171 BE tests, 69 FE tests, production build/typecheck và browser desktop/mobile đạt. Dữ liệu giả lập/database thử, không gửi hồ sơ thật; chưa deploy EC2.

- UX-018: rà câu chữ UI/bot theo yêu cầu người dùng; kiểm tra thông báo và câu trả lời, không thay nghiệp vụ.

- UX-018 hoàn tất local: đổi câu chữ UI/bot, kiểm chứng desktop/mobile và số liệu/nguồn giữ nguyên; chi tiết cùng lỗi kiểm thử ngân sách có sẵn tại docs/plain-language.md ở gốc. Chưa cập nhật EC2.

- BUG-009: ẩn kết quả khi thay đổi đầu vào/nhập sai, bỏ phản hồi cũ đến muộn; kiểm chứng component và browser desktop/mobile.

- BUG-009 hoàn tất local: kiểm đúng báo cáo và đảo thứ tự phản hồi tính toán trên desktop/mobile; 78 Node tests + typecheck đạt. Không gọi AI/ghi dữ liệu thật; chưa cập nhật EC2.

- TECH-013: tích hợp CAPTCHA ba cổng đăng nhập theo yêu cầu người dùng; giữ lockout, kiểm thử qua fixture, chưa kích hoạt thật khi chưa có cấu hình.

- TECH-013: hoàn tất tích hợp/kiểm thử, chưa kích hoạt CAPTCHA thật do thiếu cấu hình; giữ default false.


**2026-10-20 / TECH-006 — form góp ý rộng theo khung trang:** bỏ giới hạn 720px; form và ô nội dung dùng toàn bộ chiều rộng container, hai ô lựa chọn chia đều desktop và xếp dọc dưới 700px. Giữ hành vi gửi phản hồi.


**2026-10-20 / US-027 — C1 tải trang và điều hướng:** kiểm tra các trang công khai; xe không tồn tại phải có 404 rõ ràng và liên kết quay lại danh mục. Phân biệt API 404 với mất kết nối/lỗi máy chủ; không biến lỗi tạm thời thành xe không tồn tại. Kiểm tra HTTP, console và điều hướng local trước triển khai.


**2026-10-20 / TECH-014 — Theo dõi AI bằng Langfuse:** BE xuất quan sát lượt chat, gọi mô hình và công cụ; dữ liệu mặc định chỉ gồm thông tin vận hành, không gửi nội dung/định danh khách. Admin xem trạng thái cấu hình và tối đa 50 lượt gần đây trong 24 giờ, số liệu chỉ tính trên danh sách đang hiển thị; loading/empty/error và tải lại. Chưa có project/khóa: tích hợp trước, trạng thái chưa cấu hình; không giả lập số liệu thật.


**2026-10-20 / TECH-014:** theo yêu cầu người dùng, không hiện dòng “Đã kết nối Langfuse.” khi kết nối thành công; giữ trạng thái thiếu cấu hình/lỗi và danh sách dữ liệu.


**2026-10-20 / TECH-006 — căn đều điều khiển:** trạng thái phản hồi có cột rộng cố định trên desktop, nội dung dài tự xuống dòng; mobile xếp trạng thái dưới nội dung. Nút Xem hoạt động/Tạm dừng/Tiếp tục ghi nhận cùng chiều rộng, chiều cao và bố cục giữa các hàng; bảng nhỏ cuộn trong khung. Không đổi API hay xử lý trạng thái.


**2026-10-20 / TECH-004:** nút Kích hoạt và Vô hiệu hóa trong bảng tài khoản cùng kích thước, giữ nguyên thao tác/quyền.


**2026-10-20 / UX-019 — màu trạng thái báo lỗi:** ô chọn Mới xanh dương, Đang xử lý vàng cam, Đã xử lý xanh lá; nền nhạt/chữ đậm, luôn giữ nhãn. Áp dụng đồng nhất tab Báo lỗi và phản hồi dùng thử; không đổi API/trạng thái/kích thước điều khiển.


**2026-10-20 / TECH-014:** thu gọn các thẻ thống kê AI; ba ô đếm hẹp hơn ô thời gian/chi phí trên desktop. Nhãn chi phí ngắn, thông tin số lượt có chi phí chuyển xuống chú thích chung để giá trị các ô thẳng hàng; responsive tablet/mobile. Chỉ sửa local, không thao tác EC2.


**2026-10-20 / TECH-015 — Tổng quan nghiệp vụ:** ba biểu đồ từ dữ liệu hồ sơ thật: yêu cầu theo ngày (đặt cọc/trả góp/tư vấn), trạng thái hiện tại của hồ sơ tạo trong khoảng chọn, top 5 mẫu xe theo số hồ sơ. Bộ lọc 7/30 ngày hoặc khoảng tùy chọn tối đa 366 ngày, ngày theo giờ Việt Nam. Tổng số hồ sơ và khách gửi thay đổi theo bộ lọc; số tài khoản/nhân viên/admin và báo lỗi hiện tại được ghi rõ riêng, không hiểu là dữ liệu phát sinh trong khoảng. Không có chỉ số mua thành công/doanh thu vì chưa có luồng xác nhận bán xe; không gán duyệt/tiếp nhận thành bán thành công.
