## Đã triển khai thống kê lên EC2 (2026-10-20)

- Theo yêu cầu trực tiếp của người dùng, triển khai đúng 5 file có sẵn: admin_routes.py, business_analytics.py, AdminView.tsx, BusinessOverview.tsx, globals.css. Diff với server chỉ thuộc TECH-015; không sửa thêm source, không chép .env/DB/dependency local. Bản sao trước triển khai: /home/ubuntu/deploy-backups/business-overview-20261020-052157, gồm source và frontend/.next.
- Restart backend; build frontend đạt và restart xex-frontend. Startup container hiện tự npm install/build/start nên có khoảng 502 trong khi build lần hai, sau đó /admin trả 200, health 200. Cảnh báo sẵn có về pnpm/patch SWC lockfile không ngăn build, chưa sửa cấu hình đó.
- Kiểm chứng: SHA256 5 file server khớp local. Route trong container với PostgreSQL production, chỉ đọc và override quyền ở tiến trình kiểm tra riêng: days=7, days=30 và khoảng ngày tùy chọn đều 200, số dòng ngày/tổng khớp; API HTTPS không đăng nhập trả 401. Chromium fixture trên frontend production desktop1366/mobile390 kiểm biểu đồ/bộ lọc/bàn phím/retry/phản hồi muộn đạt, không gọi API ghi thật. Ảnh reports/business-overview-production-{1366,390}.png. Chưa đăng nhập bằng tài khoản thật của người dùng.
- Hoàn tất triển khai; chị tải lại Admin → Tổng quan để sử dụng.

## Sửa API bộ lọc thống kê trả 422 (2026-10-20)

- Lỗi thực tế sau khi kết nối được: query days=7 và days=30 là chuỗi HTTP nhưng khai báo Literal[7, 30] không ép kiểu nên bị từ chối. Kiểm thử trước đây thiếu query preset tường minh, còn UI fixture không xác nhận validation backend.
- Đã tái hiện hai ca thất bại, sửa API nhận Literal["7", "30"] rồi chuyển int cho aggregate. 19 kiểm tra thống kê đạt, external_provider_attempts=0. Kiểm route thực trong container với PostgreSQL local (chỉ override dependency quyền trong tiến trình kiểm tra, không thay runtime auth) trả 200 cho cả hai query, đủ 7/30 dòng ngày, 52 hồ sơ; health 200 sau restart local. Không sửa frontend hay EC2.

## Khôi phục kết nối admin local (2026-10-20)

- Người dùng báo “Chưa tải được tài khoản”. Backend khỏe ở localhost:8001 và CORS localhost:3000 hợp lệ, nhưng JavaScript frontend đang phục vụ chứa API localhost:8000 dù .env.local ghi 8001. Xác định bằng đọc URL API trong chunk app/layout.js và app/admin/page.js, không lấy token người dùng.
- Đã dừng đúng tiến trình Next local cũ, chạy lại frontend với NEXT_PUBLIC_API_BASE_URL=http://localhost:8001. Xác nhận cả hai chunk đã dùng 8001, backend /health 200. Không sửa code hay khóa, không thao tác EC2. Người dùng cần tải lại trang để nạp JavaScript mới; chưa xác nhận phiên đăng nhập của trình duyệt người dùng sau restart.

## Biểu đồ tổng quan yêu cầu mua xe (2026-10-20)

- Mục tiêu TECH-015 đã hoàn tất local: ba biểu đồ yêu cầu theo ngày, trạng thái hiện tại của hồ sơ và top 5 mẫu xe; lọc 7/30 ngày hoặc khoảng tùy chọn tối đa 366 ngày theo giờ Việt Nam. Không tính duyệt hồ sơ thành bán xe thành công.
- Đã tích hợp: API GET chỉ admin, tổng hợp SQL trên hồ sơ hiện có; SVG/HTML có nhãn và bảng số liệu dùng bàn phím, loading/trống/lỗi/thử lại và chống phản hồi muộn. Tách tổng hệ thống hiện tại khỏi số liệu theo khoảng ngày. Không thêm dependency/migration hay tạo hồ sơ thật.
- Kiểm chứng: 46 ca backend liên quan đạt (17 ca mới), external_provider_attempts=0; typecheck/build frontend đạt. Chromium fixture context riêng desktop 1366/mobile 390 kiểm bộ lọc/ngày sai/retry/phản hồi muộn/bàn phím, không tràn ngang/pageerror. Đã xem ảnh reports/business-overview-{1366,390}.png. Đọc PostgreSQL local: 52 hồ sơ/11 khách trong 7 ngày, gồm 19 đặt cọc/8 trả góp/25 tư vấn; tổng ngày khớp.
- File chính: app/services/business_analytics.py, app/api/admin_routes.py, tests/test_business_overview.py, tests/conftest.py; BusinessOverview.tsx, AdminView.tsx, globals.css; spec/backlog/sprint/task TECH-015; docs/business-overview.md.
- Backend local đã nạp route mới; dùng cổng 8001 qua biến môi trường lệnh khi recreate để khớp frontend. Không sửa khóa/.env. Không có kiểm thử đang chạy sau hoàn tất; chưa triển khai EC2. Bước tiếp theo: chị kiểm tra Admin → Tổng quan trên local. Thống kê bán xe thành công cần yêu cầu riêng về quy trình xác nhận giao dịch.

## Thu gọn thẻ thống kê AI (2026-10-20)

- TECH-014: ba ô đếm gọn hơn ô thời gian/chi phí; nhãn Lượt hiển thị và Chi phí ước tính ngắn, số lượt có chi phí chuyển xuống chú thích. Padding/font theo phạm vi AiMonitor, responsive tablet 2 cột/mobile 1 cột. Không đổi số liệu, xử lý/API hay cấu hình.
- Typecheck đạt; Chromium fixture desktop 1366/mobile 390 kiểm các trạng thái cấu hình/trống/có dữ liệu/lỗi, không tràn ngang/pageerror; ảnh reports/langfuse-admin-{1366,390}.png. Frontend local đã mở lại cổng 3000 để kiểm tra. Không thao tác/deploy EC2.

## Màu trạng thái báo lỗi (2026-10-20)

- UX-019: ô chọn Mới xanh dương, Đang xử lý vàng cam, Đã xử lý xanh lá; giữ chữ và kích thước, option danh sách nền trung tính. Áp dụng AdminView và TrialMonitor, dùng token màu tại :root.
- Typecheck đạt. Chromium fixture 1366/390 kiểm đủ ba màu, chiều cao đồng đều, không tràn ngang; đổi trạng thái qua API mock cập nhật đúng màu sau phản hồi. Không cập nhật báo lỗi thật. Ảnh reports/report-status-colors-{1366,390}.png. Thay đổi local, chưa deploy production.

## Nút trạng thái tài khoản (2026-10-20)

- TECH-004: Kích hoạt/Vô hiệu hóa cùng 124x44px trong bảng tài khoản admin; chỉ đổi class/CSS. Chromium với 2 tài khoản fixture xác nhận kích thước bằng nhau, không tràn chữ; không cập nhật tài khoản thật. Chưa deploy production.

## Điều chỉnh điều khiển theo dõi dùng thử (2026-10-20)

- TECH-006: cột trạng thái phản hồi desktop rộng 190px, ô chọn cao 48px; mobile xếp dưới nội dung và rộng theo khung. Nội dung dài/chuỗi không dấu cách xuống dòng, không ép co trạng thái.
- Bảng người tham gia có cột thao tác ổn định; các nút Xem hoạt động/Tạm dừng/Tiếp tục ghi nhận cùng 180x44px, xếp dọc với gap 8px. Bảng cuộn bên trong trên màn hình nhỏ.
- File: TrialMonitor.tsx, globals.css; cập nhật spec/backlog/sprint/task TECH-006. Typecheck đạt; Chromium fixture riêng 1366/390 với 5 phản hồi ngắn/dài và đủ 3 trạng thái, 2 người active/inactive: các ô/nút đều kích thước, không tràn chữ/tràn ngang trang. Ảnh reports/trial-{feedback,participant}-controls-{1366,390}.png. Không gọi API ghi dữ liệu thật; chưa deploy production.

## Điều chỉnh Theo dõi AI (2026-10-20)

- Bỏ thông báo thành công “Đã kết nối Langfuse.” trong AiMonitor theo yêu cầu; giữ thông báo lỗi/chưa cấu hình và số liệu. Thay đổi local, chưa deploy production.

## Phiên hiện tại — Langfuse và theo dõi AI (2026-10-20)

- TECH-014 đã tích hợp local: backend xuất observation lượt chat, mô hình native, sinh/phân loại OpenAI legacy và công cụ; endpoint GET /api/v1/admin/ai-monitoring chỉ admin; frontend thêm tab Theo dõi AI. Chỉ lấy tối đa 50 root lượt trong 24 giờ đúng môi trường. Dữ liệu thiếu không coi là 0; thống kê chỉ trên danh sách đang hiển thị.
- Khóa nằm BE, mặc định tắt/chưa cấu hình. Không gửi nội dung chat, prompt, lịch sử, tham số/kết quả công cụ, thông tin khách, session ID hay ngoại lệ thô. SDK tracer riêng và allowlist metadata. Lỗi/tắt Langfuse không ngăn chat; shutdown flush theo batch. Legacy Jev chưa có observation con riêng.
- Kiểm chứng: 19 kiểm tra mới (SDK thật xuất vào bộ nhớ, privacy, auth, lỗi dịch vụ) + 107 kiểm tra liên quan đạt, external_provider_attempts=0; 84 Node tests, typecheck và production build đạt. Chromium context riêng/API fixture trên 1366/390: tắt, chưa cấu hình, trống, có dữ liệu, sai khóa/quyền, lỗi dịch vụ; không tràn ngang/pageerror. Ảnh fixture reports/langfuse-admin-{1366,390}.png. Ruff các file Python mới đạt.
- Backend Docker local đã build/cài Langfuse 5.0.2 và tạo lại; health 200, endpoint admin không token 401. Ghi BACKEND_HOST_PORT=8001 trong .env local để giữ cổng mà frontend đang dùng; không đổi khóa/captcha/DB.
- Còn chờ: người dùng chưa có project Langfuse, cần tạo và đặt LANGFUSE_ENABLED/BASE_URL/PUBLIC_KEY/SECRET_KEY ở backend, recreate container, chat một lượt rồi xác nhận Langfuse và admin hiển thị lượt thật. Hiện chưa xuất dữ liệu thật/chưa kiểm chứng end-to-end, chưa triển khai production. Hướng dẫn: ../docs/langfuse.md. Không gửi secret vào chat/frontend.
- File chính: BE app/observability.py, config, graph, model_client, tool_executor, executor, intent_llm, main, admin_routes, requirements/.env.example; FE AdminView, AiMonitor, globals.css; tasks/TECH-014-langfuse.md và specs/backlog/sprint.

## Phiên hiện tại — C1 tải trang và điều hướng (2026-10-20)

- Hoàn thiện US-027 local: trang chi tiết tra xe phía server; API 404 dùng notFound và thông báo riêng có lối về danh mục/trang chủ; xe có thật được truyền dữ liệu xuống client, không tải lại lần hai. Lỗi mạng/503 không bị coi là xe không tồn tại; fallback có nút thử lại, bỏ qua phản hồi khi rời trang.
- Kiểm chứng: 11 trang công khai mở local trả 200, không ghi nhận pageerror; desktop 1366/mobile 390: xe không tồn tại trả HTTP 404, xe Amio trả 200, đường dẫn trang không tồn tại trả 404, nút về danh mục hoạt động và không tràn ngang. Typecheck, production build và 3 kiểm tra phân biệt xe có thật/404/lỗi tạm thời đạt. Không gọi AI hay ghi hồ sơ thật. Chưa deploy production.
- File: src/app/(public)/vehicles/[id]/page.tsx, not-found.tsx; src/features/vehicles/VehicleDetailView.tsx; tests/vehicle-page-status.test.cjs; cập nhật spec/backlog/sprint/task US-027. Ảnh local: reports/c1-vehicle-missing-mobile.png và c1-not-found-{1366,390}.png.

## Phiên hiện tại — BUG-09 kết quả chi phí cũ (2026-10-19)

- BUG-009 hoàn tất local: CostCalculator xóa kết quả và lỗi cũ khi đổi bất kỳ đầu vào; lỗi kiểm tra không để lại số tiền. Theo dõi phiên bản lần tính để chỉ phản hồi hiện tại được cập nhật kết quả/lỗi/loading; bỏ qua khi đổi dữ liệu, tính lần khác hoặc rời trang.
- File: src/features/finance/CostCalculator.tsx, tests/cost-stale-results.test.cjs, tests/check-cost-stale-ui.py; task BUG-009-cost-stale-results.md và cập nhật specs/backlog/sprint.
- Kiểm chứng: 6 regression mới, toàn bộ 78 Node tests và typecheck đạt. Chromium desktop/mobile qua fixture kiểm 30 km → -5, các đầu vào khác, phản hồi đến muộn/thứ tự đảo và không gọi khi sai; ảnh reports/bug009-cost-*.png.
- Không đổi BE/công thức/giới hạn; không gọi AI hay ghi dữ liệu thật. Frontend dev local tự nạp lại; chưa cập nhật EC2.
## Phiên hiện tại — câu chữ dễ hiểu (2026-10-19)

- UX-018 hoàn tất local: thay catalog bằng danh mục xe/thông tin xe đã xác minh; đổi snapshot, lỗi phiên/API và tiến trình LLM/Jev thành lời dễ hiểu. Bot có hướng dẫn dùng tiếng Việt thông dụng. Chọn pin, nhóm xe, nguồn giả định và nhãn nhật ký dùng tên dễ đọc.
- Không đổi số liệu, tên trường, quyền truy cập, giới hạn hay công thức; giữ nguồn/URL/ngày. Chi tiết docs/plain-language.md ở gốc project, task tasks/UX-018-plain-language.md.
- 72 FE tests/typecheck/production build đạt; 276 BE tests đạt. Kiểm mở rộng: 80 đạt, 1 lỗi nhận diện ngân sách có sẵn, tái hiện với graph.py từ HEAD trong bộ nhớ. Không sửa luồng ngân sách trong lượt đổi câu chữ.
- Chromium desktop/mobile kiểm nhãn và lời trả lời từ thông tin thật; chat intercept, không gọi provider/ghi hồ sơ thật. Ảnh reports/plain-language-*.png. Backend local đã restart/health ok; chưa cập nhật EC2.
## Phiên hiện tại — giới hạn đầu vào (2026-10-19)

- TECH-012 hoàn tất local: FE/BE/tool AI dùng chung app/input_limits.json; chặn số sai/vượt phạm vi, cảnh báo giá trị cao. Cọc dương và không vượt giá catalog; trả trước thấp hơn giá catalog khi gửi hồ sơ; kỳ hạn 6–60; API/tool so sánh có giới hạn và chặn trùng. Giữ UI so sánh 2–3 xe.
- File FE: CostCalculator, DepositView, InstallmentView, auth-api, input-bounds, finance-prefill, format; BE: input_validation, calculators/leads routes, main, cost/installment tools, catalog/read_only/calculations, finance/energy tools. Chi tiết ngưỡng: docs/input-bounds.md ở gốc project.
- Kiểm chứng: 171 BE tests (SQLite riêng, không gọi provider), 69 FE tests, typecheck và production build 24 routes đạt. Chromium desktop/mobile kiểm lỗi/cảnh báo và km thập phân; ảnh reports/input-bounds-*.png. API browser bị intercept, không tạo hồ sơ thật.
- Backend local đã restart, health ok; API sai đầu vào trả 422. Chưa deploy EC2. Task: tasks/TECH-012-input-bounds.md.
## Phiên hiện tại — UI khóa đăng nhập tạm (2026-10-19)

- TECH-011 đã hoàn tất: thông báo đếm ngược mm:ss, khóa mật khẩu/nút gửi khi backend xác nhận account_locked, xóa mật khẩu; đổi email dùng được, quay lại email đang khóa vẫn chờ; hết hạn tự mở và không tự gửi yêu cầu.
- File: AuthView, StaffAccessView, use-login-lockout, LoginLockoutNotice, proposed-api, globals.css; BE thêm X-Auth-Error và expose Retry-After qua CORS. Không nhầm 429 theo IP với khóa tài khoản.
- Kiểm chứng: typecheck, 65 frontend tests, 8 backend tests; Chromium desktop/mobile cho cả ba cổng và đăng ký đạt. API fixture trong context riêng, không khóa tài khoản thật. Ảnh reports/login-lockout-{role}-{desktop,mobile}.png.
- Backend local đã restart, health ok và CORS expose đúng header; frontend dev tự nạp lại. Chưa deploy EC2. Hướng dẫn và nghiệm thu: tasks/TECH-011-login-lockout-ui.md.
## Phiên hiện tại — tên cấu hình dài trong công cụ Chi phí (2026-10-19)

- US-006: tên đã chọn nằm trên một dòng và rút gọn bằng dấu ba chấm, giữ nguyên đầy đủ trong title/danh sách. Mũi tên không bị co; các ô nhập trong form cùng cao 48px, field có min-width:0 để không tràn lưới.
- File: CostCalculator.tsx, globals.css; cập nhật task US-006, features, backlog và sprint-02.
- Kiểm chứng: typecheck đạt; Chromium desktop 1366px/mobile 390px với cấu hình dài nhất từ API thật: ô mẫu và ô sạc đều 48px, tên không xuống dòng, mũi tên 16px, không tràn ngang. ArrowDown mở danh sách hiển thị tên đầy đủ, Escape đóng và trả focus đúng ô. Ảnh reports/cost-profile-long-label-desktop.png và mobile.png. Source local 3000 đã tự nạp lại; chưa deploy EC2.

## Phiên hiện tại — thẻ xe chat cao đều (2026-10-19)

- US-003: thẻ xe tham gia trực tiếp lưới có hàng cao bằng nhau; lý do đề xuất nằm trong thẻ để không làm lệch chiều cao/nút chi tiết. Giữ đủ tên, nguồn và lý do, chiều cao tự giãn theo nội dung.
- File: ConsultationExperience.tsx, VehicleCard.tsx, globals.css; cập nhật task US-003, features, backlog và sprint-02.
- Kiểm chứng: typecheck đạt; Chromium trên frontend local 3000, dữ liệu catalog thật và transcript QA trong context riêng, không gọi AI/ghi DB: sáu thẻ cùng cao 431,25px desktop 1366px và 395,72px mobile 390px; nút chi tiết cùng vị trí tương đối, không cắt nội dung/tràn ngang. Có thử lý do đề xuất dài khác nhau. Ảnh reports/advisor-equal-cards-desktop.png và mobile.png. Next dev tự nạp lại; chưa deploy EC2.

## Phiên hiện tại — sửa kết nối đăng nhập local (2026-10-17)

- Người dùng báo không đăng nhập được admin/staff tại localhost:3000. Đối chiếu runtime: BE Docker map 127.0.0.1:8001, FE .env.local vẫn trỏ localhost:8000 (không có dịch vụ lắng nghe).
- Đã sửa riêng NEXT_PUBLIC_API_BASE_URL trong frontend/.env.local thành http://localhost:8001; Next dev cổng 3000 đã tự nạp lại. Không đổi credentials/DB/role, không restart backend hoặc thu hồi phiên.
- Browser kiểm trên chính localhost:3000: /staff/login và /admin/login gửi đúng endpoint cổng 8001; tài khoản giả không tồn tại nhận 401 và thông báo sai credentials, xác nhận HTTP/CORS hoạt động. Không dùng mật khẩu người dùng hoặc tạo tài khoản QA trong DB thật.
- Cấu hình local không được commit/deploy sang EC2. Chưa kiểm đăng nhập thành công bằng tài khoản thật của người dùng.

## Phiên hiện tại — cổng đăng nhập theo vai trò (2026-10-17)

- TECH-010: endpoint public chỉ customer; staff/admin dùng endpoint riêng, kiểm ở BE trước cấp token và phòng thủ FE.
- Đã tích hợp: app/api/auth_routes.py tách /auth/login, /auth/staff/login, /auth/admin/login; role cố định theo endpoint, sai cổng 403 trước cấp token/session. FE auth-api/AuthView/StaffAccessView gọi đúng cổng và kiểm response role. Giữ returnTo/password gate.
- Kiểm chứng: 115 backend tests đạt, external_provider_attempts=0; 63 frontend tests, typecheck/build 24 routes đạt. Browser production FE + BE thật/DB tạm: 9/9 role × portal đạt, không dùng DB người dùng/gọi AI.
- Hướng dẫn frontend/docs/login-portals-checks.md; cập nhật script và regression tests nội bộ. Chưa push/deploy EC2; cần cập nhật cả BE/FE. Giữ thay đổi có sẵn, không đổi schema/thu hồi phiên. Đã đóng server QA tạm.

## Phiên hiện tại — nhãn menu Khác (2026-10-17)

- UX-017: đổi More thành Khác tại NavLinks.tsx; giữ liên kết và tương tác menu.
- Kiểm chứng: kiểm tra nhãn source và diff; không cần test mới cho thay đổi văn bản. Chưa deploy EC2.

## Phiên hiện tại — banner gọn và chuyển nhanh hơn (2026-10-17)

- UX-013: bỏ cụm điều khiển chân banner theo ảnh, autoplay 2,7 giây; thu gọn padding dưới. Coverflow bên dưới giữ nguyên.
- Đã sửa UserHomeView.tsx và globals.css; typecheck và production build 24 routes đạt. Browser QA API fixture: không còn controls, nhịp chuyển đo được khoảng 2.700 ms; desktop 1366px/mobile 390px không tràn ngang. Ảnh reports/hero-clean-2700-desktop.png và hero-clean-2700-mobile.png. Giữ hover/focus/tab ẩn/reduced-motion pause.
- Chưa push/deploy EC2; đã đóng server QA tạm.

## Phiên hiện tại — quay lại sau đăng nhập (2026-10-17)

- Mục tiêu TECH-009: đích đăng nhập theo ngữ cảnh, mặc định khách về trang chủ; giữ draft, phân quyền và đổi mật khẩu bắt buộc.
- Đã tích hợp: login-return.ts chặn open redirect/theo role; ReturnToLink/header/guard/login giữ returnTo qua đăng ký. Khách mặc định về /, nội bộ ưu tiên đổi mật khẩu bắt buộc. Draft sessionStorage 30 phút dùng một lần, giữ form qua login; không tự gửi lead/không lưu consent; nhận guest transcript cùng tab.
- Kiểm chứng: 61 frontend tests, typecheck và production build 24 routes đạt. 8 browser scenarios qua API fixture ở production cổng 3021 đạt, không ghi DB/gọi provider thật.
- Hướng dẫn: frontend/docs/login-return-checks.md. Chưa push/deploy EC2; chỉ cần cập nhật frontend cho TECH-009. Server QA tạm đã đóng.
- Giữ nguyên thay đổi TECH-007/008 và file người dùng đang sửa.

## Phiên hiện tại — CSP script và lời nhắc Console (2026-10-17)

- TECH-008 đã tích hợp: nonce middleware + script-src strict-dynamic/script-src-attr none; HTML render động/no-store, cảnh báo Console một lần. Giữ thay đổi TECH-007 của phiên chính, không sửa backend/DB/deploy.
- Kiểm chứng: 52 frontend tests, typecheck, production build 24 routes đạt. HTTP 5 responses ở 4 routes: nonce khác nhau, 14–15 script/response khớp header, không tin nonce client. Browser cảnh báo hiện/điều hướng /terms đạt; proxy QA chèn script vô hại xác nhận script có nonce chạy và inline/external không nonce bị chặn.
- Giới hạn: origin QA tạm không thuộc CORS backend nên chưa nghiệm thu dữ liệu catalog/bản đồ ở origin đó; giữ geolocation=(self), cần kiểm lại local 3000/deploy. Bản production không unsafe-eval; dev có cho Next.js.
- File: src/middleware.ts, lib/content-security-policy.ts, ConsoleSafetyNotice.tsx, app/layout.tsx, next.config.ts, tests/script-security.test.cjs, điều chỉnh test TECH-007 và spec/task/planning. Hướng dẫn frontend/docs/script-security-checks.md. Cần restart frontend để nạp next.config; chưa deploy EC2.

## Phiên hiện tại — bảo mật production (2026-10-17)

- Mục tiêu TECH-007: sửa QA JWT query WebSocket, public docs và thiếu security header; người dùng yêu cầu triển khai và hướng dẫn kiểm tra.
- Đã tích hợp: frame xác thực đầu có timeout 5 giây/Origin allowlist, chặn docs production, headers FE/BE; giữ geolocation. File: app/security.py, main.py, notifications_routes.py; notification-api.ts, next.config.ts; tests và scripts kiểm tra. Không sửa DB hay cấu hình bí mật.
- Kiểm chứng: 84 backend tests auth/idle/role/ownership/admin/trial/security đạt, external_provider_attempts=0; 49 frontend tests, typecheck và production build 24 routes đạt. HTTP FE/BE production với DB tạm đạt 6/6 checks. Chưa deploy EC2.
- Bàn giao: docs/production-security-checks.md có lệnh local/EC2 và kiểm WS/headers/docs; yêu cầu triển khai cả FE/BE, APP_ENV=production và CORS_ORIGINS đúng domain. CSP giới hạn base/object/frame/form, chưa strict script CSP. Cấu hình FE/nginx EC2 nằm ngoài compose repo, cần xác minh source mount khi deploy. Đã đóng server smoke tạm.

## Phiên hiện tại — nhãn Tài khoản nội bộ (2026-10-16)

- Mục tiêu UX-016: thay tên/vai trò hai dòng ở góc phải header admin và nhân viên bằng một dòng “Tài khoản”.
- Đã sửa StaffLayout.tsx dùng chung hai khu vực; giữ điều kiện đăng nhập và href /admin/account hoặc /staff/account.
- Kiểm chứng: typecheck và production build 24 routes đạt. Không còn việc trong phạm vi yêu cầu.

## Phiên hiện tại — sáu mẫu nổi bật với Coverflow (2026-10-16)

- Mục tiêu: UX-015, thay danh sách cả 19 xe bằng 6 mẫu chọn lọc; mẫu giữa lớn/rõ/nhô lên, hai bên lùi xuống/nhỏ/mờ nhẹ; tự xoay vòng.
- Đã tích hợp: FeaturedCoverflow chọn đúng ID Amio/Evo/Feliz II/Evo Grand/Viper/Kinet, dùng ảnh/thông số/nguồn catalog. Mỗi 3,5 giây đổi mẫu; nút trước/sau, chấm chọn, nhấn thẻ bên, bàn phím và vuốt ngang. Hover/focus/tab ẩn/reduced-motion dừng tự chuyển. Chuyển focus sang chấm chọn khi nhấn thẻ bên để giữ truy cập bàn phím. Link Xem tất cả 19 mẫu xe vẫn dẫn danh mục.
- Quyết định: đây là danh sách biên tập đại diện nhiều kiểu xe/tầm giá, không phải xếp hạng bán chạy. Hero giữ nguyên; không tạo xe giả khi tải lỗi hoặc thiếu mẫu được chọn.
- File: FeaturedCoverflow.tsx mới, UserHomeView.tsx bỏ carousel cũ, globals.css, task UX-015/features/backlog/sprint-02; tests/featured-coverflow.test.cjs và reports/featured-coverflow-desktop.png, featured-coverflow-mobile.png.
- Kiểm chứng: typecheck và production build 24 routes đạt. Hai unit tests đạt: chọn đúng sáu/không tạo mẫu thiếu/link toàn bộ; vòng hai chiều, phím mũi tên, vuốt ngang và bỏ qua vuốt dọc. Browser API local thật: 6 thẻ, 3 thẻ nhìn thấy; Kinet → tiếp theo → Amio, ArrowLeft → Kinet; nhấn thẻ Evo đưa ra giữa và focus ở chấm; autoplay đổi mẫu. Viewport thực tế 1366px/480px không tràn ngang, thẻ mobile có scrollHeight bằng clientHeight. Ảnh cuối desktop chụp khi focus để không lẫn khung chuyển động.
- Preview: tab cũ có lỗi đồng bộ debugger; đã kiểm chứng bằng tab tạm mới. Khôi phục viewport và đóng tab kiểm tra sau nghiệm thu.
- Vận hành: source mới đang ở local cổng 3000; chưa triển khai EC2. Không còn việc trong phạm vi yêu cầu.

## Phiên hiện tại — sửa tương tác banner (2026-10-16)

- Yêu cầu: sửa hiệu ứng nút cửa hàng làm nền trắng/mất chữ, chuyển xe nhanh hơn, bỏ nút Tạm dừng bên phải.
- Đã sửa: hover/focus-visible/active của link cửa hàng dùng nền trong suốt và chữ trắng/gạch dưới; interval 3,5 giây (cũ 5,5), opacity 0,45 giây/transform 0,6 giây; gỡ nút và state/CSS pause; vùng tương tác của link cửa hàng ôm nội dung thay vì kéo hết dòng (223,7px trên dòng 507,3px đã kiểm trên browser). Giữ cơ chế dừng theo hover/focus/tab ẩn/reduced motion.
- File: UserHomeView.tsx, globals.css, UX-013, features/backlog/sprint-02, reports/hero-interactions-fixed.png.
- Kiểm chứng: production build 24 routes đạt; browser focus đúng link có nền rgba(0,0,0,0), chữ sáng; nhấn link đến /stores và quay lại được; DOM không còn hp-banner-pause; autoplay đổi mẫu xe. Viewport tạm đã khôi phục.
- Vận hành: local 3000 nhận source mới; chưa triển khai EC2. Không còn việc trong phạm vi yêu cầu.

## Phiên hiện tại — căn giữa nội dung hero trên điện thoại (2026-10-16)

- Mục tiêu: UX-013, desktop giữ căn trái; điện thoại căn giữa tiêu đề/mô tả/badge/CTA theo yêu cầu đã chốt.
- Đã sửa: globals.css trong media max-width 640px, không đổi bố cục desktop hoặc dữ liệu/ảnh xe.
- Kiểm chứng: production build 24 routes đạt. Browser computed styles ở viewport thực tế 480px: h1/sub center, actions center, không tràn ngang; 780px: h1/sub left, actions flex-start. Đã khôi phục viewport. Ảnh reports/hero-centered-mobile.png.
- File: globals.css, UX-013, features/backlog/sprint-02 và ảnh kiểm chứng.
- Vận hành: local cổng 3000; chưa triển khai EC2. Không còn việc trong phạm vi yêu cầu.

## Phiên hiện tại — logo đúng khu vực nội bộ (2026-10-16)

- Mục tiêu: UX-014, logo admin về /admin; nhân viên/báo lỗi về /staff; nhãn truy cập mô tả đúng khu vực.
- Đã sửa: StaffLayout truyền href theo khu vực vào BrandMark; BrandMark đặt aria-label theo đích đến. Không thay token/luồng đăng nhập.
- File: shared/layouts/StaffLayout.tsx, shared/ui/BrandMark.tsx, task UX-014, features/backlog/sprint-02.
- Kiểm chứng: typecheck đạt; HTML thực tế qua HTTP ở /admin/login, /staff/login, / xác nhận href tương ứng /admin, /staff, / và nhãn đúng. Production build 24 routes đạt. Không còn việc trong phạm vi sửa lỗi.
- Vận hành: frontend local 3000 nhận source mới; chưa triển khai EC2.

## Phiên hiện tại — tự ghi nhận UE khi đăng ký (2026-10-16)

- Điều chỉnh theo người dùng: khách đăng ký thành công tự xuất hiện trong Theo dõi dùng thử và có dòng Khách hàng đăng ký tài khoản trong Nhật ký; bỏ form nhập email thủ công. Admin giữ quyền tạm dừng/tiếp tục.
- Backend: user + TrialParticipantRow + audit customer_registered cùng transaction; lỗi rollback, đăng ký trùng không sinh dữ liệu lặp. Chỉ luồng đăng ký khách tự tham gia; cấp nhân viên/admin không tham gia. Tài khoản cũ chưa có trong nhóm không được hồi tố; không thay trạng thái tạm dừng hiện có.
- Nhật ký trả thời gian có UTC offset; UI hiển thị theo giờ Việt Nam. Khách mới đăng ký chưa mở tính năng không bị tính thành đã sử dụng.
- File: auth_routes.py, admin_routes.py, AdminView.tsx, TrialMonitor.tsx, test_trial_monitoring.py và TECH-006/spec/backlog/sprint; ảnh reports/trial-monitor-preview.png cập nhật bỏ form email (dữ liệu QA).
- Kiểm chứng: 71 backend tests liên quan đạt, external_provider_attempts=0; 44 frontend tests, typecheck/build 24 routes đạt. Kiểm lại 10 trial tests sau chỉnh múi giờ đạt. Browser QA DB riêng: tạo khách qua register, không gọi enroll, admin thấy khách mới trong danh sách và audit. UI không còn trial-enroll-form.
- Vận hành: backend local đã restart nạp auto-registration; chưa triển khai EC2. Tài khoản QA tạo ở DB tạm, không trong DB người dùng. Build cuối đạt; đã đóng tab/server QA. Không còn việc trong phạm vi điều chỉnh.

## Phiên hiện tại — theo dõi dùng thử UE (2026-10-16)

- Mục tiêu: TECH-006 theo yêu cầu thêm theo dõi đợt UE trong admin.
- Đã tích hợp: tab Theo dõi dùng thử; admin ghi danh khách bằng email, tạm dừng/tiếp tục; tổng quan, lọc 7/30/90 ngày, bảng hoạt động theo chức năng, phân trang thành viên/phản hồi và 50 sự kiện gần nhất mỗi người. Người tham gia có thanh thông báo và form góp ý/báo lỗi, đánh giá tùy chọn 1–5; admin cập nhật trạng thái.
- Quyết định: chỉ tài khoản khách được admin chọn, không tự chọn UE/KPI, không hồi tố lượt xem; mở trang khác nhận kết quả. Sự kiện client có giới hạn, server xác thực và dedup user+UUID; không nhận nội dung chat/query/GPS/fingerprint. Yêu cầu đã gửi lấy từ DB sau lúc ghi danh, không từ lượt bấm. Quay lại = có hoạt động trên >=2 ngày UTC trong khoảng chọn, UI giải thích rõ. Đánh giá trung bình theo phản hồi có rating.
- File: app/api/trial_routes.py, persistence.py, main.py, migration 0010; TrialMonitor/AdminView, TrialParticipation/PublicLayout, trial-tracking.ts, proposed-api.ts/backend-chat-service.ts, globals.css; tests và TECH-006/features/backlog/sprint-02. Giữ thay đổi hero UX-013 của phiên trước.
- Kiểm chứng: 68 backend tests auth/profile/admin/idle/ownership/trial đạt, external_provider_attempts=0; 44 frontend tests đạt, typecheck và production build 24 routes đạt. Migration mới và replay SQLite đạt; DB PostgreSQL local có đủ ba bảng trial và head 0010.
- Browser QA DB riêng: admin thêm tester; customer gửi góp ý 4/5, mở catalog và nhận kết quả cost; admin thấy 3 sự kiện đúng (2 mở trang + 1 kết quả), 1 phản hồi, mức hài lòng 4/5; đổi phản hồi Đã xử lý, xem hoạt động. Không tạo lead hoặc tài khoản QA trong DB người dùng. Viewport thực tế 1051px và 369px không tràn ngang; 369px thẻ thống kê một cột. Screenshot reports/trial-monitor-preview.png là dữ liệu QA.
- Preview: cross-origin trong IAB có lỗi tải tự động; QA dùng proxy cùng origin trong cấu hình tạm riêng, không thay cấu hình API/deploy của ứng dụng. Hermes CLI/Tabler MCP không có; dùng references cục bộ và giữ theme sáng/admin tokens hiện hữu.
- Vận hành: backend Docker local đã restart/migrate, health 200; frontend dev cổng 3000 dùng source mới. Chưa triển khai EC2. Tài khoản UE cần đăng ký trước; admin thêm vào nhóm rồi người tham gia mở lại/tải lại trang để nhận thanh dùng thử. Đã đóng tab/server QA; build cuối và kiểm tra diff đạt. Không còn việc triển khai trong phạm vi yêu cầu.

## Phiên hiện tại — banner xe tự chuyển (2026-10-16)

- Mục tiêu: UX-013, hero tràn ngang theo hai ảnh tham chiếu; chữ/CTA trái và xe lớn trên cùng nền xanh, bỏ khung trắng.
- Đã tích hợp: chuyển mờ giữa 19 mẫu catalog mỗi 5,5 giây; nút trước/sau, chọn mẫu, tạm dừng; tên/liên kết/thông số đồng bộ. Tạm ngưng khi hover/focus/tab ẩn, không tự chạy khi prefers-reduced-motion. Tải/lỗi có fallback và thử lại.
- File: UserHomeView.tsx, globals.css, task UX-013, features/backlog/sprint-02 và ảnh reports/hero-slider-preview.png.
- Kiểm chứng: typecheck và production build 24 routes đạt; browser dùng API local thật xác nhận autoplay, chuyển tiếp, chọn Amio, nút tạm dừng. Desktop 2560px và viewport thực tế 480px không tràn ngang, 480px có một cột; công cụ viewport không áp dụng đúng 390px nên chưa xác nhận kích thước đó.
- Vận hành: dev server local http://localhost:3000 đang chạy để xem; chưa triển khai EC2. Không thay catalog/API hay các phần trang khác.
- Bước tiếp theo: chị xem banner local; không còn phần triển khai trong phạm vi yêu cầu.

## Phiên hiện tại — tài khoản cá nhân nội bộ (2026-10-16)

- Mục tiêu: nhận diện nhân viên/admin, xem tài khoản, đổi mật khẩu và bắt buộc đổi lần đầu cho tài khoản admin cấp mới.
- Đã tích hợp: TECH-005; `/staff/account`, `/admin/account`, header họ tên/vai trò và form đổi mật khẩu. Tài khoản mới admin cấp có cờ bắt buộc; backend chặn REST/chat/socket nghiệp vụ trước khi đổi, vẫn cho xem tài khoản/idle/logout.
- Quyết định: tài khoản cũ không bị ép đổi khi migration; tài khoản mới do admin tạo có cờ bắt buộc. Đổi mật khẩu thu hồi phiên cũ của chính user, cấp phiên mới.
- Kiểm chứng: 65 tests auth/profile/admin/idle/ownership và 237 tests native chat/calculator đạt, external_provider_attempts=0; 41 frontend tests, typecheck và production build 24 routes đạt. Browser DB QA riêng: admin xem hồ sơ; nhân viên mới vào thẳng trang tài khoản và không bỏ qua được bước bắt buộc; desktop và viewport thực tế 375px một cột, không tràn ngang. Đổi mật khẩu/rotation kiểm bằng API và form harness, không thay mật khẩu người dùng thật.
- Triển khai: backend Docker local đã restart, migration `0009_account_password_change`, health=200; frontend build dùng API local 8000. Chưa triển khai EC2. QA servers/tab đã đóng; ảnh `C:/Users/pc/AppData/Local/Temp/p148-internal-profile.png`.
- File: app/persistence.py, migration 0009, services/auth.py, api/auth_routes.py/deps.py/admin_routes.py, main.py; frontend account views/routes, InternalAccountGuard, SessionRoleGuard, StaffLayout, auth-api/StaffAccessView/CreateAccountForm, globals.css; tests và TECH-005/spec/backlog/sprint.

## Phiên hiện tại — chat so sánh chi phí năng lượng xe điện/xăng (2026-10-16)

- **Yêu cầu:** US-006 theo PL_DE193, so sánh tiền năng lượng trên cùng quãng đường. Chưa có catalog xe xăng; không tạo bộ thông số giả cho Vision/Wave hoặc kết luận tổng chi phí sở hữu.
- **Đã tích hợp:** compare_with_gasoline trong native registry gọi module energy_comparison và dùng chung calculate_operating_cost với trang Chi phí. Hai cơ sở: khách cung cấp tiêu hao hoặc tiền xăng/quãng đường; giả định dự án khi khách chọn. Snapshot giá cũ chỉ dùng sau lựa chọn giá tham chiếu, luôn kèm ngày/nhãn không hiện hành. Giữ energy_draft qua nhiều lượt, có gợi ý chọn cơ sở/giá trên UI hiện hữu.
- **Độ tin cậy:** dữ liệu số từ model phải có trong câu khách; tiêu hao phải có đơn vị phù hợp. So sánh chỉ lấy hồ sơ pin/tầm chạy cùng cấu hình; xử lý chênh lệch dương/âm/0. Kết quả/câu hỏi do server dựng từ tool và được verifier kiểm, không gọi model lại để viết lại. Lỗi provider có mã nguyên nhân an toàn, tách khỏi thiếu đầu vào. Không sửa giao diện hay luồng so sánh các mẫu xe điện.
- **Kiểm tra:** gate cuối 237 backend tests đạt, external_provider_attempts=0; toàn bộ 37 frontend tests đạt. Bao gồm đầu vào thiếu/sai, tiêu hao có đơn vị, quãng đường mâu thuẫn, JSON/SSE nhiều lượt và hồi quy native chat/cost calculator.
- **Live local:** model thật nhận câu Vero X nguyên văn, hỏi cơ sở → km/ngày → nơi sạc → giá tham chiếu rồi tính đúng bằng shared calculator, một phiên xuyên suốt. Dùng kịch bản giả định rõ ràng, không tạo lead/đơn. Backend local đã restart nạp bản cuối. Website EC2 chưa triển khai.
- **File:** app/agent/tool_calling/energy_comparison.py, registry/context/tool_executor/runtime/facts/citations/model_client.py; app/tools/cost_calculator.py; tests/test_energy_comparison.py, test_energy_comparison_http.py; US-006/spec/backlog/sprint và README.

## Phiên hiện tại — admin tạo tài khoản nội bộ trực tiếp (2026-10-16)

- **Yêu cầu:** tạo nhân viên ngay trong admin, không đi qua đăng ký khách rồi nâng role.
- **Đã triển khai:** POST /admin/accounts chỉ dành cho admin; form Tài khoản & phân quyền có họ tên, email, role (mặc định Nhân viên), mật khẩu/xác nhận, trạng thái gửi/lỗi/thành công/hủy. Tạo xong thêm vào danh sách; phản hồi load cũ không ghi đè tài khoản mới. Không thay phiên admin thành user mới.
- **Backend:** chuẩn hóa email, cho phép domain cơ quan riêng, kiểm định dạng/độ dài; áp chính sách mật khẩu hiện có và lưu hash. Chặn duplicate kể cả email bị khóa; bắt race unique, không ghi đè. User + audit cùng transaction, không trả token/password/hash hoặc ghi mật khẩu vào audit. Giữ luồng đăng ký khách hiện hữu.
- **UI thật:** QA DB tạm riêng, admin tạo qa.created@company.example trực tiếp; nhân viên mới đăng nhập được hàng đợi, admin vẫn giữ phiên. Kiểm lỗi xác nhận mật khẩu và email trùng đạt. Hermes/Tabler MCP không có trên máy; dùng references cục bộ và giữ theme hiện hữu. Viewport override không đổi innerWidth thực tế nên chưa xác nhận UI 375px; CSS có bố cục một cột. Screenshot lưu ở thư mục Temp.
- **Kiểm tra:** gate cuối 42 backend tests đạt (external_provider_attempts=0), toàn bộ 37 frontend tests đạt, typecheck và production build 22 routes đạt. Đã khôi phục build dùng API local chuẩn http://localhost:8000.
- **File:** app/api/admin_routes.py, auth_routes.py, services/auth.py; AdminView.tsx, CreateAccountForm.tsx, globals.css; tests/test_admin_create_accounts.py, frontend/tests/admin-create-account.test.cjs; task TECH-004, spec/backlog/sprint.
- **Triển khai:** đã restart backend Docker local; HTTP OpenAPI xác nhận POST /api/v1/admin/accounts, health=200. Frontend dev dùng source hiện hành. Chưa triển khai EC2. QA servers/tabs đã đóng; không tạo tài khoản QA trong DB người dùng.

## Phiên hiện tại — idle timeout theo vai trò (2026-10-16)

- **Yêu cầu đã chốt:** khách 30 phút, nhân viên/admin 15 phút không hoạt động; áp dụng bổ sung cho hạn JWT 7 ngày.
- **Đã triển khai:** DB `access_sessions` + migration 0008, kiểm tra idle ở auth/REST/chat/SSE/WebSocket; activity chỉ cập nhật phiên chưa hết hạn bằng điều kiện SQL. Poll/socket ping/status không gia hạn. JWT cũ cần đăng nhập lại một lần sau triển khai.
- **Frontend:** ghi nhận input chủ động, gộp gửi trong 15 giây, gần hạn gửi ngay; sync deadline theo thời gian server và token, tab dùng chung/khác vai trò độc lập; focus/reopen chỉ xác minh. Mất mạng không tự gia hạn. Hết hạn xóa đúng token và hiện lý do trên trang đăng nhập.
- **Kiểm chứng:** 53 backend tests đạt, external_provider_attempts=0; 33 frontend tests, typecheck và production build 22 routes đạt. Bao gồm ranh giới idle, hoạt động nền, token không hồi sinh, logout, deadline tuyệt đối, resume/offline, stale response và migration. Đồng hồ giả lập để kiểm ranh giới, không nhận là đã chờ thật 15/30 phút trên UI.
- **File chính:** app/services/auth.py, app/api/auth_routes.py, app/persistence.py, migrations/0008_access_session_idle.py; frontend/src/services/idle-session.ts, session-store.ts, SessionRoleGuard.tsx, AuthView.tsx, StaffAccessView.tsx; TECH-003, spec/backlog/sprint.
- **Trạng thái triển khai:** đã restart backend Docker local; PostgreSQL xác nhận migration 0008, có bảng access_sessions, cấu hình idle 1800/900/900 giây, health HTTP 200. Frontend dev dùng source hiện hành; đã build production. Website EC2 chưa triển khai. Token cũ cần đăng nhập lại một lần.

## Phiên hiện tại — hoàn thiện hồ sơ sau nghề nghiệp/thu nhập (2026-10-16)

- **Lỗi đã tái hiện:** điện thoại từ lịch sử đã che bị model đề xuất sai; thu nhập tự khai 30 triệu bị verifier coi là số sản phẩm thiếu bằng chứng; retry không chuyển sang preview; frontend đợi kết nối đóng sau complete và dùng thông báo lỗi chung.
- **Backend:** giữ điện thoại nghiệp vụ và bỏ trường null của model khi ghép contact; số mới phải xuất hiện trong tin nhắn khách và được kiểm tra. Model context chỉ có trạng thái đã lưu số, không yêu cầu chép lại [PHONE]. Thu nhập lấy từ câu khách có ngữ cảnh/khai rõ, dùng riêng cho acknowledgement, không biến thành giá/điều kiện. Đủ hồ sơ ở chế độ assisted thì server lập preview ngay; vẫn cần lượt xác nhận riêng mới ghi lead. Phiên lỗi cũ có thể tiếp tục từ prompt retry, không cần reset.
- **Frontend:** SSE hỗ trợ LF/CRLF qua chunk; complete là sự kiện kết thúc, áp dụng ngay và hủy reader, không chờ EOF. Không tự gửi lại POST. Lỗi trước complete có thông báo theo kết nối/timeout/parse/server; log chỉ loại lỗi, giữ phiên và nội dung nhập.
- **Kiểm tra:** bộ backend cuối 224 tests đạt với external_provider_attempts=0; 14 frontend tests, typecheck và production build 22 routes đạt. Regression gồm giữ điện thoại, đổi số hợp lệ/không hợp lệ, thu nhập không lọt vào giá xe, preview không gọi model, xác nhận tạo đúng một lead trong DB giả lập, CRLF/chunk/complete trước lỗi kết nối.
- **UI thật:** phiên guest với dữ liệu giả ZGoo/8 triệu/6 tháng/12%, tên/điện thoại/nghề nghiệp kiểm thử; nhập “30 củ nhé” chuyển ngay sang preview đủ dữ liệu và nút gửi/hủy, không lặp retry hay thẻ xe. Dừng trước gửi; không tạo lead thật. Backend đã restart để nạp bản cuối.

## Phiên hiện tại — thẻ xe đúng ngữ cảnh và ưu tiên nội dung AI (2026-10-16)

- **Mục tiêu:** tránh lặp thẻ xe trong các lượt hỏi tiếp/trả góp; đọc được đầu phản hồi mới mà không phải kéo lên.
- **Đã triển khai:** projection backend tách nguồn/xe đã tra cứu khỏi thẻ hiển thị. Search/cheapest giữ thẻ; get_vehicle/compare_vehicles có chỉ định show_vehicle_cards cho xem mẫu/so sánh tổng thể; tra thông tin riêng không tự có thẻ. Luồng trả góp/tính chi phí/hồ sơ không hiển thị thẻ, vẫn giữ nguồn và context xe.
- **Frontend:** cuộn tới đầu tin nhắn AI mới hoặc lúc hoàn tất, không xuống cuối khối thẻ; tiến trình không liên tục kéo vùng đọc. Giữ bố cục hai cột/theme hiện hành.
- **Task/spec:** US-003 (hiển thị đề xuất) và US-001 (đọc hội thoại), cập nhật features/backlog/sprint-02.
- **Kiểm tra tự động:** 172 backend tests đạt, external_provider_attempts=0; 9 frontend tests, typecheck và production build 22 routes đạt.
- **Browser:** yêu cầu gợi ý 5 mẫu vẫn có 5 thẻ; đầu phản hồi nằm cách mép trên vùng chat khoảng 12 px. Hỏi màu Flazz và mô phỏng trả góp đều trả văn bản/nguồn với 0 thẻ; đầu phản hồi ở mép vùng đọc. Kiểm chứng qua DOM trình duyệt; API chụp màn hình của trình duyệt tích hợp lỗi, không dùng ảnh crop lỗi làm bằng chứng. Backend đã restart.

## Phiên hiện tại — sửa vòng lặp trả góp và điều hướng cùng tab (2026-10-16)

- **Mục tiêu:** xử lý hai video người dùng cung cấp; chọn AI đi tiếp các trường thiếu, tự điền cùng tab và cùng phiên.
- **Đã triển khai:** API nhận action_id cho lựa chọn AI/thử lại; chế độ assisted giữ trong native_memory. Giới hạn mô phỏng lấy từ schema vào tool evidence. Tên hiển thị có tiền tố VinFast được đối chiếu chính xác, không làm Flazz thành Flazz Max.
- **Khôi phục:** lỗi sau khi cập nhật bản nháp hỏi trường còn thiếu; lỗi trước ghi nhận dữ liệu hiện nút thử lại, giữ tin nhắn và không hỏi lại menu phương thức. Chỉ action của lượt cuối còn hoạt động.
- **Frontend:** tự điền điều hướng cùng tab; liên kết quay lại chat; sessionStorage theo tab/tài khoản giữ transcript, conversation ID, guest proof, ô nhập và request key qua điều hướng/reload. Không lưu bearer token tài khoản lần nữa; hết hạn bản lưu sau 8 giờ.
- **Kiểm tra:** 99 backend tests đạt với external_provider_attempts=0; 9 frontend tests, typecheck và production build 22 routes đạt. Browser thật xác nhận cùng tab, quay lại giữ lịch sử/request key; AI hỏi trả trước, tiếp tục giữ 5 triệu/12 tháng/0% và hỏi liên hệ; reload giữ lịch sử. Provider live có lỗi lúc kiểm tra, nhánh fallback/thử lại đã được thực thi. Không tạo lead thật.
- **Phạm vi:** giao diện và API/runtime dùng bởi web; không thay lệnh hay mã CLI. Giữ xác nhận server trước tạo yêu cầu; backend đã restart để nạp code bind mount.

## Phiên hiện tại — hai lựa chọn trả góp/đặt cọc (2026-10-16)

- **Mục tiêu:** tự mở form có prefill hoặc nhờ AI lập yêu cầu, cùng hàng đợi nhân viên.
- **Đã tích hợp:** action mở URL chỉ cho `/installment` và `/history`; form chuyển trong cùng tab, lưu phiên chat khi quay lại; prefill mẫu/giá/trả trước/kỳ hạn/lãi suất giả định/số tiền cọc và request key; không đưa liên hệ lên URL. Form từ chat để trống phần chưa biết, giữ 0% nếu khách chọn rõ.
- **Backend:** native tools `prepare_finance_options`/`create_finance_request`; bản tóm tắt trước xác nhận; lead thật `pending_review` dùng chung service với form, thông báo nhân viên và chống trùng theo tài khoản + request key. Giữ số điện thoại đã kiểm tra trong bản nháp nghiệp vụ, tiếp tục che lịch sử/log.
- **Thiết kế:** giữ màn hình chat + calculator hai cột hiện có, theme sáng và mật độ hiện tại; dùng Link/button đang có, không đổi token/CSS hoặc thêm thư viện. Hermes CLI/Tabler MCP không có trên máy, dùng references cục bộ của skill Tabler và kiểm tra trình duyệt bằng CUA.
- **Task/spec:** US-007, US-008, US-010; đã cập nhật features, backlog và sprint-02.
- **Kiểm tra:** 226 backend tests liên quan đạt; kiểm lại 107 FAQ tests sau cập nhật nội dung cũng đạt; 7 adapter/prefill/render tests đạt; typecheck và production build 22 routes đạt. Hai live-provider smoke cases chọn đúng tool, đủ hai lựa chọn, không repair. Trình duyệt xác nhận hai nút, prefill giữ chat và mô phỏng 300.000 VND/tháng với Amio/8 triệu/12 tháng/giả định 0%, không ghi đơn thật trên môi trường người dùng.
- **Vận hành:** frontend production cổng 3000; backend Docker đã nạp lại `.env` để chuyển từ legacy sang native. Cổng dev 3002 vẫn không thuộc allowlist CORS hiện hành; không mở rộng allowlist.

## Phiên hiện tại — hạn mức thời gian và nguồn tư vấn (2026-10-16)

- **Mục tiêu:** giữ hội thoại khi khách chạm hạn mức và hiển thị đầy đủ nguồn cho câu tư vấn.
- **Đã tích hợp:** adapter giữ nguyên văn bản có VND/km/URL, source title và HTTP(S) URL từ backend qua khối Nguồn hiện có; gợi ý nhờ nhân viên qua send_message, giữ conversation_id.
- **Backend liên quan:** quota theo tài khoản/cửa sổ thời gian, thời điểm hồi hạn mức, FAQ tiếp tục hoạt động và bàn giao có xác nhận; nguồn catalog/RAG được đối chiếu registry. Không tự reset hoặc xóa chat.
- **File frontend:** src/services/backend-chat-service.ts, tests/chat-source.test.cjs, tasks/US-001-intake.md, tasks/US-014-grounded-numbers.md, specs/features.md, backlog và sprint-02.
- **Kiểm tra:** hai adapter tests, typecheck và production build đạt (22 routes). Chưa xác nhận deployment hoặc trình duyệt sau restart.
- **Quyết định:** dùng khối Nguồn và nút gợi ý hiện có, không thêm UI hoặc KPI giả định.

## Phiên hiện tại — khôi phục build đăng nhập/đăng ký (2026-10-15)

- **Mục tiêu:** phục hồi hai trang `/login`, `/register` theo visual auth đã chốt sau lần build backend.
- **Thực tế source:** hai route đã trỏ đến `AuthLayout` độc lập, form giữ luồng API/validation; AuthLayout và CSS đang có gradient xanh xám dịu, không header/footer navigation và bố cục vừa viewport.
- **Nguyên nhân trang lỗi sau build:** process `next start` cũ ở cổng 3000 dùng manifest cũ trong khi asset `.next` đã được thay bởi build mới, gây 404 một số JS/CSS. Đã build frontend production và khởi động lại server cổng 3000.
- **Kiểm tra:** build 19 routes đạt. Mở trực tiếp `/login` và `/register` trên cổng 3000; form và link chuyển route hiện đúng, không có header/footer navigation, cả hai vừa trong viewport 1280×720.
- **Giới hạn:** chưa thử nhập tài khoản thật hoặc submit vì mục tiêu là phục hồi/render giao diện.
- **Task:** [UX-010](tasks/UX-010-auth-page-restore.md).

## Phiên hiện tại — ẩn nút cài đặt trên navigation (2026-10-15)

- **Mục tiêu:** gỡ nút cài đặt chưa có chức năng khỏi header dùng chung.
- **Đã triển khai:** bỏ nút và import ảnh biểu tượng khỏi `PublicLayout`; giữ các mục khác.
- **File:** `src/shared/layouts/PublicLayout.tsx`, `specs/features.md`, `tasks/UX-009-hide-header-settings.md`, backlog, sprint plan và `WORK_STATUS.md`.
- **Kiểm tra:** `pnpm run typecheck` đạt.
- **Bước tiếp theo:** không còn.

## Phiên hiện tại — trang Điều khoản sử dụng (2026-10-14)

- **Mục tiêu:** thay link footer placeholder bằng điều khoản dùng đúng phạm vi nền tảng hiện tại.
- **Đã triển khai:** trang `/terms`, liên kết footer, điều khoản về tra cứu/tư vấn, dữ liệu/giá, AI/ước tính, liên hệ, tài khoản, thương hiệu và dịch vụ.
- **Cơ sở:** product vision hiện hành và đối chiếu Luật Thương mại điện tử 122/2025/QH15, Nghị định 248/2026/NĐ-CP, Luật Bảo vệ quyền lợi người tiêu dùng 19/2023/QH15. Không coi đây là xác nhận tuân thủ pháp lý.
- **Dữ kiện còn thiếu:** DaiDaiDi là thương hiệu; pháp nhân, trụ sở, email và quan hệ VinFast chưa xác nhận. Người dùng nói sẽ bổ sung pháp nhân sau.
- **File:** `src/app/terms/page.tsx`, `src/features/legal/TermsView.tsx`, `src/shared/layouts/PublicLayout.tsx`, `src/app/globals.css`, `specs/features.md`, `tasks/UX-007-terms-page.md`, backlog, sprint plan và `WORK_STATUS.md`.
- **Kiểm tra:** `pnpm run typecheck` và `pnpm run build` đạt (19 routes); build còn cảnh báo đã biết về hai lockfile ở root và `frontend/`.
- **Bước tiếp theo:** chờ bổ sung danh tính pháp lý/địa chỉ/email và xác nhận quan hệ VinFast; rà soát chuyên môn trước khi coi nội dung là bản điều khoản hoàn chỉnh.

## Phiên hiện tại — FAQ trang chủ (2026-10-14)

- **Mục tiêu:** thêm đích nội dung cho liên kết FAQ ở footer, dưới khu vực hỗ trợ.
- **Đã triển khai:** accordion 5 câu về tầm chạy, giá, sạc, thuê/đổi pin và bảo hành; footer trỏ đến `/#cau-hoi-thuong-gap`.
- **Nguồn chọn chủ đề:** registry FAQ hiện có; không có telemetry lượt hỏi thực tế, nên không gắn nhãn “được hỏi nhiều nhất”.
- **File:** `src/features/home/UserHomeView.tsx`, `src/shared/layouts/PublicLayout.tsx`, `src/app/globals.css`, `specs/features.md`, `tasks/UX-006-home-faq.md`, backlog, sprint plan và `WORK_STATUS.md`.
- **Kiểm tra:** `pnpm run typecheck` và `pnpm run build` đạt (18 routes); còn cảnh báo đã biết về hai lockfile ở root và `frontend/`.
- **Bước tiếp theo:** không còn phần code dang dở.

## Phiên hiện tại — menu lọc mẫu xe (2026-10-14)

- **Mục tiêu:** menu “Tất cả mẫu xe” không che tràn khung desktop.
- **Đã triển khai:** thay native select bằng menu có max-height 248px, cuộn nội bộ, lựa chọn chuột/chạm, mũi tên/Home/End, Escape và đóng khi bấm ngoài.
- **File:** `src/features/vehicles/VehicleCatalog.tsx`, `src/app/globals.css`, `specs/features.md`, `tasks/UX-005-model-filter-menu.md`, backlog, sprint plan và `WORK_STATUS.md`.
- **Kiểm tra:** `pnpm run typecheck` và `pnpm run build` đạt (18 routes); cảnh báo build về hai lockfile ở root và `frontend/` vẫn còn.
- **Bước tiếp theo:** không còn phần code dang dở.

## Phiên hiện tại — phân trang catalog xe (2026-10-14)

- **Mục tiêu:** tránh hiển thị toàn bộ 19 mẫu xe trên một trang dài.
- **Đã triển khai:** phân trang 6 xe/lượt, số trang và nút trước/sau; hiển thị dải kết quả; tìm kiếm/lọc trên toàn catalog và tự về trang đầu khi đổi bộ lọc.
- **File:** `src/features/vehicles/VehicleCatalog.tsx`, `src/app/globals.css`, `specs/features.md`, `tasks/UX-004-catalog-pagination.md`, backlog, sprint plan và `WORK_STATUS.md`.
- **Kiểm tra:** `pnpm run typecheck` và `pnpm run build` đạt (18 routes); cảnh báo build về hai lockfile ở root và `frontend/` vẫn còn.
- **Bước tiếp theo:** không còn phần code dang dở.

## Phiên hiện tại — khu vực Hỗ trợ trang chủ (2026-10-14)

- **Mục tiêu:** làm rõ mục “Hỗ trợ” ở footer và cho khách chọn kênh hỗ trợ.
- **Đã xong:** thêm `#ho-tro` bên dưới phần Chính sách bảo hành với ba lựa chọn: tư vấn AI (`/advisor`), gửi yêu cầu nhân viên liên hệ (`/deposit`) và gọi tổng đài CSKH VinFast; footer trỏ đến `/#ho-tro`.
- **File sửa:** `src/features/home/UserHomeView.tsx`, `src/shared/layouts/PublicLayout.tsx`, `src/app/globals.css`; đặc tả `specs/features.md`, task `tasks/UX-003-home-support.md`, backlog, sprint plan và `WORK_STATUS.md`.
- **Kiểm tra:** `pnpm run typecheck` và `pnpm run build` đạt (18 routes); build có cảnh báo sẵn có về hai lockfile ở root và `frontend/`.
- **Bước tiếp theo:** không còn phần code dang dở.

## Phiên hiện tại — thông số Evo và tinh gọn công cụ cửa hàng (2026-10-13)

- **Catalog:** adapter v4 dùng cùng một cấu hình cho tầm hoạt động, dung lượng và số pin. Grand Premia hiển thị 262 km / 4,8 kWh / cấu hình 2 pin; Evo Lite hiển thị 165 km / 3,0 kWh / cấu hình 2 pin. Số pin đi kèm giá bán vẫn giữ riêng ở `sales.included_battery_count`.
- **Cửa hàng:** bỏ lọc tên/địa chỉ và toolbar di chuyển/xem tất cả; thêm hai link Google Maps không API key để tìm trạm sạc/trạm đổi pin, ưu tiên điểm người dùng đã chọn. Mobile giữ cuộn trang một ngón; desktop vẫn kéo bản đồ được.
- **Tiles:** giới hạn tối đa hai request upstream đồng thời sau khi đo được burst gây `UND_ERR_CONNECT_TIMEOUT`/`ECONNRESET`; không thêm retry, không đổi TLS/attribution/cache/header. Browser sau sửa tải đủ nền và không còn notice ở 360/390/430/844×390/1366.
- **Nhãn:** hai nút công cụ chi phí và trả góp đổi thành “Ước tính chi phí”.
- **Kiểm chứng:** API thật trả đúng hai cấu hình xe và bốn cửa hàng; browser thật đạt zoom, kéo, ghim/popup, chọn điểm/gần nhất và responsive; test frontend 10/10, typecheck/build đạt. Bộ test Python liên quan khác đạt 30 test; 8 test cost có sẵn vẫn lỗi do `VehicleDataRepository` bị comment và reader còn trỏ dataset legacy đã bị xóa, ngoài phạm vi thay nhãn lần này.

## Phiên hiện tại — kiểm chứng và sửa dứt điểm `/stores` (2026-10-10)

- **Nguyên nhân nền xám đã tái hiện trên máy:** DNS mặc định (`192.168.1.1`, cùng DNS ISP `210.245.1.253/.254`) trả `tile.openstreetmap.org` về `127.0.0.1` và `::1`. Node 24 báo `TypeError: fetch failed`, cause `ECONNREFUSED 127.0.0.1:443`; endpoint Next trả 504 `tile_network`. DNS công cộng trả đúng Fastly nhưng TLS trực tiếp đến bốn IP Fastly bị reset, nên chỉ đổi resolver không đủ.
- **Sửa kết nối:** upstream cố định chuyển sang `https://tile.openstreetmap.de`, máy chủ cộng đồng OSM không cần API key; giữ HTTPS/certificate verification, User-Agent P148, Referer đã bỏ query/hash, attribution OSM, validation PNG, cache/ETag/Last-Modified và không gửi cache-bypass. 403/429/5xx giữ status riêng; lỗi transport log đầy đủ `name/message/code/errno/syscall/address/port` và cause lồng nhau.
- **Sửa zoom tràn:** canvas ngoài Leaflet nay tạo clip/paint/stacking boundary (`overflow: hidden`, `contain: paint`, `isolation: isolate`); map cũng clip và cô lập stacking context. ResizeObserver/window resize được gom theo animation frame rồi `invalidateSize` + refit, tránh chuỗi resize làm pane/marker lệch khi đổi chiều.
- **Kiểm chứng:** Node gọi `/map-tiles/12/3251/1798` trả HTTP 200, `image/png`, 24.531 bytes, chữ ký PNG hợp lệ, cache public và ETag. Trình duyệt thật hiển thị nền, bốn ghim và attribution; zoom +/- lặp, kéo chuột, chọn ghim/popup, chọn điểm, gần nhất và URL Google Maps có origin đều đạt. Viewport 360, 390, 430, landscape 844×390 và laptop 1366×768 không có cuộn ngang/nền trắng/lệch ghim; canvas luôn clip. `pnpm run test:stores` 8/8, typecheck và build 18 routes đạt; `git diff --check` đạt.
- **Giới hạn:** các kích thước mobile được kiểm bằng viewport trình duyệt trên máy này, chưa phải thiết bị vật lý; không xin GPS thật. Tile server cộng đồng vẫn best-effort, không có SLA. Không sửa backend/data_v4/Agent.
- **File lượt này:** `src/lib/map-tiles.ts`, `src/features/stores/StoreMap.tsx`, `src/app/globals.css`, `tests/store-map.test.cjs`; cập nhật `WORK_STATUS.md`, `specs/features.md`, `tasks/US-012-stores.md`, `planning/backlog.md`, `planning/sprints/sprint-02.md`, `docs/stores-map-fix.md`.

## Phiên hiện tại — sửa lỗi nền bản đồ và định vị (2026-10-10)

- **Mục tiêu:** xử lý nền map trống và báo sai “chưa cấp quyền” sau phản hồi của người dùng; giữ mobile/data_v4 và ngoài luồng Agent.
- **Đã xong:** ảnh theo viewport qua endpoint cùng origin Next, định danh/Referer/cache/revalidate OSM đúng quy định; chẩn đoán HTTP/error code. Không đổi provider hoặc dùng tiles offline. Geolocation phân loại secure context/API/policy/code/quyền thực, theo dõi thay đổi quyền, bỏ callback cũ.
- **File sửa/tạo:** `src/features/stores/StoreMap.tsx`, `StoresView.tsx`, `browser-location.ts`; `src/lib/map-tiles.ts`; `src/app/map-tiles/[z]/[x]/[y]/route.ts`; `tests/store-map.test.cjs`; `package.json` (script test); `specs/features.md`, `tasks/US-012-stores.md`, `planning/backlog.md`, `planning/sprints/sprint-02.md`, `docs/stores-map-fix.md`, `WORK_STATUS.md`.
- **Kiểm tra:** 7 test groups PASS (cache/304/transport/errors/quyền/policy); DOM/Leaflet/StrictMode regression và ma trận định vị PASS. Typecheck/build PASS 18 routes. Next production HTTP trả PNG bản đồ Hà Nội thật 256×256/43.493 bytes, kiểm input lỗi HTTP400 đạt.
- **Quyết định:** route `/map-tiles/*` đến frontend, tránh `/api` thường được reverse proxy đến backend. Không có dependency mới hoặc thay đổi dữ liệu/backend.
- **Giới hạn:** thiếu status mạng máy nhóm nên chưa kết luận nguyên nhân nền trống trên máy đó; chưa GPS thật/browser điện thoại thật. Quyền website granted không đảm bảo OS/browser cung cấp vị trí. Server frontend cần truy cập OSM, không cam kết sửa upstream outage/block.
- **Đang làm:** không còn code dang dở; gói vá frontend đã sẵn sàng bàn giao.
- **Bước tiếp theo:** nhóm chép frontend từ gói vá, restart frontend, xem `/stores`; nếu có lỗi request cùng origin trả status/error rõ để chẩn đoán.

## Phiên hiện tại — cửa hàng trên web điện thoại (2026-10-10)

- **Mục tiêu:** người dùng xác nhận web điện thoại là giao diện chính. Sửa trang cửa hàng theo hai ảnh cung cấp và vùng chạm header chung.
- **Đã hoàn thành:** thứ tự DOM controls → map → danh sách; desktop vẫn hai cột. Mobile tiêu đề gọn, input 16px/48px, nút định vị hai cột, map 240–320px theo chiều cao màn hình, thẻ có gọi/chỉ đường ≥44px và phone riêng. Nút title/chọn điểm đưa map vào khung nhìn, tôn trọng reduced motion.
- **Bản đồ:** mặc định không kéo bằng một ngón trên điện thoại để cuộn trang; bật Di chuyển bản đồ khi cần. Nút zoom/marker 44px, resize refit ghim, không bật popup che map trên điện thoại. Notice ngoài canvas, có retry tiles; trạng thái lỗi được xóa khi tải lại thành công. Không đổi provider từ ảnh chụp thiếu log mạng.
- **File sửa:** `src/features/stores/StoresView.tsx`, `src/features/stores/StoreMap.tsx`, `src/app/globals.css`, `specs/product-vision.md`, `specs/features.md`, `tasks/US-012-stores.md`, `tasks/US-027-responsive.md`, `planning/backlog.md`, `planning/sprints/sprint-02.md`, `WORK_STATUS.md`; tài liệu mới `docs/stores-mobile-update.md`.
- **Kiểm tra:** typecheck/build PASS (18 routes). DOM + Leaflet thật PASS controls trước map, tám action links, chọn pin/list, filter, origin/location denial, API retry/stale, tile retry/recovery, StrictMode cleanup. MatchMedia/kích thước DOM giả lập 320/360/375/390/416/430 và desktop 1024 kiểm chứng chế độ kéo/resize; không phải kiểm chứng pixel layout hoặc GPS thật.
- **Giới hạn:** browser kiểm tra không kết nối được localhost của môi trường; chưa có screenshot bản mới trên trình duyệt/điện thoại thật. Nền map lỗi trong ảnh nhóm chưa đủ log để phân biệt mạng/server/extension. Nút retry xử lý thử tải lại, không đảm bảo sửa được nguyên nhân mạng.
- **Đang làm:** không còn phần code dang dở; gói Maps mobile/data_v4 đã sẵn sàng bàn giao.
- **Bước tiếp theo:** nhóm áp dụng ZIP, restart frontend/backend, kiểm tra /stores ở điện thoại thật. Tính năng cửa hàng vẫn dùng `data_v4/operational/dealer_locations.json` qua API/tool đã đồng bộ trước đó.

## Cập nhật cùng phiên — dữ liệu Maps chỉ dùng data_v4

- Theo xác nhận của người dùng, Maps dùng duy nhất `data_v4/operational/dealer_locations.json`.
- Đồng bộ reader `/stores`, tool gần nhất, seed cửa hàng và Docker volume `./data_v4:/app/data_v4:ro`.
- Gói có `update_maps_data_v4.py`: cập nhật đúng literal/volume trong các file backend hiện tại và giữ bản sao `.before-maps-data-v4.bak`; tránh chép toàn bộ catalog/seed/compose từ ZIP cũ lên bản backend đã sửa của nhóm.
- Kiểm tra khi dataset cũ không tồn tại: reader catalog trả đủ bốn điểm, tool trả đủ bốn và cùng ID. Unittest đạt; script chạy lại không đổi gì. Không chạy lại frontend build vì không đổi code UI so với bản Maps đã đạt build.

## Phiên hiện tại — bản đồ cửa hàng (2026-10-10)

- **Mục tiêu:** US-012, Leaflet + OpenStreetMap + Google Maps chỉ đường cho bốn đại lý Huy Hiệu ở Hà Nội; ngoài phạm vi Agent.
- **Đã hoàn thành:** tải toàn bộ cửa hàng từ API khi mở trang; bốn ghim có tọa độ đối chiếu; chọn ghim/danh sách; lọc tên/địa chỉ không dấu; định vị chủ động và chọn điểm trên bản đồ; gọi tool gần nhất; nút gọi điện/chỉ đường; trạng thái API lỗi/từ chối vị trí/tile lỗi, retry và bỏ kết quả request cũ.
- **Đang làm:** không còn hạng mục code dang dở; chờ nhóm áp dụng gói và chạy trên máy/deploy hiện tại.
- **File code/config:** `src/features/stores/StoresView.tsx`, `src/features/stores/StoreMap.tsx` (mới), `src/features/stores/store-utils.ts` (mới), `src/app/globals.css`, `package.json`, `pnpm-lock.yaml`. Phần backend/data thuộc cùng US: `../src/tools/store_locator.py`, `../data_v4/operational/dealer_locations.json` (mới trong ZIP nguồn), `../tests/test_tools/test_store_locator_dataset.py` (mới).
- **File tài liệu:** `WORK_STATUS.md`, `specs/features.md`, `tasks/US-012-stores.md`, `planning/backlog.md`, `planning/sprints/sprint-02.md`; bàn giao ở `../reports/stores-map-update.md` và `HUONG_DAN_CAP_NHAT_MAPS.md` trong gói cập nhật.
- **Quyết định:** không tích hợp Google Maps API/Places/Geocoding; Google chỉ nhận URL chỉ đường khi người dùng bấm link. OSM standard tiles tải theo viewport, có attribution và cache trình duyệt mặc định. Không tải trước/offline, không API key. Địa chỉ/điện thoại/giờ theo trang đại lý, tọa độ đối chiếu Google Maps. Khoảng cách đường chim bay, không trạng thái mở cửa trực tiếp.
- **Kiểm tra:** `pnpm run typecheck`, `pnpm run build` đạt (18 routes); hai regression tests dữ liệu/tool đạt. DOM với Leaflet thật đạt chọn điểm/ghim, lọc, vị trí giả lập và từ chối, retry/lỗi, stale response và cleanup StrictMode. Không dùng vị trí thật của người dùng trong QA.
- **Giới hạn:** chưa chạy toàn bộ app backend hoặc kiểm tra giao diện bằng trình duyệt với API/deploy thật; ZIP nguồn thiếu `src/services`, không tự khôi phục vì người dùng đã sửa backend. OSM tiles best-effort, không SLA. Geolocation cần HTTPS/localhost; khi bị từ chối dùng chọn điểm.
- **Bước tiếp theo:** sao chép đúng file theo gói, cài dependency frontend rồi chạy `run.ps1`; kiểm tra `/stores` trên máy nhóm.

## Ảnh 19 mẫu xe — 2026-10-10

- **Mục tiêu:** đưa ảnh nhóm cung cấp vào từng mẫu, xem bằng ‹ › hoặc vuốt; chỉ frontend.
- **Đã xong:** ánh xạ 19 ID với 195 WebP; chọn ảnh toàn xe làm ảnh đầu; gallery dùng chung cho thẻ xe và trang chi tiết; trang chủ bỏ nhãn ô tô VF 5/7/9, dùng xe trong catalog và gallery thật.
- **Đang làm:** không còn phần mã đang sửa; chuẩn bị gói cập nhật.
- **File:** `src/lib/vehicle-images.ts` (mới), `src/shared/ui/VehicleVisual.tsx`, `src/features/home/UserHomeView.tsx`, `src/app/globals.css`, `public/images/motorbikes/**` (195 ảnh mới), `specs/features.md`, `tasks/US-002-catalog-source.md`, `planning/backlog.md`, `planning/sprints/sprint-02.md`, `WORK_STATUS.md`.
- **Quyết định:** không thêm dependency; giữ ảnh gốc, phục vụ qua Next public; ánh xạ bằng ID, không ghép mờ theo tên; các nút ảnh ngoài link mở chi tiết; gallery trong thẻ chặn cử chỉ lan sang carousel danh sách.
- **Kiểm tra:** `npm run typecheck` PASS; `npm run build` PASS (18 routes); 19/19 ID và 195/195 ảnh tồn tại/giải mã được/khớp SHA-256 với ảnh nhóm gửi. QA component trong DOM kiểm tra chuyển/quay vòng, swipe ngang/dọc/hủy, bàn phím, không kích hoạt carousel ngoài, đổi mẫu reset và lỗi ảnh đều PASS.
- **Giới hạn:** chưa kiểm tra trực quan và cử chỉ trên thiết bị thật: trình duyệt kiểm tra không truy cập được localhost của môi trường chạy. ZIP dự án thiếu một số module/dataset backend; không sửa backend. Chưa deploy website.
- **Tiếp theo:** nhóm áp dụng gói cập nhật, build/redeploy frontend và xem lại trên điện thoại.

## Nối data v3 và loại mock frontend (2026-09-30)

- **Mục tiêu hiện tại:** nối backend tới catalog/RAG/operational data v3, đưa các trang frontend sang API và bỏ dữ liệu/đăng nhập demo.
- **Đã hoàn thành:** audit luồng hiện có; xác định catalog đã có JSON service nhưng thiếu HTTP API, RAG/operational policies còn chưa vào graph, và UI còn mock xe/tài khoản/workflow.
- **Đang làm:** triển khai endpoints/repository dùng file data v3 và thay các service mock trong frontend; giữ chính sách dữ liệu có nguồn và hiển thị lỗi thật khi API không khả dụng.
- **File đã sửa/tạo:** đang triển khai; sẽ cập nhật sau khi chốt từng luồng.
- **Quyết định quan trọng:** không dùng fallback mock khi fetch lỗi; không tuyên bố có dữ liệu/API nếu backend chưa có contract; lộ trình cập nhật DB sẽ đồng bộ snapshot, không để seed bỏ qua record tồn tại.
- **Lỗi/vấn đề còn tồn tại:** chưa chạy backend tích hợp; cần xác minh sau khi thay đổi xong.
- **Bước tiếp theo:** thêm catalog/RAG/data endpoints và APIs cần cho account/leads, thay frontend dependencies khỏi mock, chạy typecheck/build và kiểm tra backend có thể.
## Tích hợp API backend vào frontend (2026-09-30)

- **Mục tiêu hiện tại:** nối chat, tính chi phí, trả góp và tìm điểm bán với API backend để bỏ kết quả demo ở các luồng này.
- **Đã hoàn thành:** thêm `/api/v1/tools/cost/profiles`, `/tools/cost/estimate`, `/tools/installment/estimate`, `/tools/stores/nearby`; nối UI chi phí/trả góp/cửa hàng tới các endpoint và hiển thị lỗi thay vì âm thầm dùng dữ liệu giả; đổi chat mặc định sang `POST /api/v1/chat` JSON, gửi nhu cầu đã nhập kèm câu hỏi và không hiển thị trường `analysis` nội bộ.
- **Đang làm:** đã hoàn tất thay đổi và kiểm tra frontend; chưa có backend đang chạy để xác minh tích hợp qua HTTP.
- **File đã sửa/tạo:** `src/api/endpoints/calculators.py`, `src/api/routes.py`, `frontend/src/services/proposed-api.ts`, `frontend/src/services/backend-chat-service.ts`, `frontend/src/features/consultation/ConsultationExperience.tsx`, `frontend/src/features/finance/CostCalculator.tsx`, `frontend/src/features/purchase/InstallmentView.tsx`, `frontend/src/app/installment/page.tsx`, `frontend/src/features/stores/StoresView.tsx`, cùng tool T011/T014 và test ở mục bên dưới.
- **Quyết định quan trọng:** giữ endpoint mới tách riêng dưới `/tools`; giá trả góp do người dùng nhập vì API vehicle catalog chưa tồn tại; cửa hàng cần tọa độ do chưa có tìm kiếm theo địa chỉ/geocoding; chi phí chọn từ hồ sơ thực có trong data. Chat gọi API JSON một lượt, không giả vờ SSE.
- **Kiểm tra:** `pnpm run typecheck` đạt; `pnpm run build` đạt (22 trang); `git diff --check` đạt. Chưa có xác minh HTTP thực tế vì backend không chạy/không có cấu hình kết nối; Python runtime `python` không có trong PATH nên chưa compile/import endpoint backend.
- **Lỗi/vấn đề còn tồn tại:** backend chưa có API catalog, lead trả góp, store search bằng địa chỉ, hội thoại bền vững/SSE, nên các phần đó chưa được nối. Các luồng đặt cọc, login/đăng ký và staff vẫn còn mock/demo. Endpoint mới chưa được smoke test với server.
- **Bước tiếp theo:** chạy backend và frontend với `NEXT_PUBLIC_API_BASE_URL` trỏ backend, smoke test bốn endpoint; sau đó tích hợp API catalog/lead và luồng chat SSE khi backend có contract.
## Kết nối frontend với backend/data package mới (2026-09-30)

- **Mục tiêu hiện tại:** bỏ mock frontend và dùng API backend hiện có đọc data package mới.
- **Đã hoàn thành:** catalog/detail/compare, trang chủ/campaigns, chat JSON, đăng nhập/đăng ký, tài khoản/lịch sử leads, staff queue, tư vấn mua, trả góp, chi phí, cửa hàng/dịch vụ đều dùng service API; lỗi API không fallback fixture. Xóa demo data/service, form vào vai, ảnh Xe X và chỉnh copy/spec/README theo tích hợp.
- **Đang làm:** smoke test xong; frontend và backend local đang chạy để tiếp tục xem.
- **File đã sửa/tạo:** `src/**`, `public/images/xe-x-*.png` (xóa), `.env.example`, `README.md`, `specs/**`, `planning/backlog.md`, `tasks/TECH-001-backend-data-integration.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** `NEXT_PUBLIC_API_BASE_URL` là cấu hình duy nhất; data chỉ qua API; chat stateless JSON; staff role và lead trạng thái nằm ở backend; không có fallback demo.
- **Kiểm tra:** `pnpm run typecheck` và `pnpm run build` đạt (18 routes); 14 trang frontend trả HTTP 200; trình duyệt đã xác nhận homepage nạp xe/campaigns từ API, catalog nạp 10 xe và cost nạp 15 cấu hình. CORS, chat, calculators, auth và customer lead persistence qua smoke test backend SQLite tạm; request lead không token bị 401 và đăng ký role staff bị chặn.
- **Lỗi/vấn đề còn tồn tại:** chưa thử staff queue với tài khoản staff hợp lệ; chưa xác minh PostgreSQL/deploy. Chat chưa có conversation history/streaming. Frontend hiện chạy với process env, không tạo `.env.local`.
- **Bước tiếp theo:** frontend xem ở `http://localhost:3000`; Swagger ở `http://localhost:8000/docs`; sau khi xem xong có thể dừng server.

# WORK_STATUS

## Phiên hiện tại — ràng buộc email và mật khẩu đăng ký (2026-10-15)

- **Phát hiện:** form frontend trước đây chỉ chặn mật khẩu dưới 6 ký tự; backend chỉ yêu cầu tối thiểu 8 ký tự. Vì vậy `12345678` được chấp nhận. Email chỉ được kiểm tra theo cú pháp email chung.
- **Đã triển khai:** đăng ký chỉ nhận Gmail `@gmail.com` với tên 6–30 chữ/số/dấu chấm, không có dấu chấm liên tiếp và không chấm ở đầu/cuối. Mật khẩu phải dài 8–128 ký tự, có chữ hoa, chữ thường, số và ký tự đặc biệt. Cùng chính sách được kiểm tra ở frontend và backend; luồng đăng nhập không đổi.
- **Kiểm tra:** frontend typecheck/build đạt, cú pháp Python đạt. Sau khi restart backend, ba POST đăng ký kiểm tra đều bị từ chối HTTP 422 như mong muốn: mật khẩu `12345678`, email ngoài Gmail và tên Gmail ngắn hơn 6 ký tự. Không tạo tài khoản trong các kiểm tra này.
- **Lưu ý tiêu chuẩn:** tổ hợp chữ hoa/chữ thường/số/ký tự đặc biệt là chính sách sản phẩm theo yêu cầu; NIST hiện khuyên không áp đặt quy tắc tổ hợp này và khuyến nghị mật khẩu dài hơn, kèm chặn mật khẩu phổ biến/bị lộ.

## Phiên hiện tại — gửi tiếp yêu cầu tư vấn mua xe (2026-10-15)

- **Nguyên nhân:** sau khi tạo lead thành công, `/deposit` thay nút submit bằng thông báo; không còn thao tác gửi tiếp cho tới khi mount lại trang.
- **Đã triển khai:** giữ xác nhận có ID và liên kết lịch sử. Hai dropdown bắt đầu ở “Chọn mẫu xe” và “Chọn điểm bán”; cả hai đều bắt buộc, kể cả khi mở từ trang chi tiết xe. “Tạo yêu cầu mới” reset hai lựa chọn, giữ họ tên/số điện thoại và cuộn về đầu trang. Submit thiếu một trong hai báo lỗi và không gọi API.
- **File:** `src/features/purchase/DepositView.tsx`, `specs/features.md`, `tasks/UX-012-repeat-purchase-request.md`, backlog, sprint plan, `WORK_STATUS.md`.
- **Kiểm tra:** `pnpm run typecheck` và `pnpm run build` đạt (19 route); `/deposit` trả HTTP 200; `git diff --check` đạt. Kiểm tra tương tác trình duyệt có mock API chưa hoàn tất do test runner bị treo khi chờ request.
- **Task:** [UX-012](tasks/UX-012-repeat-purchase-request.md).

## Phiên hiện tại — tách trang lịch sử khỏi hồ sơ tài khoản (2026-10-15)

- **Mục tiêu:** `/history` chỉ hiển thị lịch sử yêu cầu, không dùng bố cục hồ sơ/tổng quan.
- **Đã triển khai:** route dùng `HistoryView` riêng, dùng lại cache/backend leads hiện có; bỏ sidebar, lời chào hồ sơ, badge đăng nhập và shortcut tác vụ khỏi trang lịch sử. Khi chưa đăng nhập hiển thị lời nhắc đăng nhập; khi không có dữ liệu hiển thị trạng thái rỗng gọn.
- **File:** `src/app/(public)/history/page.tsx`, `src/features/history/HistoryView.tsx`, `src/app/globals.css`, `specs/features.md`, `tasks/UX-011-history-page.md`, backlog, sprint plan, `WORK_STATUS.md`.
- **Kiểm tra:** `pnpm run typecheck`, `pnpm run build` và `git diff --check` đạt. Production `/history` trả 200; kiểm tra với mock leads và không đăng nhập xác nhận tiêu đề/danh sách, link đăng nhập và không có sidebar hồ sơ, lời chào hay shortcut. Không phát sinh lỗi trình duyệt.
- **Task:** [UX-011](tasks/UX-011-history-page.md).

## Quét T007/T013 theo workbook Build phase (2026-09-30)

- **Mục tiêu hiện tại:** rà toàn bộ yêu cầu giao diện T007/T013 và đối chiếu code; hoàn thiện phần thiếu mà không thay đổi contract/API chưa được xác nhận.
- **Đã hoàn thành:** đọc workbook các tab Backlog, Đặc tả tính năng và User Story cùng quy ước frontend; xác nhận T013 dùng mock cho đến T016. Đối chiếu scaffold Next.js, mock catalog/chat, login theo vai trò, quick reply, recommendation card, loading/error và tìm thấy thiếu stream hiển thị.
- **Đang làm:** hoàn tất rà diff; không còn phần frontend đang sửa.
- **File đã sửa/tạo:** `src/services/chat-service.ts`, `src/services/mock-chat-service.ts`, `src/features/consultation/ConsultationExperience.tsx`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** giữ adapter API thật ngoài phạm vi vì backend SSE chưa có; gắn nhãn rõ stream giả lập, có timeout 8 giây và giữ đường fallback `sendMessage` cho adapter cũ.
- **Kiểm tra:** `pnpm run typecheck` và `pnpm run build` đạt (22 trang). Tab localhost không mở được vì không có dev server; chưa xác minh trực quan trạng thái đang stream.
- **Lỗi/vấn đề còn tồn tại:** stream hiện là giả lập bằng mock, không phải SSE server; backend SSE chờ T016. T007 đã có scaffold và mock service nhưng mock chạy trong process frontend, không có mock server riêng.
- **Bước tiếp theo:** sau khi backend chốt và triển khai contract SSE ở T016, thêm adapter thật qua `ChatService` rồi kiểm tra luồng trên trình duyệt.

## Triển khai theo Build phase và anchor link UI (2026-09-29)

- **Mục tiêu hiện tại:** chỉnh frontend theo Build phase và bổ sung anchor link cho UI, chỉ sửa trong `frontend/`.
- **Đã hoàn thành:** người dùng xác nhận ưu tiên P0 và muốn cả anchor trong trang lẫn liên kết sang trang từ chat; cập nhật spec/task/backlog/sprint; truyền điều kiện sạc sang trang chi phí; thêm liên kết ngữ cảnh cho câu trả lời chat và các anchor đích. Typecheck và production build đạt (22 trang). Trên UI local, đã đi qua bốn câu hỏi, thấy link `#needs-summary`, click link chi phí nhận đúng km/ngày và điều kiện sạc, click link thông số xe tới `#specifications` và xác nhận đích ở gần 90px dưới header; console không có warning/error.
- **Đang làm:** không còn phần P0 đang triển khai trong lượt này.
- **File đã sửa/tạo:** `WORK_STATUS.md`, `specs/frontend-mvp.md`, `tasks/US-006-cost.md`, `tasks/US-027-responsive.md`, `planning/backlog.md`, `planning/sprints/sprint-02.md`, `src/services/chat-service.ts`, `src/services/mock-chat-service.ts`, `src/lib/demo-chat.ts`, `src/features/consultation/ConsultationExperience.tsx`, `src/features/finance/CostCalculator.tsx`, `src/features/vehicles/VehicleCatalog.tsx`, `src/app/vehicles/[id]/page.tsx`, `src/features/comparison/VehicleCompareView.tsx`, `src/app/globals.css`.
- **Quyết định quan trọng:** chỉ sửa P0 và liên kết chat được yêu cầu; không tự đặt biểu giá theo nơi sạc khi chưa có nguồn, để khách nhập giá áp dụng; Build phase là nguồn yêu cầu; không sửa ngoài `frontend/`.
- **Lỗi/vấn đề còn tồn tại tại mốc này:** P1 so sánh, xác nhận bàn giao, Q&A và mapping US-028 được xử lý ở mục tiếp theo. Catalog/chat vẫn là demo; chưa đo mạng 4G hoặc kiểm tra riêng viewport 390px.
- **Bước tiếp theo tại mốc này:** xử lý phần P1 có thể hoàn thiện trong frontend.

## Tiếp tục phần còn lại theo Build phase (2026-09-29)

- **Mục tiêu hiện tại:** hoàn thiện các phần còn lại có thể làm trong frontend demo, chỉ trong `frontend/`.
- **Đã hoàn thành:** bảng so sánh nhận các mẫu xe được gợi ý hoặc nhắc đến; chat về chính sách không suy đoán khi thiếu nguồn; handoff hiển thị tóm tắt và yêu cầu xác nhận trước khi lưu; lập task US-029 và sửa mapping US-028, chuyển lối vào demo sang UX-001. UI local đã xác nhận bảng giữ Xe X City/Flow, policy fallback không bịa điều kiện, khách xem/xác nhận rồi mới mở trang nhân viên; bản tóm tắt hiện đúng tại `/staff`.
- **Đang làm:** không còn mục frontend khả thi đang triển khai.
- **File đã sửa/tạo:** `src/features/comparison/VehicleCompareView.tsx`, `src/lib/demo-chat.ts`, `src/features/consultation/ConsultationExperience.tsx`, `src/app/globals.css`, `tasks/US-005-compare.md`, `tasks/US-026-handoff-summary.md`, `tasks/US-029-policy-qa.md`, `tasks/UX-001-demo-access.md` (đổi tên), `tasks/README.md`, `specs/features.md`, `specs/frontend-full-flow.md`, `planning/frontend-full-flow.md`, `planning/backlog.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** không tạo nội dung chính sách khi thiếu tài liệu chính thức; US-028 thuộc phần eval AI/backend theo Build phase, lối vào demo frontend là UX-001; không chỉnh ngoài frontend.
- **Kiểm tra:** `pnpm run typecheck`, `pnpm run build` đạt; build tạo 22 trang. Trình duyệt local xác nhận so sánh giữ mẫu xe (cả một hoặc nhiều mẫu), fallback chính sách không kết luận khi thiếu nguồn, tóm tắt handoff hiện trước khi xác nhận và bản đã xác nhận xuất hiện trên `/staff`; console không có lỗi/warning. `git diff --check` đạt.
- **Lỗi/vấn đề còn tồn tại:** Q&A chính sách đầy đủ chờ nguồn chính thức và contract/backend citation; đăng nhập, hàng đợi và handoff thật vẫn cần auth/API backend. Chưa đo mạng 4G hoặc viewport 390px trong lượt này.
- **Bước tiếp theo:** chờ tài liệu/API được nhóm xác nhận để nối nguồn chính sách và nghiệm thu các luồng vận hành.

## Review theo Build phase (2026-09-29)

- **Mục tiêu hiện tại:** review frontend theo Brief, PRD, workbook User Story và wireframe mới trong Build phase.
- **Đã hoàn thành:** đối chiếu mã nguồn các luồng chính và ba wireframe; `pnpm run typecheck` và `pnpm run build` đạt. Xác định khoảng cách về chi phí theo nơi sạc, so sánh giữ ngữ cảnh, Q&A có nguồn, bàn giao vai trò và mã US-028.
- **Đang làm:** đã hoàn tất review, chuẩn bị báo cáo cho người dùng.
- **File đã sửa/tạo:** chỉ `WORK_STATUS.md` trong frontend; không sửa mã nguồn.
- **Quyết định quan trọng:** không xem mock Xe X là catalog chính hãng hay bản bàn giao trong sessionStorage là HITL thật; workbook Build phase hiện liệt kê US-028 là tự động eval, xung đột với task US-028 demo-access trong frontend.
- **Lỗi/vấn đề còn tồn tại:** cần đối chiếu với backend và nguồn dữ liệu thật trước khi nghiệm thu chức năng production; chưa thực hiện kiểm tra trực quan trên trình duyệt/mạng 4G.
- **Bước tiếp theo:** báo cáo review, rồi triển khai các sửa đổi được ưu tiên nếu người dùng yêu cầu.

## Phiên hiện tại — commit frontend theo chức năng (2026-09-28)

- **Mục tiêu hiện tại:** chia các thay đổi trong `frontend/` thành commit local riêng theo nhóm trang/chức năng trên branch `NguyenMinhHien`; không push để người dùng xem trước.
- **Đã hoàn thành:** tạo commit cho scaffold/UI dùng chung, catalog/chi tiết xe, trang chủ, tư vấn demo, so sánh/chi phí, trả góp/đặt cọc, cửa hàng, tài khoản/lịch sử, trang nhân viên, trang advisor và tài liệu/spec/plan.
- **Đang làm:** không còn phần nào đang commit.
- **File đã sửa/tạo:** chỉ nội dung `frontend/`, chia theo các commit vừa tạo.
- **Quyết định quan trọng:** giữ commit messages ngắn, bằng tiếng Anh và theo chức năng; chỉ local commits, tuyệt đối chưa push.
- **Lỗi/vấn đề còn tồn tại:** chưa chạy test/build trong lượt commit này; `frontend/src/app/advisor/page.tsx` được tách thành commit bổ sung sau khi phát hiện còn sót khỏi nhóm tư vấn.
- **Bước tiếp theo:** xem danh sách bằng `git log --oneline origin/main..NguyenMinhHien`; sau khi duyệt mới quyết định có push hay chỉnh sửa commit.

## Phiên hiện tại — tách ChatService frontend (2026-09-28)

- **Mục tiêu hiện tại:** tách luật hội thoại demo khỏi React component, giữ một `ChatService` làm điểm thay adapter khi API backend được thống nhất.
- **Đã hoàn thành:** định nghĩa interface/kiểu lượt chat riêng trong `src/services/chat-service.ts`; chuyển hành vi demo vào `src/services/mock-chat-service.ts`. Component nhận service qua props, gọi `sendMessage` và hiển thị profile/replies/trạng thái echo. Di chuyển lời chào, placeholder và gợi ý nhập sang service. Cập nhật tài liệu kiến trúc và contract.
- **Đang làm:** chưa có hạng mục còn dang dở.
- **File đã sửa/tạo:** `src/services/chat-service.ts`, `src/services/mock-chat-service.ts` (mới), `src/features/consultation/ConsultationExperience.tsx`, `docs/frontend-architecture.md`, `specs/api-contracts.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** giữ nguyên hành vi demo; không triển khai API adapter hay chốt schema/stream chưa được backend xác nhận. Component nhận `ChatService` qua props để có thể thay adapter.
- **Lỗi/vấn đề còn tồn tại:** chưa chạy typecheck/build trong lượt này; API backend chat hiện trả JSON `response/analysis`, chưa khớp đề xuất SSE. Nhánh Git và các thay đổi đã stage trước đó chưa được commit/push.
- **Bước tiếp theo:** chốt schema, conversation ID, lỗi và SSE với backend trước khi viết adapter API; sau đó có thể thay service mà không chuyển luật hội thoại vào UI.

## Trạng thái phiên trước

- **Mục tiêu hiện tại:** theo dõi thời gian tải lần đầu và lần quay lại ở `pnpm dev` trên `http://localhost:3000`; các cảnh báo cuộn trang đã xử lý. Chỉ sửa `frontend/`.
- **Đã hoàn thành:** xem trực tiếp màn đăng nhập VinFast, trang tài khoản và lịch sử của phiên đã đăng nhập, trang chi tiết xe, đặt xe và tính chi phí. Cập nhật spec/plan và task riêng theo User Story. Thêm bốn ảnh xe Xe X nguyên gốc; làm lại trang chủ, đăng nhập/đăng ký, tài khoản/lịch sử, chi tiết xe, yêu cầu cọc, tính chi phí và liên kết tài khoản trên header. Các luồng tư vấn, so sánh, trả góp, cửa hàng, nhân viên demo có từ lượt trước vẫn giữ.
- **Đang làm:** đã hoàn tất sửa và kiểm tra cảnh báo cuộn trang; dev server vẫn phục vụ trên cổng 3000.
- **File đã sửa/tạo:** lượt này sửa `src/app/globals.css`, `src/shared/layouts/PublicLayout.tsx`, `specs/frontend-mvp.md`, `tasks/US-027-responsive.md`, `planning/sprints/sprint-02.md` và `WORK_STATUS.md`. Các chỉnh sửa cache trong `next.config.ts`/`.gitignore`/`README.md` là từ lượt trước; Next.js đã bổ sung `.next-dev/types/**/*.ts` vào `tsconfig.json`.
- **Quyết định quan trọng:** giữ tên, giá, thông số Xe X demo; học bố cục VinFast nhưng dùng ảnh và thương hiệu riêng. Nút đăng nhập demo dẫn `/account`; email/mật khẩu chờ API. Không sao chép thông tin tài khoản VinFast của người dùng. Ảnh xe tạo riêng, không có logo VinFast. Link tới VinFast chỉ hiển thị khi API có URL chính thức hợp lệ.
- **Vấn đề còn tồn tại:** `[Fast Refresh] rebuilding/done` là thông báo bình thường của Next.js dev, không phải lỗi. Lần biên dịch đầu trên Windows này vẫn chậm; Turbopack từng lỗi `EPERM`, nên giữ Webpack. Ảnh xe PNG gốc khoảng 1,3–1,4 MB. Backend Xe X vẫn là demo.
- **Kiểm tra:** trên `http://localhost:3000`, cuộn xuống ở trang chủ rồi bấm Mẫu xe: URL đổi, `scrollY` về 0, header vẫn `sticky`, `html` dùng `scroll-behavior: auto`; mở chi tiết Xe X City cũng về đầu trang. Console tab thử không còn cảnh báo auto-scroll hoặc smooth-scroll. `pnpm run typecheck`, `pnpm run build` qua (22 trang), `git diff --check` qua. `/compare` trên dev đã biên dịch: HTML 741/2191/180/130 ms qua bốn request local. Bản production chạy tạm ở cổng 39201: request HTML đầu `/compare` 993 ms, hai lượt sau 32/16 ms; trang hiển thị đầy đủ. Đã dừng server production tạm. Các số này là thời gian HTML trên localhost, chưa phải LCP hoặc cold-start trình duyệt của người dùng.
- **Bước tiếp theo:** nếu còn thấy chậm trên thiết bị của người dùng, đo waterfall mạng hoặc Core Web Vitals ở chính trình duyệt đó; ưu tiên giảm kích thước ảnh nguồn và tối ưu bản production.

## Phiên hiện tại — chuẩn bị push theo chức năng (2026-09-29)

- **Mục tiêu hiện tại:** tạo các commit riêng theo chức năng cho phần hoàn thiện Build phase và push lên `NguyenMinhHien` theo yêu cầu.
- **Đã hoàn thành:** tạo local commits `b08d3d4` (chat links và xác nhận handoff), `451a482` (giữ lựa chọn xe khi so sánh), `fbc9ffa` (truyền ngữ cảnh sạc sang ước tính chi phí). Branch ban đầu đồng bộ với upstream.
- **Đang làm:** hoàn thiện một commit tài liệu/task/spec rồi push toàn bộ commit frontend.
- **File đã sửa/tạo:** chỉ commit nội dung `frontend/`; có file `WORK_STATUS.md` ở thư mục gốc P-148 không thuộc phạm vi và không đưa vào commit.
- **Quyết định quan trọng:** giữ từng chức năng thành commit riêng, không squash; push lên `origin/NguyenMinhHien`.
- **Lỗi/vấn đề còn tồn tại:** push chưa chạy.
- **Bước tiếp theo:** kiểm tra staged diff tài liệu, commit, push và xác minh upstream.

- **Cập nhật sau push:** đã push thành công lên `origin/NguyenMinhHien` tới `da47e70`; bốn commit theo chức năng đã có trên remote. Kiểm tra cuối: chỉ còn `WORK_STATUS.md` ở root P-148 ngoài các commit frontend; file này không được stage/push.
- **Bước tiếp theo:** chờ tài liệu/API chính sách chính thức để nối Q&A; các thay đổi frontend hiện tại đã hoàn tất và push.
## Lệnh chạy local từ repo (2026-09-30)

- **Mục tiêu:** chạy frontend cùng backend/data mới qua `run.ps1` ở thư mục gốc.
- **Đã hoàn thành:** hướng dẫn nằm ở `../RUNBOOK.md`; script cài dependency bằng lockfile, dựng PostgreSQL/backend, truyền API URL cho Next.js và khởi động frontend.
- **Đang làm:** đã kiểm tra runtime local và ghi kết quả bàn giao.
- **File đã sửa/tạo:** `../RUNBOOK.md`, `../run.ps1`, `../docker-compose.yml`.
- **Quyết định:** chạy từ PowerShell tại thư mục gốc; frontend dùng URL backend mà script chọn.
- **Kiểm tra:** Next.js báo Ready; trang chủ frontend HTTP 200; backend `/health` trả `ok` và catalog API trả 10 xe.
- **Lỗi/vấn đề:** lần đầu build Docker tải dependency chậm; các lần sau với cùng requirements dùng lại cache build.
- **Bước tiếp theo:** chạy `.\run.ps1` từ thư mục gốc khi cần mở lại UI và API.

## Runtime hội thoại 2026-10-01

- Đã tích hợp conversation_id và secret phiên trong adapter/component; gửi Bearer token khi đăng nhập; reset bỏ cả hai. Không đổi kiến trúc frontend.
- Đã nối suggested_actions đến biểu mẫu tư vấn có thật ở /deposit; không tuyên bố đã thu cọc.
- Typecheck và production build đạt (18 routes). API mock có kiểm tra trạng thái, messages, quyền và tham chiếu.
- PostgreSQL cấu hình local đang từ chối xác thực; chưa xác minh lưu hội thoại vào instance đó. Đã chạy live OpenAI và đọc nội dung; vẫn còn lỗi grounding/ngữ nghĩa nên chưa đạt toàn bộ acceptance. Xem reports/runtime-repair-report.md và reports/live-quality-review.md ở gốc repository. Backend 96 tests đạt; Ruff trong phạm vi sửa đạt, toàn repository còn 48 lỗi cũ ngoài phạm vi.
- File: backend-chat-service.ts, chat-service.ts, ConsultationExperience.tsx và spec/task/plan US-001 liên quan.
## SSE hiển thị tiến trình chat (2026-10-11)

- **Mục tiêu:** để người dùng biết từng lượt đang chạy rule-based, Jev, công cụ hay LLM.
- **Đã triển khai:** endpoint `POST /api/v1/chat/stream` phát progress từ graph và event complete/error; frontend gọi SSE, hiển thị timeline trong bong bóng chat; endpoint JSON cũ vẫn giữ.
- **File đã sửa/tạo:** backend `app/main.py`, `app/graph.py`; frontend service/component/CSS và contract/task/spec/backlog liên quan.
- **Quyết định:** event stage chỉ được gửi từ điểm thực thi tương ứng; ghi trạng thái skip khi không cần gọi LLM hoặc đang cần làm rõ.
- **Nhịp hiển thị:** mỗi bước giữ trạng thái chạy tối thiểu 0,4–1,1 giây để người dùng đọc được; không thêm độ trễ vào xử lý backend/model.
- **Kiểm tra:** `python -m compileall -q app`, `ruff check app/graph.py app/main.py`, `pnpm run typecheck` và `pnpm run build` đạt. Chưa chạy test suite hoặc smoke test HTTP SSE. Build báo cảnh báo Next.js phát hiện hai lockfile ở root và `frontend/`.
- **Bước tiếp theo:** khởi động backend/frontend rồi thử stream với nhánh rule, Jev và LLM.


## Bỏ mô tả mẫu xe nổi bật (2026-10-18)

- Đã bỏ đoạn mô tả trong FeaturedCoverflow.tsx theo yêu cầu; giữ tiêu đề và link xem tất cả xe.
- Cập nhật task UX-015, spec, backlog và sprint-02. Kiểm tra diff và xác nhận chuỗi đã bị loại khỏi mã nguồn; thay đổi chỉ xóa một thẻ văn bản.
- Đã hoàn thành; không còn bước tiếp theo cho yêu cầu này.

**2026-10-18 / UX-015:** căn phải liên kết Xem tất cả mẫu xe trong mục mẫu nổi bật trên cả desktop và điện thoại bằng margin-left tự động.

## TECH-013 — đang triển khai (2026-10-19)
- Mục tiêu: bổ sung CAPTCHA có điều kiện cho đăng nhập; giữ khóa tài khoản và giới hạn IP.
- Quyết định: Turnstile, backend xác minh, không dùng khóa thử cho production. Người dùng xác nhận chưa có cấu hình; triển khai và kiểm chứng trước, bước kích hoạt thật cần khóa/hostname.
- Task: tasks/TECH-013-login-captcha.md; tiếp theo tích hợp BE/FE và kiểm thử.

## TECH-013 — đã tích hợp, chờ cấu hình Turnstile thật (2026-10-19)
- Đã tích hợp CAPTCHA có điều kiện ba cổng; xác minh server có hostname/action/cData/thời hạn, fail closed, không cache proof; giữ account lock và rate limit.
- FE widget tải khi cần, reset mỗi lần thử/đổi email/hết hạn; không tự submit. Task tasks/TECH-013-login-captcha.md, hướng dẫn docs/login-captcha.md tại gốc project.
- 26 BE CAPTCHA + 29 auth/lockout/portal tests liên quan, 81 FE tests, typecheck/build và 6 browser fixtures đạt. Không khóa tài khoản thật; ảnh reports/login-captcha-*.png ghi kiểm thử.
- Người dùng xác nhận chưa có cấu hình: LOGIN_CAPTCHA_ENABLED vẫn false, chưa bảo vệ bằng CAPTCHA thật và chưa deploy EC2. Tiếp theo tạo widget/đặt khóa backend/hostname và tạo lại container; không gửi secret vào chat/repository.
