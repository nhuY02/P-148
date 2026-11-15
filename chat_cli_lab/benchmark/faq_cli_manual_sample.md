# Log nhập thử FAQ qua CLI

- **Thời điểm:** 2026-10-14 (Asia/Bangkok).
- **Lệnh:** `python -B main.py --mode offline --trace --db benchmark/faq_cli_manual_sample_db.json` (chạy tương tác; nhập câu như người dùng).
- **Cô lập dữ liệu:** DB thử được copy từ `state/faq.json`; session nằm trong `benchmark/sessions`. FAQ/session chính không được dùng.
- **Provider:** `OFFLINE`; không gọi Jev/Writer API live.
- **Phạm vi:** 3 câu mẫu; không chạy đủ 300 case.

## Kết quả thực tế

1. **Nhập:** `Cần lưu ý gì để sạc xe an toàn tại nhà?`
   **CLI trả:** “Mình chưa tìm thấy mẫu xe bạn nêu trong catalog P-148. Bạn muốn hỏi mẫu xe nào?” Phần dữ liệu liên quan lại trích dẫn nguồn an toàn: pin nóng sau tải nặng thì để nguội rồi mới sạc; không đóng kín bộ sạc đang hoạt động trong cốp; không có rule chung rằng sạc qua đêm luôn an toàn.
   **Trace:** `Luồng: multi`; hai đơn vị `charging` (`needs_info`) và `safety` (`partial`); `faq_candidate: null`; `Model viết: called=false`.
   **Đánh giá quan sát:** nội dung nguồn liên quan có xuất hiện nhưng câu trả lời hỏi thừa mẫu xe và không trả trọn FAQ.

2. **Nhập:** `Lần đầu và các lần sau nên bảo dưỡng xe vào lúc nào?`
   **CLI trả:** “Bạn đang hỏi mẫu xe nào?”
   **Trace:** `Luồng: source_lookup`; policy unit `needs_info`; `faq_candidate: null`; `Model viết: called=false`.
   **Đánh giá quan sát:** paraphrase lịch bảo dưỡng không được trả bằng FAQ tổng quát trong chế độ offline.

3. **Nhập:** `Xe Evo sạc đầy mất bao lâu?`
   **CLI trả:** “Evo: thời gian sạc tiêu chuẩn công bố 4.5 giờ (điều kiện sạc theo Data v4)”.
   **Trace:** `Luồng: source_lookup`; status `grounded`; nguồn nội bộ Data v4; `Model viết: called=false`.
   **Đánh giá quan sát:** câu hỏi thông tin mẫu xe được trả từ dữ liệu thay vì FAQ tổng quát.

## Giới hạn

Đây là 3 phản hồi thật từ CLI ở chế độ offline, không phải kết quả của 300 ca. Chưa chạy live, nên chưa đánh giá Jev/Writer API. Lần khởi chạy đầu bằng DB trong TEMP dừng trước khi nhận câu do `PermissionError` khi ghi view; lần chạy sau dùng DB riêng trong benchmark và thành công.
