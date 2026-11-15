# Live 100 câu paraphrase chưa trùng FAQ — phủ tất cả topic

- Hoàn tất: 100/100; phủ 25/25 topic từ ngân hàng câu hỏi tổng hợp. FAQ ban đầu: 302 mục.
- 100/100 câu không trùng canonical hoặc alias sau chuẩn hóa trước khi gửi; câu được tạo bằng paraphrase tự nhiên từ 300 mục, không đại diện 100 intent mới.
- Luồng: Jev → AI **55**; chỉ Jev **45** (40 FAQ hit, 5 Jev từ chối ngoài phạm vi); AI không qua Jev **0**; FAQ trực tiếp **0**.
- Route ghi nhận ở lượt đầu (chứa 9 lỗi logger): `{"none": 17, "related_only": 11, "source_lookup": 14, "faq_hit": 42, "out_of_scope": 7, "error": 9}`; 9 `error` không phải route runtime.
- Lượt đầu: Jev 100/100 thành công; Vilao ghi 181 method calls, nhưng bộ đếm bỏ `assess_tools`, nên tổng calls và lỗi Vilao chưa đầy đủ.
- Method lượt đầu đã đếm: `{"decide": 100, "assess_faq_equivalence": 13, "plan_sources": 82, "compose_grounded": 53, "verify_rewrite": 33}`; thiếu `assess_tools`.
- Token/cost dưới đây là phần bộ đếm cũ ghi được, thiếu usage của `assess_tools`: `{"jev_input_tokens": 318988, "jev_output_tokens": 9793, "ai_prompt_tokens": 4567787, "ai_completion_tokens": 20193, "ai_total_tokens": 4587980}`.
- Cost đã ghi nhận (chưa đầy đủ): USD 0.01339750; thời gian 835.26 giây.
- FAQ bền vững không thay đổi; mỗi câu dùng store RAM riêng; không nạp lịch sử phiên.

## Đính chính sau khi lấy traceback

- 9 `AttributeError` ban đầu là lỗi **harness ghi log**, không phải lỗi `ChatLab.answer`. `summarize()` ở `tests/run_live_500_routes.py` giả định `evidence_review.assessment` là dict. Nhánh tool trả `assessment` là list, khiến logger gọi `.get()` trên list sau khi câu trả lời đã hoàn tất. Traceback mẫu nằm trong `live_attributeerror_trace_v2.jsonl`.
- Đã sửa cả chỗ tạo action và chỗ xuất field `evidence_review` để nhận dict hoặc list. Bổ sung `assess_tools` vào bộ đếm method.
- Chạy lại đúng 9 câu: `ChatLab` hoàn tất 9/9, lỗi runtime 0, logger lỗi 0; route quan sát được: `tool_answer` 8, `none` 1. Cả 9 đều `Jev → AI`. Có 8 lời gọi `assess_tools`. Log chi tiết: `live_faq_miss_100_all_topics_recheck9_v3.jsonl`.
- **Giới hạn số liệu lượt 100 ban đầu:** `CountingClient` chưa đếm `assess_tools`, vì vậy 181 Vilao calls và USD 0.01339750 chỉ là mức đã ghi nhận, không phải tổng đầy đủ. Số liệu recheck9 mới đếm đủ method; không cộng gộp thành một tổng 100 câu vì đó là các lần chạy khác nhau.
- Các route counts phía trên giữ nguyên như bản ghi lượt đầu; 9 mục `error` là lỗi logger và được thay bằng quan sát recheck trong phần đính chính này.

## Từng topic và nhánh gọi

- `availability` — Jev → AI: 2
- `battery` — Jev → AI: 5
- `battery_service` — Chỉ Jev: 4
- `battery_service` — Jev → AI: 1
- `catalog` — Jev → AI: 5
- `charging` — Chỉ Jev: 5
- `comparison` — Chỉ Jev: 5
- `conversation` — Chỉ Jev: 1
- `conversation` — Jev → AI: 4
- `dealer` — Jev → AI: 2
- `features` — Chỉ Jev: 5
- `fit` — Jev → AI: 5
- `installment` — Jev → AI: 5
- `ownership_cost` — Chỉ Jev: 1
- `ownership_cost` — Jev → AI: 3
- `performance` — Chỉ Jev: 5
- `price_filter` — Chỉ Jev: 3
- `price_filter` — Jev → AI: 1
- `privacy` — Chỉ Jev: 4
- `promotion` — Jev → AI: 2
- `purchase_price` — Chỉ Jev: 2
- `purchase_price` — Jev → AI: 2
- `purchase_process` — Jev → AI: 4
- `range` — Chỉ Jev: 4
- `recommendation` — Jev → AI: 2
- `registration` — Jev → AI: 2
- `safety` — Chỉ Jev: 2
- `safety` — Jev → AI: 2
- `scope` — Jev → AI: 4
- `tool_cost` — Jev → AI: 4
- `warranty` — Chỉ Jev: 4

## Các ca lỗi cục bộ

- `TOPIC-011-Q213` (installment): Mình đang tìm hiểu, cho hỏi thêm: Mua Evo trả trước 5 triệu, góp 12 tháng thì mỗi tháng bao nhiêu? — `AttributeError`, AI methods `plan_sources, compose_grounded, verify_rewrite`.
- `TOPIC-024-Q203` (tool_cost): Cho mình hỏi cụ thể hơn nhé: Tính chi phí điện mỗi tháng nếu đi 20 km/ngày, sạc tại nhà 3.000 đồng/kWh. — `AttributeError`, AI methods `plan_sources, compose_grounded, verify_rewrite`.
- `TOPIC-036-Q214` (installment): Mình đang tìm hiểu, cho hỏi thêm: Tính khoản góp 12 tháng cho Evo nếu trả trước 5 triệu. — `AttributeError`, AI methods `plan_sources, compose_grounded`.
- `TOPIC-049-Q204` (tool_cost): Cho mình hỏi cụ thể hơn nhé: Mỗi tháng đi 20 km/ngày thì hết bao nhiêu tiền điện với giá 3.000 đồng/kWh? — `AttributeError`, AI methods `plan_sources, compose_grounded`.
- `TOPIC-059-Q215` (installment): Cho mình hỏi cụ thể hơn nhé: Nếu trả góp lãi suất 0%/năm thì tổng tiền cần trả là bao nhiêu? — `AttributeError`, AI methods `plan_sources, compose_grounded`.
- `TOPIC-069-Q205` (tool_cost): Cho mình hỏi cụ thể hơn nhé: So sánh chi phí điện và xăng theo quãng đường 600 km/tháng. — `AttributeError`, AI methods `plan_sources, compose_grounded, verify_rewrite`.
- `TOPIC-079-Q216` (installment): Cho mình hỏi cụ thể hơn nhé: Mô phỏng trả góp lãi 0% một năm giúp mình. — `AttributeError`, AI methods `plan_sources, compose_grounded, verify_rewrite`.
- `TOPIC-089-Q206` (tool_cost): Cho mình hỏi cụ thể hơn nhé: Đi 600 km mỗi tháng thì xe điện và xe xăng tốn bao nhiêu? — `AttributeError`, AI methods `plan_sources, compose_grounded, verify_rewrite`.
- `TOPIC-099-Q217` (installment): Cho mình hỏi cụ thể hơn nhé: VinFast hiện có chương trình trả góp nào? — `AttributeError`, AI methods `plan_sources, compose_grounded, verify_rewrite`.

Harness chỉ ghi loại exception, không giữ stack trace; vì vậy log này xác nhận lỗi runtime cục bộ nhưng chưa xác định nguyên nhân gốc.

## File log

- Từng câu: `chat_cli_lab/description/live_faq_miss_100_all_topics_20261012T020324Z.jsonl`. Mỗi dòng có `flow`, `jev_methods`, `ai_methods`, `api_calls`, route và hành động.
- Tổng hợp JSON: `chat_cli_lab/description/live_faq_miss_100_all_topics_20261012T020324Z.summary.json`.
- Log không chứa raw provider response, khóa API hoặc lịch sử chat.
