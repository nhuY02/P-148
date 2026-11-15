# Triển khai hạn mức thời gian và nguồn tư vấn — 2026-10-16

## Đã thay đổi

- Native dùng quota theo khách hàng và cửa sổ thời gian, dùng chung giữa các chat. Tổng model_calls_total và chi phí conversation chỉ dùng audit, không khóa phiên ở 20 requests; bỏ giới hạn lifetime lượt user cho native ở cả HTTP và SSE.
- Quota account/global persist bằng SQL, có reservation, charge từng request thật, hoàn lượt chưa dùng, lease expiry phục hồi khi process chết và bảo vệ concurrent request. Migration `0006_model_quota` tạo hai bảng riêng. CLI dùng database SQLite local bền vững theo OS user/máy, /reset không hoàn quota.
- Chừa request để hoàn tất câu sau tool: lượt cuối không được đề xuất tool mới. Khi hết quota, thông báo thời điểm dùng tiếp theo giờ Việt Nam và giữ nguyên hội thoại; FAQ phù hợp vẫn hoạt động. Gợi ý nhờ nhân viên phải qua xác nhận, không cần model và được lưu qua persistence hiện có.
- Source references của catalog/RAG được đối chiếu source registry để lấy title/URL. CLI và transcript có phần Nguồn tham khảo. Web nhận nguồn có link qua khối Nguồn hiện có; adapter giữ dòng giá/km/link thay vì lọc bỏ. Nguồn nội bộ có nhãn rõ, không giả link chính thức.

## Cấu hình ban đầu

120 model requests/account/cửa sổ cố định 4 giờ; 12000 requests/toàn hệ thống/cửa sổ. Đây là giá trị khởi tạo có thể chỉnh, không phải KPI hay pricing đã duyệt. Optional global USD threshold là ngưỡng mềm dựa trên usage/đơn giá đã biết, mặc định không đặt; phần unknown được đếm riêng. Cần tuning trên telemetry thật.

## Kiểm chứng

- 193 tests backend liên quan đạt, `external_provider_attempts=0`: quota concurrent/restart/expiry/global cap, hồi trong cùng phiên, khách guest tạo chat mới không né quota, FAQ/bàn giao khi hết quota, HTTP/SSE, migration, citations và hồi quy runtime.
- 2 tests adapter frontend đạt; `npm run typecheck` và production build đạt (22 routes). Build có cảnh báo cấu hình npm/pnpm và nhiều lockfile đã có sẵn.
- CLI provider thật: câu “trả góp bên mình như nào?” completed với 2 requests và phần nguồn nội bộ dự án. Model nêu giới hạn tài liệu thay vì bịa điều khoản trả góp. Đây là test tương thích luồng và nguồn, không phải xác nhận chính sách vay.
- CLI “Giá Kyo?”: FAQ hit, 0 requests; có link trang sản phẩm VinFast và nguồn nội bộ đi kèm, không đọc URL từ văn bản model.

## Giới hạn bàn giao

Chưa restart deployment đang phục vụ hoặc chạy migration database production; backend startup sẽ chạy migration khi nạp bản mới. Quota đã kiểm trên SQLite; nhánh PostgreSQL dùng upsert/row locks nhưng chưa integration-test với PostgreSQL thật. Guest quota theo IP chỉ áp dụng chế độ development; production dùng tài khoản xác thực. CLI và web là hai phạm vi quota riêng.

Nguồn được gắn theo evidence truy xuất của lượt, chưa phải trích dẫn đến từng mệnh đề hoặc kiểm chứng ngữ nghĩa hoàn chỉnh. Nếu nguồn chỉ có nội bộ, chỉ ghi rõ title nội bộ; không xuất toàn bộ tài liệu hoặc tạo URL giả. Dashboard/báo động ra kênh ngoài chưa triển khai; có log quota và dữ liệu SQL cho vận hành.

Chi tiết vận hành: `docs/native-usage-and-sources.md`. Các task/spec/status frontend đã cập nhật theo US-001 và US-014.
