# Frontend Xe X — spec P0

**Mục tiêu P0 sau khi rút gọn:** chatbot web tiếng Việt hỏi nhu cầu từng lượt, giữ state phiên → nhận 1–3 đề xuất có nguồn/lý do → hiểu thông số → so sánh chi phí. Thiết kế theo `P-148/Tài liệu/Brief.md`, `PRD.md`, workbook quản lý dự án (User Story, đặc tả, backlog, M4) và workbook Project Charter (phạm vi, mốc, rủi ro); giữ lại thành phần P0 có thể tái dùng và bỏ phần ngoài phạm vi. Ảnh workspace 2/4 là tham chiếu cấu trúc folder.

| US | Một việc frontend | Nghiệm thu |
| --- | --- | --- |
| US-001 | Chat hỏi lần lượt mục đích, km/ngày, ngân sách, chỗ sạc; nhớ câu trước và cho bắt đầu lại. | Thiếu/sai câu trả lời được hỏi lại; không hỏi lại dữ liệu đã có; chỉ đề xuất khi đủ bốn thông tin. |
| US-002 | Hiện catalog theo mẫu/phiên bản. | Tìm và lọc theo tên mẫu/phiên bản, danh sách xếp theo tên mẫu; không lọc theo cách dùng. Giá, pin, sạc, quãng đường có nguồn/ngày hoặc nhãn minh họa; chi tiết chỉ dẫn đến đúng trang xe VinFast khi có `official_url` đã xác minh; có tải/rỗng/lỗi. Dữ liệu demo có sẵn không thêm thời gian chờ giả. |
| US-003 | Hiện 1–3 xe và lý do theo nhu cầu. | Chỉ gợi ý xe hợp mục đích, ngân sách và cự ly; khi khó sạc ưu tiên quãng đường công bố cao hơn; không có xe được báo rõ. |
| US-004 | Giải thích pin, sạc, quãng đường. | Nêu điều kiện sử dụng; không cam kết quãng đường thực tế. |
| US-006 | So sánh chi phí điện/xăng. | Code/tool tính theo km và tháng; nhận bối cảnh nơi sạc từ chat, để khách nhập giá điện áp dụng tại nơi đó thay vì tự gán biểu giá chưa xác minh; giả định chỉnh được, input sai bị chặn. |
| US-013 | Trong chat, từ chối câu ngoài phạm vi. | Từ chối ngắn/chuyển nhân viên; không trả lời suy đoán. |
| US-014 | Kiểm soát số liệu khi hiển thị. | Không hiện số thiếu nguồn như thông số đã xác minh; backend vẫn phải kiểm soát nguồn. |
| US-015 | Hiện cảnh báo ước tính. | Cảnh báo và giả định nằm cạnh quãng đường/chi phí ước tính. |
| US-027 | Chat web tiếng Việt, responsive và dùng được bằng bàn phím. | Dùng được trên màn hình nhỏ; trang chủ giữ khối giới thiệu; /advisor, /vehicles, /cost, /staff đi thẳng vào chức năng chính; câu trả lời chat có liên kết ngữ cảnh đến nội dung trong trang hoặc màn hình liên quan với anchor có thật; chữ tiếng Việt dễ đọc, không viết hoa/giãn chữ quá mức; trạng thái tải/lỗi/thử lại rõ. Chuyển route cuộn đến nội dung đầu trang mà header sticky vẫn hoạt động, không có cảnh báo cuộn của Next.js. Trong `pnpm dev`, route đã xem gần đây không phải biên dịch lại ngay khi quay lại. |

**Ranh giới và cổng P0:** các trang hiện gọi backend/data package, không dùng mock frontend. Catalog/đề xuất có nguồn và chat chạy qua API JSON; graph chat hiện stateless, chưa có state phiên, lịch sử hoặc streaming. Xem [contract đang triển khai](api-contracts.md). Nghiệm thu đầu-cuối vẫn cần backend/DB thật, kiểm tra lỗi/timeout và eval trước khi kết luận về độ chính xác.

**Trang nhân viên:** `/staff` dùng xác thực backend, role staff, hàng đợi leads và endpoint cập nhật trạng thái. Quyền được kiểm tra backend. Đây không phải quyết định tín dụng hay thanh toán; nghiệm thu còn cần xác minh môi trường API/DB có quyền truy cập phù hợp.

**Sau P0:** P1 hoàn thiện so sánh nhiều xe, tạo yêu cầu trả góp/cọc, xác thực/phân quyền và HITL thật, cửa hàng. P2 là lịch sử, dashboard và cá nhân hóa sâu. Ngoài phạm vi demo: thanh toán/cọc thật, tự duyệt tín dụng, CCCD, app native, ERP/CRM.

**Luồng hai giao diện:** khách gửi yêu cầu tư vấn/xe qua API leads; staff đăng nhập bằng role do backend cấp để xử lý hàng đợi. Không có luồng chọn vai staff ở frontend. Xem [sơ đồ trách nhiệm frontend](../docs/frontend-architecture.md) và [TECH-001](../tasks/TECH-001-backend-data-integration.md).
