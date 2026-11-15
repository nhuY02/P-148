# FAQ trước native model loop

Đã bật mặc định bằng `NATIVE_FAQ_ENABLED=true`. Bank phiên bản 1 có 20 mục: 10 hướng dẫn sử dụng và 10 template dữ liệu, với 63 alias đầy đủ được kiểm thử. Tên model được đối chiếu canonical catalog đang active; không fuzzy hoặc chọn theo keyword đơn lẻ.

FAQ hit không khởi tạo provider client, không gọi Jev/LLM/embedding. FAQ dữ liệu gọi tool đọc qua executor để lấy dữ liệu hiện tại, render template, qua evidence verifier và cập nhật history/cards/last_models/sources. Model calls, token và chi phí model bằng 0. Metadata trả `path=faq`, `faq_id`, bank/source fingerprint; API và CLI hiển thị nhánh FAQ.

Catalog và source registry được fingerprint mỗi lượt, xóa cache catalog khi dữ liệu thay đổi; giá không lưu cứng trong bank. Không tự học đáp án LLM hoặc lưu dữ liệu cá nhân vào FAQ chung. FAQ không tạo ticket hoặc thanh toán.

FAQ miss, xung đột, thiếu nguồn/fact, pending action/clarification, câu ghép hoặc điều kiện không có trong alias đều chuyển sang native. FAQ động còn chủ động bỏ qua ngữ cảnh đã có lượt LLM để tránh làm mất điều kiện ngầm từ lịch sử; chỉ phiên mới hoặc chuỗi FAQ context-safe được trả trực tiếp. Đây là giới hạn có chủ đích của bản đầu, chưa hỗ trợ semantic matching.

## Kiểm chứng

- 179 tests liên quan đạt, gồm 107 tests FAQ/alias/near-miss/invalidation/API và 72 tests native/evidence/CLI/ownership/persistence/contracts/calculation/read tools. `external_provider_attempts=0`.
- Kiểm tất cả 20 seed bằng client provider bị chặn khởi tạo: tất cả vẫn trả `path=faq`, model_calls=0.
- Test sửa giá trên bản catalog tạm: lượt FAQ tiếp theo trả giá mới và fingerprint khác; không dùng cache giá cũ.
- Test HTTP/SSE: history persist, model_calls_total giữ nguyên, không truy cập phiên nếu thiếu token.
- Sàng lọc không gọi model trên fixtures có sẵn: 20/20 seed hit; 5/100 câu tư vấn hit; 6/64 lượt đầu pipeline hit. Kết quả chi tiết: `native_faq_coverage.json`. Các miss không được chạy LLM trong runner này.
- Ruff cho module FAQ, test và eval đạt. Không tuyên bố A/B savings hoặc độ chính xác end-to-end cho 164 ca: đây chỉ là độ bao phủ exact FAQ trong bank ban đầu.

## Dùng và mở rộng

Khởi động lại CLI/backend để nạp code. Ví dụ `Giá Kyo?`, `Kyo có màu gì?`, `Gợi ý 5 mẫu xe giá rẻ` trong phiên mới sẽ đi FAQ. `Kyo giá ở Hà Nội bao nhiêu?`, `Kyo 2 pin đi được bao xa?`, `xe thứ hai có màu gì?` chuyển native.

Thêm alias/FAQ sau khi xem log phổ biến và có test cả khớp đúng lẫn câu gần giống khác điều kiện. Mục soạn mới để draft trước khi active. Tắt bằng `NATIVE_FAQ_ENABLED=false` và restart, không cần đổi database. Chi tiết: `docs/native-faq.md`.
