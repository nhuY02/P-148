# Backlog frontend

**2026-10-19 / US-006:** sửa cách hiển thị tên dài trong ô chọn cấu hình của công cụ chi phí; giữ nguyên dữ liệu và phép tính.

**2026-10-19 / US-003:** sửa chiều cao thẻ đề xuất xe và căn hàng nút chi tiết trong chat theo yêu cầu người dùng; thuộc phạm vi giao diện hiện có.

**2026-10-16 / US-006:** triển khai so sánh điện/xăng trong chat theo phạm vi chi phí năng lượng, giữ luồng so sánh các mẫu xe điện. [Task](../tasks/US-006-cost.md).

**2026-10-16 / TECH-004:** bổ sung tạo tài khoản nội bộ trực tiếp cho admin theo yêu cầu người dùng. [Task](../tasks/TECH-004-admin-create-account.md).

**2026-10-16 / TECH-003:** triển khai idle timeout theo thời gian người dùng đã chọn, gồm trạng thái server và đồng bộ frontend. [Task](../tasks/TECH-003-idle-timeout.md).

**2026-10-16 / TECH-002:** sửa quản lý phiên theo yêu cầu trực tiếp: độc lập vai trò, đồng bộ tab, logout server, hết hạn và lỗi mạng. [Task](../tasks/TECH-002-role-sessions.md).

**2026-10-16 / yêu cầu triển khai US-007, US-008, US-010:** nối hai lựa chọn chat → form có prefill / AI hỗ trợ lập đơn vào hệ thống leads hiện hành; xác nhận trước ghi, chống trùng và kiểm tra quyền. Phạm vi được người dùng chỉ định trực tiếp.

**Quy tắc:** mỗi dòng là một User Story, một file task. P0 phải nghiệm thu trước P1/P2. Mã US lấy từ Excel quản lý dự án; đây là backlog riêng của frontend, không thay file nhóm.

| Thứ tự | US | Mức | Nhiệm vụ | Phụ thuộc |
| --- | --- | --- | --- | --- |
| 1 | US-001 | P0 | [Hỏi nhu cầu qua chat](../tasks/US-001-intake.md) | Contract profile |
| 2 | US-002 | P0 | [Catalog có nguồn](../tasks/US-002-catalog-source.md) | Nguồn/schema catalog |
| 3 | US-014 | P0 | [Số liệu có căn cứ](../tasks/US-014-grounded-numbers.md) | US-002, quy tắc nguồn |
| 4 | US-003 | P0 | [Đề xuất xe](../tasks/US-003-recommendation.md) | US-001–002 |
| 5 | US-004 | P0 | [Giải thích pin/sạc/quãng đường](../tasks/US-004-battery-range.md) | US-002 |
| 6 | US-013 | P0 | [Câu ngoài phạm vi](../tasks/US-013-out-of-scope.md) | Contract phản hồi agent |
| 7 | US-006 | P0 | [So sánh chi phí](../tasks/US-006-cost.md) | Giả định và công thức |
| 8 | US-015 | P0 | [Cảnh báo ước tính](../tasks/US-015-estimate-warning.md) | US-004, US-006 |
| 9 | US-027 | P0 | [Web tiếng Việt, responsive](../tasks/US-027-responsive.md) | Các màn hình P0 |

**Cổng Demo 1:** chốt wireframe/contract trước khi code; sau 9 US, kiểm tra luồng từ đầu tới cuối, lỗi/timeout, màn hình nhỏ và build. Đây là bước nghiệm thu chung, không gộp vào một User Story.

**Bổ sung P0 từ Build phase:** US-006 chuyển bối cảnh sạc từ chat sang công cụ chi phí và cho khách chỉnh giá điện áp dụng, chưa tự gán biểu giá thiếu nguồn. US-027 thêm liên kết ngữ cảnh trong chat đến anchor có thật tại nhu cầu đã ghi, catalog, chi tiết xe và giả định chi phí.

**Cập nhật theo Build phase:** US-028 là bộ đánh giá tự động tối thiểu 50 câu (phối hợp AI/backend), không phải lối vào demo. Lối vào demo là UX-001 frontend. US-029 là Q&A chính sách/pin có nguồn; task frontend đang chờ tài liệu chính thức và contract citation.

**Trang nhân viên ưu tiên xem trước (dữ liệu giả):** [US-021 — một màn hình hàng đợi](../tasks/US-021-employee-screen.md), [US-026 — tóm tắt bàn giao](../tasks/US-026-handoff-summary.md), [US-009 — quyết định trả góp](../tasks/US-009-installment-review.md), [US-011 — xử lý cọc](../tasks/US-011-deposit-review.md). Bốn task độc lập cùng được thể hiện trên `/staff`; UI demo không nghiệm thu đăng nhập, phân quyền, đồng bộ hồ sơ hoặc lưu quyết định.

**Sau P0:** P1 = US-005, 007–012, 021, 026, 029; P2 = lịch sử, dashboard và cá nhân hóa sâu theo `specs/features.md`. Demo UI có thể chuẩn bị trước; nghiệm thu API và quyền cần backend/nguồn dữ liệu xác minh.

**Phạm vi được mở rộng theo yêu cầu mới:** đã có [spec](../specs/frontend-full-flow.md) và [kế hoạch luồng đầy đủ](frontend-full-flow.md) cho bản demo UI của US-005, 007, 008, 010, 012, 019, 020, 022 cùng các US nhân viên. Trạng thái P1/P2 ở trên vẫn là mốc nghiệm thu API/vận hành, không phải cấm dựng demo sớm.

**Bổ sung frontend theo phản hồi UI (không phải mã từ Excel):** [UX-001 — lối vào demo theo vai trò](../tasks/UX-001-demo-access.md). Tách `/staff` và responsive tiếp tục thuộc US-021 và US-027.

**Bổ sung theo yêu cầu cải thiện giao diện:** [UX-002 — visual refresh](../tasks/UX-002-visual-refresh.md), dùng token và pattern theo Tabler cho các trang hiện có; giữ nguyên contract và hành vi.

**Tích hợp kỹ thuật dùng chung:** [TECH-001 — backend và data package vào frontend](../tasks/TECH-001-backend-data-integration.md). API integration là đầu việc kỹ thuật xuyên nhiều US, không thay đổi mã US từ workbook.


**2026-10-01 / US-001:** tích hợp conversation_id và session token vào adapter chat; giữ API JSON và UI hiện có, xóa phiên khi bắt đầu lại.

**2026-10-10 / US-002:** bổ sung ảnh thật cho 19 mẫu xe (195 WebP), gallery dùng chung với vuốt ngang và nút ‹ ›. Chỉ frontend; tìm cửa hàng/Maps theo đợt sau.

**2026-10-10 / US-012:** theo yêu cầu tiếp theo sau catalog ảnh, triển khai Leaflet/OSM cho bốn showroom Huy Hiệu tại Hà Nội. GET stores + POST nearby, vị trí thiết bị/chọn điểm, chọn ghim/danh sách và Google Maps URL. Nghiệm thu typecheck/build, tool dataset và DOM tương tác đạt; xác nhận trên deployment thật chờ nhóm áp dụng. Không thay đổi luồng Agent.

**2026-10-10 / web điện thoại:** theo hai ảnh phản hồi, US-012 ưu tiên controls → map gọn → cửa hàng; map kéo theo chế độ chủ động, lỗi tile có retry ngoài canvas. US-027 chỉnh vùng chạm header/menu. Typecheck/build đạt; DOM/Leaflet kiểm tra tương tác ở breakpoint điện thoại và desktop; QA trực quan thiết bị thật còn cần nhóm xác nhận.

**2026-10-10 / sửa lỗi Maps thực tế (US-012):** endpoint ảnh cùng origin, định danh OSM/cache đúng header, lỗi có mã HTTP; định vị phân biệt HTTPS/API/policy/quyền trang/quyền hệ thống/unavailable/timeout, bỏ thông báo quyền cũ. Nghiệm thu HTTP PNG thật, test cache/validation/error và ma trận quyền, regression Leaflet, typecheck/build; không nhận GPS giả lập là GPS thật.

**2026-10-10 / nghiệm thu lại US-012 trên máy đích:** xác nhận DNS/router sinkhole OSMF về loopback và reset TLS Fastly; chuyển endpoint sang tile cộng đồng OSM.de không key, giữ attribution/header/cache/TLS. Thêm clipping/paint boundary cho Leaflet và resize theo animation frame. Browser thật đạt 360/390/430, landscape 844×390, laptop 1366; zoom/kéo/chọn điểm/gần nhất/Google URL đạt. Không mở luồng Agent.

**2026-10-13 / US-002, US-006, US-012:** đồng bộ range/kWh/số pin theo cấu hình có dữ liệu cho Grand Premia và Evo Lite; tinh gọn locator, thêm tìm trạm sạc/đổi pin Google Maps; đổi nhãn hai nút ước tính. Không thay luồng Agent.

**2026-10-14 / UX-003:** bổ sung khu vực hỗ trợ có AI, nhân viên và tổng đài; liên kết footer đến anchor trang chủ.

**2026-10-14 / UX-004:** phân trang catalog, tối đa sáu thẻ xe mỗi trang; bộ lọc tìm kiếm áp dụng trên toàn bộ xe.

**2026-10-14 / UX-005:** giới hạn chiều cao menu lọc mẫu và cho cuộn bên trong; giữ truy cập bàn phím.

**2026-10-14 / UX-006:** thêm FAQ accordion dưới khu vực hỗ trợ và anchor từ footer; chọn chủ đề từ registry FAQ vì chưa có số liệu hỏi thực tế.

**2026-10-14 / UX-007:** tạo trang `/terms` và liên kết footer; nội dung theo khả năng sản phẩm hiện có, chờ thông tin pháp nhân và rà soát pháp lý trước công khai chính thức.

**2026-10-15 / UX-009:** ẩn nút cài đặt chưa có chức năng khỏi navigation dùng chung.

**2026-10-15 / UX-010:** khôi phục build frontend cho `/login` và `/register` theo thiết kế auth độc lập đã chốt; xác minh hai trang từ production server tại cổng 3000. [Task](../tasks/UX-010-auth-page-restore.md)

**2026-10-15 / UX-011:** tách `/history` khỏi khung hồ sơ tài khoản; route chỉ tập trung vào tiêu đề và danh sách yêu cầu đã gửi, vẫn đọc leads qua backend. [Task](../tasks/UX-011-history-page.md)

**2026-10-15 / UX-012:** sau khi gửi yêu cầu tư vấn mua xe thành công, giữ form và cho phép gửi yêu cầu tiếp theo ngay tại trang; không cần điều hướng ra ngoài rồi quay lại. [Task](../tasks/UX-012-repeat-purchase-request.md)

**2026-10-16 / US-001, US-014:** tích hợp thông báo hạn mức theo khách hàng/cửa sổ thời gian, giữ conversation_id và nút yêu cầu nhân viên hiện có; bỏ lọc dòng chứa VND/km/URL và hiển thị nguồn HTTP(S) backend. Kiểm adapter, typecheck và production build đạt.


**2026-10-16 / sửa luồng web theo hai video:** US-007/008: AI giữ chế độ hỗ trợ, fallback hỏi trường thiếu; tự điền cùng tab và khôi phục hội thoại. US-010 dùng chung điều hướng/giữ phiên. Kiểm tra regression bộ kiểm chứng, trạng thái phiên và trình duyệt.


**2026-10-16 / US-003, US-001:** giảm thẻ xe không cần thiết; tách dữ liệu tra cứu và chỉ định hiển thị. Cuộn tới đầu câu trả lời để không phải kéo lên đọc.


**2026-10-16 / US-008, US-001:** sửa hoàn thiện hồ sơ sau thu nhập, giữ điện thoại nghiệp vụ, preview server và nhận kết quả SSE; kiểm hồi quy dữ liệu nguồn và xác nhận riêng.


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

- TECH-011 (2026-10-19): đang triển khai UI khóa đăng nhập theo tài khoản, đếm ngược và hỗ trợ đổi email. Xem tasks/TECH-011-login-lockout-ui.md.

- TECH-011 hoàn tất local (2026-10-19): UI khóa tạm/đếm ngược, đổi email, tự mở đúng hạn; typecheck, 65 FE tests, 8 BE tests và 6 browser scenarios + đăng ký đạt. Chưa deploy EC2.

- TECH-012 (2026-10-19): triển khai giới hạn chung cho Chi phí, cọc/trả góp, gợi ý/so sánh và chatbot. Xem tasks/TECH-012-input-bounds.md.

- TECH-012 hoàn tất local: giới hạn chung FE/BE/AI, đối chiếu tiền cọc/trả trước, kỳ hạn 6–60, so sánh có trần; 171 BE/69 FE tests + typecheck/build + browser desktop/mobile đạt. Xem tasks/TECH-012-input-bounds.md; chưa deploy EC2.

- UX-018 (2026-10-19): thay thuật ngữ nội bộ trên UI và lời bot bằng tiếng Việt dễ hiểu, giữ đơn vị xe và nguồn xác minh; xem tasks/UX-018-plain-language.md.

- UX-018 hoàn tất local: UI/bot dùng lời dễ hiểu, nhãn nguồn/phiên bản pin/giả định được diễn giải; 72 FE tests, 276 BE tests, build và browser desktop/mobile đạt. Một lỗi workflow ngân sách có sẵn được ghi riêng trong docs/plain-language.md; chưa cập nhật EC2.

- BUG-009 (2026-10-19): sửa kết quả cũ và phản hồi tính toán đến muộn ở Chi phí. Xem tasks/BUG-009-cost-stale-results.md.

- BUG-009 hoàn tất local: 78 Node tests/typecheck, Chromium desktop/mobile đạt; kết quả cũ được ẩn khi đổi bất kỳ đầu vào/nhập sai, phản hồi cũ bị bỏ qua. Xem tasks/BUG-009-cost-stale-results.md. Chưa cập nhật EC2.

- TECH-013 (2026-10-19): CAPTCHA đăng nhập có điều kiện, xác minh backend và ràng buộc ngữ cảnh; đang triển khai, chờ cấu hình Turnstile thật. Xem tasks/TECH-013-login-captcha.md.

- TECH-013 đã tích hợp và kiểm chứng qua fixture; chờ site key/secret/hostname thật để kích hoạt. 81 FE tests, build/typecheck, 6 browser scenarios đạt; xem task và docs/login-captcha.md.


**2026-10-20 / TECH-006 — form góp ý rộng theo khung trang:** bỏ giới hạn 720px; form và ô nội dung dùng toàn bộ chiều rộng container, hai ô lựa chọn chia đều desktop và xếp dọc dưới 700px. Giữ hành vi gửi phản hồi.


**2026-10-20 / US-027 — C1 tải trang và điều hướng:** kiểm tra các trang công khai; xe không tồn tại phải có 404 rõ ràng và liên kết quay lại danh mục. Phân biệt API 404 với mất kết nối/lỗi máy chủ; không biến lỗi tạm thời thành xe không tồn tại. Kiểm tra HTTP, console và điều hướng local trước triển khai.


**2026-10-20 / TECH-014 — Theo dõi AI bằng Langfuse:** BE xuất quan sát lượt chat, gọi mô hình và công cụ; dữ liệu mặc định chỉ gồm thông tin vận hành, không gửi nội dung/định danh khách. Admin xem trạng thái cấu hình và tối đa 50 lượt gần đây trong 24 giờ, số liệu chỉ tính trên danh sách đang hiển thị; loading/empty/error và tải lại. Chưa có project/khóa: tích hợp trước, trạng thái chưa cấu hình; không giả lập số liệu thật.


**2026-10-20 / TECH-014:** theo yêu cầu người dùng, không hiện dòng “Đã kết nối Langfuse.” khi kết nối thành công; giữ trạng thái thiếu cấu hình/lỗi và danh sách dữ liệu.


**2026-10-20 / TECH-006 — căn đều điều khiển:** trạng thái phản hồi có cột rộng cố định trên desktop, nội dung dài tự xuống dòng; mobile xếp trạng thái dưới nội dung. Nút Xem hoạt động/Tạm dừng/Tiếp tục ghi nhận cùng chiều rộng, chiều cao và bố cục giữa các hàng; bảng nhỏ cuộn trong khung. Không đổi API hay xử lý trạng thái.


**2026-10-20 / TECH-004:** nút Kích hoạt và Vô hiệu hóa trong bảng tài khoản cùng kích thước, giữ nguyên thao tác/quyền.


**2026-10-20 / UX-019 — màu trạng thái báo lỗi:** ô chọn Mới xanh dương, Đang xử lý vàng cam, Đã xử lý xanh lá; nền nhạt/chữ đậm, luôn giữ nhãn. Áp dụng đồng nhất tab Báo lỗi và phản hồi dùng thử; không đổi API/trạng thái/kích thước điều khiển.


**2026-10-20 / TECH-014:** thu gọn các thẻ thống kê AI; ba ô đếm hẹp hơn ô thời gian/chi phí trên desktop. Nhãn chi phí ngắn, thông tin số lượt có chi phí chuyển xuống chú thích chung để giá trị các ô thẳng hàng; responsive tablet/mobile. Chỉ sửa local, không thao tác EC2.


**2026-10-20 / TECH-015 — Tổng quan nghiệp vụ:** ba biểu đồ từ dữ liệu hồ sơ thật: yêu cầu theo ngày (đặt cọc/trả góp/tư vấn), trạng thái hiện tại của hồ sơ tạo trong khoảng chọn, top 5 mẫu xe theo số hồ sơ. Bộ lọc 7/30 ngày hoặc khoảng tùy chọn tối đa 366 ngày, ngày theo giờ Việt Nam. Tổng số hồ sơ và khách gửi thay đổi theo bộ lọc; số tài khoản/nhân viên/admin và báo lỗi hiện tại được ghi rõ riêng, không hiểu là dữ liệu phát sinh trong khoảng. Không có chỉ số mua thành công/doanh thu vì chưa có luồng xác nhận bán xe; không gán duyệt/tiếp nhận thành bán thành công.
