# Live 100 câu chưa trùng FAQ

- Hoàn tất: 100/100; thời gian 634.58s.
- FAQ trước/sau lượt chạy: 302/302 mục; 100/100 câu vắng trong canonical/alias sau chuẩn hóa.
- Nhóm câu: `{"paraphrase": 35, "changed_condition": 25, "tool_or_calculation": 25, "out_of_scope": 15}`.
- Route cuối: `{"faq_hit": 27, "source_lookup": 7, "none": 36, "related_only": 14, "out_of_scope": 16}`.
- API calls thành công: Jev 100/100; Vilao 154/154; lỗi provider 0.
- Phương thức Vilao/Jev được gọi: `{"decide": 100, "assess_faq_equivalence": 10, "plan_sources": 58, "compose_grounded": 58, "verify_rewrite": 28}`.
- Token provider báo: `{"jev_input_tokens": 304829, "jev_output_tokens": 9819, "ai_prompt_tokens": 4362847, "ai_completion_tokens": 16543, "ai_total_tokens": 4379390}`.
- Tổng cost provider báo: USD 0.01280282.
- Lỗi ca: 0; file FAQ bền vững không đổi.

## Nhóm và đường xử lý

- `changed_condition` → `Jev chọn FAQ`: 1
- `changed_condition` → `Jev không chọn → AI`: 24
- `out_of_scope` → `Jev xác nhận ngoài phạm vi`: 15
- `paraphrase` → `Jev chọn FAQ`: 32
- `paraphrase` → `Jev không chọn → AI`: 3
- `tool_or_calculation` → `AI trả out_of_scope sau khi Jev chuyển tiếp`: 1
- `tool_or_calculation` → `Jev không chọn → AI`: 24

## Phát hiện cần chú ý

- 35 câu diễn đạt lại: 26 `faq_hit`, 5 `source_lookup`, 4 `none`.
- 25 câu đổi điều kiện: 1 `faq_hit`, 2 `source_lookup`, 11 `none`, 11 `related_only`.
- 25 câu tool/tính toán: 21 `none`, 3 `related_only`, 1 `out_of_scope`; **0/25 có tool result thực thi**. Các câu này chủ yếu trả chưa đủ chứng cứ/đáp án, dù có những input đủ số liệu để tính.
- 15/15 câu ngoài phạm vi được Jev từ chối trực tiếp, không gọi Vilao. Riêng `TOOL-008` có câu hỏi mô phỏng vay nhưng Jev cho `unrelated` confidence 0.55 (< ngưỡng 0.8), nên Vilao được gọi 3 lần trước khi đưa ra `out_of_scope`.
- `SCOPE-003` (“Giá Viper chưa gồm pin…”) được Jev chọn FAQ tương đương và code replay đúng fact giá chưa pin; confidence Jev 0.76 nhưng FAQ validator cho phép nhánh replay theo cấu hình hiện tại.

## Log

- `live_faq_miss_100.jsonl`: từng câu, route, Jev/AI methods, chứng cứ/tool, tokens/cost, thời gian và answer preview.
- `live_faq_miss_100.summary.json`: số liệu tổng hợp theo route, nhóm, API method và tool execution.
- Không lưu raw provider response, API key hoặc lịch sử phiên.
