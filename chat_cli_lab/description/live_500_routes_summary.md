# Kết quả test live 500 câu

- Hoàn tất: 500/500 câu; thời gian chạy: 1440.67 giây.
- Route cuối: `{"faq_hit": 256, "faq_review_hit": 121, "none": 49, "source_lookup": 19, "related_only": 29, "out_of_scope": 26}`.
- Câu FAQ exact/đã chuẩn hóa đi thẳng, không gọi Jev: 350.
- Jev chọn FAQ ở 46; code tái dùng trực tiếp 27; các trường hợp còn lại chuyển sang xử lý AI.
- Jev trả `unrelated` ở 27 ca; cả 27 ca này vẫn gọi AI sau Jev.
- API: Jev 150/150 thành công; Vilao 357/358 thành công; 1 lỗi provider.
- Token do provider báo: {"jev_input_tokens": 468215, "jev_output_tokens": 14712, "vilao_prompt_tokens": 9292638, "vilao_completion_tokens": 32568, "vilao_total_tokens": 9325206}.
- Chi phí provider có báo: USD 0.01966503. Vilao không trả trường cost nên chưa thể tính tổng hóa đơn.
- Tool: 0/25 câu có `tool_result`; không câu nào thực thi tool trong lượt này.
- Kết quả cuối `none`: 49 câu; đây là các câu AI không hoàn tất chọn chứng cứ.

## Route theo nhóm

- `changed_condition` → `Jev chọn FAQ → AI`: 2
- `changed_condition` → `Jev chọn FAQ → FAQ`: 1
- `changed_condition` → `Jev không chọn → AI`: 47
- `faq_canonical` → `FAQ exact`: 300
- `faq_normalized` → `FAQ exact`: 50
- `out_of_scope` → `Jev unrelated → AI`: 25
- `paraphrase` → `Jev chọn FAQ → AI`: 17
- `paraphrase` → `Jev chọn FAQ → FAQ`: 26
- `paraphrase` → `Jev không chọn → AI`: 7
- `tool_or_calculation` → `Jev không chọn → AI`: 23
- `tool_or_calculation` → `Jev unrelated → AI`: 2

## Lỗi và giới hạn quan sát được

- Một lần Vilao trả HTTP 403 tại bước `compose_grounded` (SCOPE-023); Jev thành công. Hệ thống giữ câu trả lời giới hạn theo chứng cứ.
- Cả 25 câu ngoài phạm vi được Jev đánh dấu `unrelated`, nhưng pipeline vẫn gọi Vilao (`plan_sources` và các bước tiếp theo); cần xem lại điều kiện dừng sau Jev.
- 25/25 câu tính toán/tool không tạo `tool_result`; đa số kết thúc `none` hoặc `related_only`. Luồng live hiện không chứng minh khả năng tính từ tool trong các ca này.
- Log ghi 9,325,206 token AI theo trường provider trả về; prompt/context lớn. Cần tối ưu context trước khi chạy benchmark rộng tiếp.
- Chỉ dữ liệu tổng hợp và FAQ tạm đã dùng; không thay đổi FAQ bền vững, không lưu raw provider response hay lịch sử người dùng.

## Log từng câu

- JSONL: `description/live_500_routes.jsonl` (mỗi câu có route, Jev lựa chọn/relevance, các method AI, chứng cứ/tool, writer, usage, lỗi và answer preview).
- Summary JSON: `description/live_500_routes.summary.json`.
- Harness: `tests/run_live_500_routes.py`.
- Lượt chạy đã xử lý xong 500 câu và ghi đủ artifacts. Process chỉ báo lỗi sau đó khi in JSON Unicode ra console CP1252; log/summaries đã được hoàn tất và kiểm tra lại.
