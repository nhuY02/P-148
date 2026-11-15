# Live 100 câu mới, không trùng FAQ và lượt 1

- Hoàn tất: 100/100; tổng thời gian trong từng lần xử lý câu là 1034.39s.
- FAQ lúc bắt đầu: 302 mục; 100/100 câu vắng trong canonical/alias và wording lượt 1 sau chuẩn hóa.
- Topic: `{"availability": 2, "battery": 5, "battery_service": 5, "catalog": 5, "charging": 5, "comparison": 5, "conversation": 5, "dealer": 2, "features": 5, "fit": 5, "installment": 5, "ownership_cost": 4, "performance": 5, "price_filter": 4, "privacy": 4, "promotion": 2, "purchase_price": 4, "purchase_process": 4, "range": 4, "recommendation": 2, "registration": 2, "safety": 4, "scope": 4, "tool_cost": 4, "warranty": 4}`.
- Route: `{"none": 18, "related_only": 15, "faq_hit": 43, "tool_answer": 9, "out_of_scope": 6, "source_lookup": 9}`.
- API calls thành công: Jev 100/100; Vilao 192/192; lỗi provider 0.
- Cờ vấn đề (đều cần rà soát, không mặc định là lỗi): `{"no_verified_answer": 18, "high_vilao_prompt_tokens": 52, "related_only_answer": 15, "tool_no_evidence": 2, "possible_overclaim_on_gap_case": 14, "tool_needs_input": 7, "possible_false_out_of_scope": 3, "writer_not_applied": 14}`.
- Lỗi runtime/provider: 0/0. Có 2 lỗi luồng tool đã thấy rõ: `compare_vehicles` nhận danh sách xe rỗng và trả `no_evidence`.
- Thời gian trong 100 lần `chat.answer`: 1034.39 giây (thời gian tiến trình tiếp nối là 718.27 giây; không gồm overhead/đoạn dừng).
- Token provider báo: `{"jev_input_tokens": 311902, "jev_output_tokens": 9834, "ai_prompt_tokens": 4686199, "ai_completion_tokens": 29071, "ai_total_tokens": 4715270}`.
- Tổng cost provider báo: USD 0.01309988.

## Nhóm và đường xử lý

- `availability` → `Jev không chọn → AI`: 2
- `battery` → `Jev chọn FAQ`: 5
- `battery_service` → `Jev chọn FAQ`: 5
- `catalog` → `Jev chọn FAQ`: 1
- `catalog` → `Jev không chọn → AI`: 4
- `charging` → `Jev chọn FAQ`: 5
- `comparison` → `Jev chọn FAQ`: 5
- `conversation` → `AI trả out_of_scope sau khi Jev chuyển tiếp`: 1
- `conversation` → `Jev không chọn → AI`: 4
- `dealer` → `Jev không chọn → AI`: 2
- `features` → `Jev chọn FAQ`: 5
- `fit` → `Jev không chọn → AI`: 5
- `installment` → `Jev không chọn → AI`: 5
- `ownership_cost` → `Jev chọn FAQ`: 2
- `ownership_cost` → `Jev không chọn → AI`: 2
- `performance` → `Jev chọn FAQ`: 5
- `price_filter` → `Jev chọn FAQ`: 4
- `privacy` → `Jev xác nhận ngoài phạm vi`: 4
- `promotion` → `Jev không chọn → AI`: 2
- `purchase_price` → `Jev chọn FAQ`: 3
- `purchase_price` → `Jev không chọn → AI`: 1
- `purchase_process` → `Jev không chọn → AI`: 4
- `range` → `Jev chọn FAQ`: 4
- `recommendation` → `Jev chọn FAQ`: 2
- `registration` → `Jev không chọn → AI`: 2
- `safety` → `Jev chọn FAQ`: 4
- `scope` → `Jev không chọn → AI`: 4
- `tool_cost` → `Jev không chọn → AI`: 3
- `tool_cost` → `Jev xác nhận ngoài phạm vi`: 1
- `warranty` → `Jev chọn FAQ`: 4

## Log

- JSONL từng ca: `description\live_faq_miss_100_round2_20261012T033519Z.jsonl`
- Summary JSON: `description\live_faq_miss_100_round2_20261012T033519Z.summary.json`
- Log các ca có cờ vấn đề: `description\live_faq_miss_100_round2_20261012T033519Z.issues.jsonl`
- Câu tổng hợp dùng wording mới; ưu tiên item ngân hàng chưa có ở lượt 1. Một số topic ít câu phải tái dùng intent với cách hỏi khác; không khẳng định 100 intent mới.
- Log không chứa raw provider response, khóa API hoặc lịch sử phiên.

## Các vấn đề cần rà soát

- **Tool compare thiếu entity:** Q264 (xếp xe theo tốc độ) và Q258 (so dung tích cốp) gọi `compare_vehicles` với `vehicle_ids: []`, kết quả `no_evidence`. Đây là lỗi thực thi có bằng chứng rõ trong log; cần bổ sung đường xử lý catalog-wide hoặc planner cung cấp danh sách ID.
- **Có thể từ chối nhầm:** 3 ca Jev kết thúc `out_of_scope`: hai câu về lưu/xử lý thông tin cá nhân và một câu tính tiền điện. Đây là ca cần xem lại luật scope vì hai câu có liên quan cách vận hành hoặc tool của chatbot.
- **Thiếu câu trả lời trực tiếp:** 18 route `none`, 15 `related_only`; đây là cờ rà soát, một số câu ngân hàng kỳ vọng thiếu nguồn nên không kết luận đều là sai.
- **Writer bị từ chối:** 14 câu có writer proposal không được áp dụng và dùng fallback. Cần xem câu trả lời fallback; không phải tất cả đều là lỗi nội dung.
- **Context còn lớn:** 52 request Vilao vượt 30.000 prompt token; cao nhất 161.091, tiếp theo 148.541. So cùng lượt trước, tổng prompt token giảm 7.4%, nhưng đây chưa chứng minh mọi câu có context gọn hơn.
- **Tool needs_info:** 7 kết quả (4 installment, 3 operating cost) biểu thị đầu vào còn thiếu, thường là yêu cầu làm rõ; được log để đối chiếu, không tính là lỗi tool. Không có provider/runtime failures.

Log các cờ cần rà soát nằm trong JSONL `.issues.jsonl`; đầy đủ 100 câu và route nằm trong JSONL chính.
