# Danh mục tính năng frontend

**2026-10-19 / US-006:** ô chọn mẫu/cấu hình ở trang Chi phí không xuống dòng khi tên dài; giữ cùng chiều cao với ô sạc, xem được tên đầy đủ trong danh sách.

**2026-10-19 / US-003:** thẻ xe trong cùng phản hồi chat có chiều cao đồng đều và nút chi tiết thẳng hàng; nguồn/lý do dài vẫn hiển thị đầy đủ, bố cục thích ứng mobile.

**2026-10-16 / US-006:** chat so sánh chi phí năng lượng điện/xăng theo dữ liệu khách hoặc giả định tham khảo được chọn; dùng chung calculator trang Chi phí, hỏi thiếu theo lượt, không gán dữ liệu cho mẫu xe xăng chưa có catalog. Giá snapshot cũ có nhãn/ngày, không gọi là giá hiện hành.

**2026-10-16 / TECH-004:** admin tạo tài khoản nội bộ trực tiếp trong Tài khoản & phân quyền, mặc định Nhân viên; kiểm email trùng/mật khẩu, ghi audit và cập nhật danh sách. [Task](../tasks/TECH-004-admin-create-account.md).

**2026-10-16 / TECH-003:** idle timeout khách 30 phút, nhân viên/admin 15 phút; thực thi ở server, đồng bộ tab và thông báo khi hết phiên. Hoạt động nền không gia hạn. [Hợp đồng](../tasks/TECH-003-idle-timeout.md).

**2026-10-16 / TECH-002:** phiên customer/staff/admin độc lập; tab cùng vai trò dùng chung phiên còn hạn. Đăng xuất đúng vai trò và thu hồi token server; đổi tài khoản cùng vai trò bỏ dữ liệu cũ. Lỗi mạng không tự xóa đăng nhập. Xem [hợp đồng phiên](../tasks/TECH-002-role-sessions.md).

**2026-10-16 / US-007, US-008, US-010:** trả góp/đề xuất đặt cọc có hai đường từ chat: tự mở form được điền dữ liệu tài chính đã biết hoặc nhờ AI lập yêu cầu sau xác nhận. Mô phỏng dùng giả định minh bạch, độc lập với việc có chính sách vay. Form và AI tạo cùng loại lead `pending_review`, giữ mã bản nháp chống trùng; không thu tiền/tự duyệt.

Mỗi dòng P0 là một User Story và tương ứng **một file** trong `tasks/`. [Spec P0](frontend-mvp.md) là chuẩn nghiệm thu; [backlog](../planning/backlog.md) xác định thứ tự.

| US | Mức | Một nhiệm vụ | Điều kiện đạt |
| --- | --- | --- | --- |
| US-001 | P0 | Hỏi nhu cầu qua chat | Hỏi từng lượt 4 thông tin; hỏi lại câu sai và cho bắt đầu lại. |
| US-002 | P0 | Catalog có nguồn | Thông số có nguồn/ngày và cùng cấu hình pin; 19 mẫu xe có ảnh đúng ID, chuyển bằng ‹ ›, vuốt ngang và bàn phím. |
| US-003 | P0 | Đề xuất xe | 1–3 lựa chọn có lý do; xử lý không có xe. |
| US-004 | P0 | Giải thích pin/sạc/quãng đường | Có điều kiện sử dụng và giới hạn. |
| US-006 | P0 | So sánh chi phí | Theo km/tháng, giả định rõ, input hợp lệ. |
| US-013 | P0 | Câu ngoài phạm vi | Từ chối hoặc chuyển nhân viên, không suy đoán. |
| US-014 | P0 | Số liệu có căn cứ | Không hiện số vô nguồn như số đã xác minh. |
| US-015 | P0 | Cảnh báo ước tính | Cảnh báo gần số ước tính. |
| US-027 | P0 | Chat web tiếng Việt, responsive | Tin nhắn, ô nhập và kết quả dùng được trên màn hình nhỏ và khi lỗi. |
| US-028 | P0 | Đánh giá tự động (phối hợp AI/backend) | Bộ eval tối thiểu 50 câu chạy khi đổi prompt/model/catalog; frontend không sở hữu triển khai harness. |
| US-012 | P1, triển khai theo yêu cầu | Tìm cửa hàng | Ưu tiên web điện thoại: định vị, tìm trạm sạc/đổi pin, bản đồ gọn rồi danh sách; bốn ghim Leaflet/OSM, nút chạm ≥44px, cuộn trang một ngón, gần nhất đường chim bay và Google chỉ đường. |
| US-029 | P1 | Hỏi đáp chính sách và pin có nguồn | Chỉ trả lời từ tài liệu chính thức có nguồn/ngày; tới khi tài liệu được xác nhận, nói rõ chưa có thông tin và không phỏng đoán. |

**Bổ sung vận hành US-012 (2026-10-10):** endpoint tile cùng origin phải dùng upstream OSM-derived có thể truy cập từ mạng triển khai, không API key; giữ attribution, định danh, Referer, cache và TLS verification. Canvas bản đồ phải clip toàn bộ pane/tile/marker trong lúc zoom và gọi `invalidateSize` khi đổi kích thước/chiều.

**Điều chỉnh 2026-10-13:** bỏ tìm cửa hàng theo tên/địa chỉ và toolbar di chuyển/xem tất cả. Google Maps search cho trạm sạc/đổi pin không dùng API key; khi đã chọn điểm thì truy vấn mang theo tọa độ đó. Các số tầm hoạt động và kWh chỉ được ghép từ cùng một cấu hình pin; UI phải nêu số pin của cấu hình hiển thị.

**P1/P2:** mức ưu tiên còn dùng cho điều kiện nghiệm thu từng User Story, không có nghĩa các trang hiện vẫn chạy bằng demo. Luồng catalog, calculator, tài khoản/leads và hàng đợi hiện gọi backend; nghiệm thu vận hành cần xác nhận API/DB/RBAC thực tế. Hội thoại bền vững đã được bổ sung theo yêu cầu sửa runtime; SSE tiến trình chat được theo dõi riêng ở US-030. Thanh toán và tự duyệt tín dụng vẫn ngoài phạm vi. Mỗi US giữ một task riêng.

Các luồng UI đầy đủ và trạng thái tích hợp được ghi trong [spec đầy đủ](frontend-full-flow.md); công việc nối backend/data package theo dõi riêng ở [TECH-001](../tasks/TECH-001-backend-data-integration.md).


**2026-10-10 / sửa lỗi Maps thực tế (US-012):** endpoint ảnh cùng origin, định danh OSM/cache đúng header, lỗi có mã HTTP; định vị phân biệt HTTPS/API/policy/quyền trang/quyền hệ thống/unavailable/timeout, bỏ thông báo quyền cũ. Nghiệm thu HTTP PNG thật, test cache/validation/error và ma trận quyền, regression Leaflet, typecheck/build; không nhận GPS giả lập là GPS thật.

**UX-003 / hỗ trợ trang chủ:** `#ho-tro` phân luồng tư vấn AI (`/advisor`), yêu cầu nhân viên liên hệ (`/deposit`) và tổng đài CSKH; footer “Hỗ trợ” điều hướng đến `/#ho-tro`.

**UX-004 / phân trang catalog:** trang `/vehicles` hiển thị tối đa 6 xe mỗi trang, đánh số trang, trước/sau và phạm vi kết quả; tìm kiếm/lọc áp dụng toàn bộ catalog và đưa về trang đầu.

**UX-005 / menu lọc mẫu:** menu chọn mẫu trên `/vehicles` có chiều cao tối đa 248px với cuộn nội bộ, hỗ trợ bàn phím và đóng khi bấm bên ngoài.

**UX-006 / FAQ trang chủ:** accordion FAQ dưới khu vực hỗ trợ, anchor `#cau-hoi-thuong-gap`, footer điều hướng tới `/#cau-hoi-thuong-gap`. Chủ đề được chọn từ FAQ hiện có; chưa có telemetry lượt hỏi để xếp hạng thực tế.

**UX-007 / điều khoản sử dụng:** `/terms` mô tả chức năng tư vấn/tra cứu hiện có và giới hạn giao dịch; footer dẫn đến route này. Bản hiện tại nêu rõ các dữ kiện pháp nhân và quan hệ VinFast còn cần xác nhận, không tự tuyên bố đủ tuân thủ pháp lý.

**UX-009 / navigation:** ẩn nút cài đặt chưa có chức năng khỏi header dùng chung.

**UX-010 / trang tài khoản:** `/login` và `/register` dùng layout độc lập cùng visual, nền xanh xám dịu và giữ vừa một màn hình desktop; bảo toàn API/validation/điều hướng tài khoản hiện có.

**UX-011 / lịch sử yêu cầu:** `/history` chỉ hiển thị tiêu đề và lịch sử yêu cầu của người dùng; không dùng bố cục tổng quan tài khoản, lời chào hồ sơ, sidebar điều hướng tài khoản hoặc lối tắt tác vụ. Giữ xác thực và dữ liệu leads từ backend.

**UX-012 / gửi nhiều yêu cầu tư vấn mua xe:** `/deposit` mặc định để “Chọn mẫu xe” và “Chọn điểm bán”, không tự điền sẵn dù mở từ trang chi tiết xe. Cả hai trường đều bắt buộc. Sau khi lưu thành công, giữ xác nhận kèm liên kết lịch sử. Nút “Tạo yêu cầu mới” xóa lựa chọn mẫu xe và điểm bán, giữ thông tin liên hệ và báo rõ cần chọn lại cả hai. Khi thiếu một trong hai, form không được gửi và phải báo rõ trường cần chọn.

**Tài khoản đăng ký:** chỉ nhận địa chỉ Gmail có tên hợp lệ theo quy tắc Google (6–30 ký tự chữ/số/dấu chấm, không có dấu chấm liên tiếp, đầu/cuối là chữ hoặc số). Mật khẩu đăng ký cần 8–128 ký tự, có chữ hoa, chữ thường, số và ký tự đặc biệt; cùng quy tắc được kiểm tra ở backend. Đăng nhập không bị giới hạn domain để tài khoản hiện có tiếp tục hoạt động.

## Bổ sung 2026-10-16: hạn mức và nguồn tư vấn

US-001: khi hết hạn mức, giữ cuộc trò chuyện và hiển thị thời điểm dùng tiếp từ backend; cho khách chọn nhờ nhân viên, không tự tạo yêu cầu khi chưa xác nhận. US-014: giữ nguyên văn bản tư vấn có số liệu/link và hiển thị nguồn thực qua danh sách Nguồn. Không tự reset hoặc xóa lịch sử để né hạn mức.


## Điều chỉnh luồng trả góp web 2026-10-16

Chọn AI hỗ trợ phải lưu phương thức, hỏi tiếp trường còn thiếu và giữ bản nháp; lỗi model không đưa khách về hai lựa chọn ban đầu. Giới hạn mô phỏng lấy từ schema công cụ, không coi là chính sách cho vay. Tự điền mở biểu mẫu trong cùng tab, giữ phiên chat và mã bản nháp khi quay lại; không mở tab trình duyệt mới. Chỉ hiện lựa chọn của lượt hiện hành; gửi yêu cầu vẫn cần bản tóm tắt và xác nhận riêng.


**2026-10-16 / thẻ xe trong hội thoại:** chỉ trình thẻ khi gợi ý/lựa chọn xe hoặc người dùng yêu cầu giới thiệu/xem mẫu/so sánh tổng thể. Tra cứu để trả lời màu sắc, pin/chính sách, tính chi phí hoặc thu thập/xác nhận hồ sơ không tự sinh thẻ. Câu trả lời mới phải hiện từ đầu nội dung, không tự cuộn xuống dưới các thẻ.


**2026-10-16 / hoàn thiện hồ sơ:** thông tin liên hệ hợp lệ trong bản nháp không bị placeholder từ lịch sử ghi đè. Thu nhập tự khai được đối chiếu theo dữ liệu khách, không biến thành giá/chính sách. Khi chọn AI và đã đủ dữ liệu, server lập bản tóm tắt chờ xác nhận; chỉ lượt xác nhận sau mới ghi lead. UI nhận complete phải hiển thị ngay, hỗ trợ SSE LF/CRLF và giữ phiên khi lỗi.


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

## TECH-011 — UI khóa đăng nhập tạm (2026-10-19)
Khách hàng, nhân viên và admin: khi backend xác nhận khóa tài khoản, hiển thị thời gian chờ dạng mm:ss, vô hiệu hóa mật khẩu/nút gửi. Email vẫn đổi được; giữ khóa riêng từng email chuẩn hóa để đổi qua lại không làm mất khóa. Hết hạn tự bật lại, không tự đăng nhập. HTTP 429 do giới hạn IP không được hiểu thành khóa tài khoản. Backend vẫn quyết định quyền đăng nhập.

## TECH-012 — Ràng buộc dữ liệu tính toán và yêu cầu mua xe (2026-10-19)
Dùng chung cấu hình giới hạn FE/BE/chatbot. Chặn số không hữu hạn, số âm/0 theo trường, đầu vào vượt phạm vi công cụ; cảnh báo dữ liệu cao bất thường. Tiền cọc dương và không quá giá catalog; trả trước nhỏ hơn giá catalog khi gửi hồ sơ. Kỳ hạn hồ sơ 6–60 tháng; so sánh tối đa 10 xe khác nhau. Không đổi chính sách duyệt tín dụng hay tự xác nhận giá bán thực tế.

## UX-018 — Nội dung dễ hiểu cho người dùng (2026-10-19)
Giao diện và lời bot dùng tiếng Việt thông dụng: danh mục xe, giá tham khảo, phiên đăng nhập, thông tin đã xác minh. Không hiển thị tên xử lý nội bộ/API/Bearer/token/snapshot hoặc mã cấu hình thay cho lời hướng dẫn. Lỗi cần nói người dùng có thể làm gì tiếp theo; giữ nguồn/ngày/đơn vị kỹ thuật xe có ý nghĩa (kWh, km/h), không đổi dữ liệu hay quy tắc nghiệp vụ.

## BUG-009 — Không hiển thị kết quả chi phí đã cũ (2026-10-19)
Mỗi lần đổi mẫu xe/số pin, điều kiện sạc, km/ngày, số ngày hoặc giá điện đều ẩn kết quả trước đó và xóa thông báo lỗi cũ. Lần tính bị lỗi không hiển thị số tiền. Phản hồi của lần tính trước không được xuất hiện trở lại sau khi người dùng sửa dữ liệu hoặc bắt đầu lần tính mới; áp dụng cả phản hồi thành công và lỗi.

## TECH-013 — CAPTCHA đăng nhập theo mức rủi ro
Ba cổng đăng nhập dùng Cloudflare Turnstile khi backend yêu cầu sau nhiều lượt thử. Xác minh bắt buộc ở backend; widget không thay thế khóa tài khoản/giới hạn IP. Chỉ tải khi cần, token không lưu lâu dài; đổi email/hết hạn/thử lại yêu cầu xác minh mới. Chưa kích hoạt thật khi chưa có khóa và hostname. Xem tasks/TECH-013-login-captcha.md.


**2026-10-20 / TECH-006 — form góp ý rộng theo khung trang:** bỏ giới hạn 720px; form và ô nội dung dùng toàn bộ chiều rộng container, hai ô lựa chọn chia đều desktop và xếp dọc dưới 700px. Giữ hành vi gửi phản hồi.


**2026-10-20 / US-027 — C1 tải trang và điều hướng:** kiểm tra các trang công khai; xe không tồn tại phải có 404 rõ ràng và liên kết quay lại danh mục. Phân biệt API 404 với mất kết nối/lỗi máy chủ; không biến lỗi tạm thời thành xe không tồn tại. Kiểm tra HTTP, console và điều hướng local trước triển khai.


**2026-10-20 / TECH-014 — Theo dõi AI bằng Langfuse:** BE xuất quan sát lượt chat, gọi mô hình và công cụ; dữ liệu mặc định chỉ gồm thông tin vận hành, không gửi nội dung/định danh khách. Admin xem trạng thái cấu hình và tối đa 50 lượt gần đây trong 24 giờ, số liệu chỉ tính trên danh sách đang hiển thị; loading/empty/error và tải lại. Chưa có project/khóa: tích hợp trước, trạng thái chưa cấu hình; không giả lập số liệu thật.


**2026-10-20 / TECH-014:** theo yêu cầu người dùng, không hiện dòng “Đã kết nối Langfuse.” khi kết nối thành công; giữ trạng thái thiếu cấu hình/lỗi và danh sách dữ liệu.


**2026-10-20 / TECH-006 — căn đều điều khiển:** trạng thái phản hồi có cột rộng cố định trên desktop, nội dung dài tự xuống dòng; mobile xếp trạng thái dưới nội dung. Nút Xem hoạt động/Tạm dừng/Tiếp tục ghi nhận cùng chiều rộng, chiều cao và bố cục giữa các hàng; bảng nhỏ cuộn trong khung. Không đổi API hay xử lý trạng thái.


**2026-10-20 / TECH-004:** nút Kích hoạt và Vô hiệu hóa trong bảng tài khoản cùng kích thước, giữ nguyên thao tác/quyền.


**2026-10-20 / UX-019 — màu trạng thái báo lỗi:** ô chọn Mới xanh dương, Đang xử lý vàng cam, Đã xử lý xanh lá; nền nhạt/chữ đậm, luôn giữ nhãn. Áp dụng đồng nhất tab Báo lỗi và phản hồi dùng thử; không đổi API/trạng thái/kích thước điều khiển.


**2026-10-20 / TECH-014:** thu gọn các thẻ thống kê AI; ba ô đếm hẹp hơn ô thời gian/chi phí trên desktop. Nhãn chi phí ngắn, thông tin số lượt có chi phí chuyển xuống chú thích chung để giá trị các ô thẳng hàng; responsive tablet/mobile. Chỉ sửa local, không thao tác EC2.


**2026-10-20 / TECH-015 — Tổng quan nghiệp vụ:** ba biểu đồ từ dữ liệu hồ sơ thật: yêu cầu theo ngày (đặt cọc/trả góp/tư vấn), trạng thái hiện tại của hồ sơ tạo trong khoảng chọn, top 5 mẫu xe theo số hồ sơ. Bộ lọc 7/30 ngày hoặc khoảng tùy chọn tối đa 366 ngày, ngày theo giờ Việt Nam. Tổng số hồ sơ và khách gửi thay đổi theo bộ lọc; số tài khoản/nhân viên/admin và báo lỗi hiện tại được ghi rõ riêng, không hiểu là dữ liệu phát sinh trong khoảng. Không có chỉ số mua thành công/doanh thu vì chưa có luồng xác nhận bán xe; không gán duyệt/tiếp nhận thành bán thành công.
