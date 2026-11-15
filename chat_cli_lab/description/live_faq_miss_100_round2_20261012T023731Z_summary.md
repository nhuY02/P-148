# Live 100 câu mới, không trùng FAQ và lượt 1

- Hoàn tất: 100/100; thời gian 877.11s.
- FAQ lúc bắt đầu: 302 mục; 100/100 câu vắng trong canonical/alias và wording lượt 1 sau chuẩn hóa.
- Topic: `{"availability": 2, "battery": 5, "battery_service": 5, "catalog": 5, "charging": 5, "comparison": 5, "conversation": 5, "dealer": 2, "features": 5, "fit": 5, "installment": 5, "ownership_cost": 4, "performance": 5, "price_filter": 4, "privacy": 4, "promotion": 2, "purchase_price": 4, "purchase_process": 4, "range": 4, "recommendation": 2, "registration": 2, "safety": 4, "scope": 4, "tool_cost": 4, "warranty": 4}`.
- Route: `{"none": 19, "source_lookup": 12, "faq_hit": 43, "tool_answer": 9, "out_of_scope": 8, "related_only": 9}`.
- API calls thành công: Jev 100/100; Vilao 194/194; lỗi provider 0.
- Token provider báo: `{"jev_input_tokens": 311902, "jev_output_tokens": 9832, "ai_prompt_tokens": 5059957, "ai_completion_tokens": 25558, "ai_total_tokens": 5085515}`.
- Tổng cost provider báo: USD 0.01309988.
- Lỗi ca: 0; FAQ bền vững được giữ nguyên.

## Nhóm và đường xử lý

- `availability` → `Jev không chọn → AI`: 2
- `battery` → `Jev chọn FAQ`: 5
- `battery_service` → `Jev chọn FAQ`: 5
- `catalog` → `Jev chọn FAQ`: 1
- `catalog` → `Jev không chọn → AI`: 4
- `charging` → `Jev chọn FAQ`: 5
- `comparison` → `Jev chọn FAQ`: 5
- `conversation` → `AI trả out_of_scope sau khi Jev chuyển tiếp`: 2
- `conversation` → `Jev không chọn → AI`: 3
- `dealer` → `AI trả out_of_scope sau khi Jev chuyển tiếp`: 1
- `dealer` → `Jev không chọn → AI`: 1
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

- JSONL từng ca: `description\live_faq_miss_100_round2_20261012T023731Z.jsonl`
- Summary JSON: `description\live_faq_miss_100_round2_20261012T023731Z.summary.json`
- Câu tổng hợp dùng wording mới; ưu tiên item ngân hàng chưa có ở lượt 1. Một số topic ít câu phải tái dùng intent với cách hỏi khác; không khẳng định 100 intent mới.
- Log không chứa raw provider response, khóa API hoặc lịch sử phiên.
