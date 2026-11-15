# 04 — Jev phân loại intent theo hướng PL

**Trạng thái (2026-10-13):** Runtime Jev/FAQ theo leader: FAQ exact/alias đã kiểm chứng chỉ precheck trên lượt độc lập an toàn; Jev chỉ phân loại intent và chuyển xác suất nhãn như gợi ý cho AI khi cache miss. Cổng Jev hiện dùng xác suất intent theo PL mục 4; confidence riêng của API chỉ để chẩn đoán. Đã chạy lại 32 câu live development, 25/26 câu ánh xạ trùng nhãn; chưa có holdout độc lập.
**Thiết kế cũ đang có:** phần 04 từng triển khai Jev chọn FAQ/relevance. Bằng chứng của lần đó vẫn nằm trong [description/04_jev_decision.md](../description/04_jev_decision.md); đó là lịch sử hợp đồng cũ, không phải bằng chứng rằng hợp đồng PL đã hoàn thành.
**Nguồn chuẩn:** `PL_PROMPT_trien_khai_agent.md` mục 2, 3.2–3.4, 4, 6, 8, 11 và flowchart leader gửi ngày 2026-10-13. Chi tiết xử lý trong văn bản PL được dùng để cụ thể hóa các nhánh rút gọn trong hình.
**Kế hoạch triển khai:** [PLAN_JEV_THEO_PL.md](../PLAN_JEV_THEO_PL.md).

**Hợp đồng đang dùng:** `JevIntentClient` dùng Choice với 14 nhãn; `choice` phải là nhãn có probability cao nhất và `intent_probability = probabilities[choice]` qua cổng 0,6. `api_confidence` nếu có được kiểm hợp lệ nhưng không định tuyến. Ưu tiên `INTENT_PROB_MIN`; `P148_JEV_INTENT_MIN_PROB`, rồi `P148_JEV_INTENT_MIN_CONFIDENCE` là fallback cấu hình cũ, cùng áp vào xác suất intent. Jev không chọn FAQ và không sinh đáp án. Cache FAQ grounded exact/alias đã được code xác minh được kiểm tra trước Jev trên câu độc lập, không có pending/revision/unresolved session; hit trả ngay. Cache miss hoặc lượt phụ thuộc context mới đến Jev. Complaint bỏ qua FAQ; intent nghiệp vụ đủ tin cậy đi AI với câu gốc, context và `intent_hint` advisory.

**Điều chỉnh theo xác nhận mới nhất:** bỏ FAQ semantic gate bằng Jev và bỏ AI review để tự thêm alias. FAQ chỉ hit khi exact/alias đã lưu được code kiểm tra theo status, scope, điều kiện, nguồn và freshness. `review_only` không được trả. Nếu không có cache hit, AI tự chọn chứng cứ từ Data v4; intent Jev là advisory hint, còn AI/code vẫn phải bám chứng cứ và kiểm chứng.

## Mục tiêu

Jev là bộ phân loại non-generative, chỉ chọn **intent** từ danh sách đóng và cung cấp xác suất. Jev không chọn FAQ, không sinh câu tự do, không quyết định fact/nguồn/tool, không xếp hạng xe, không tính số và không xác nhận vai trò số tiền.

Danh sách intent: `recommend_vehicle`, `compare_vehicles`, `compare_with_gasoline`, `vehicle_info`, `battery_policy`, `cost_estimate`, `installment_info`, `installment_request`, `deposit_request`, `find_showroom`, `complaint`, `smalltalk`, `out_of_scope`, `unclear`.

Hợp đồng: adapter kiểm 14 intent và map probability hợp lệ; `choice` trùng intent có probability lớn nhất; xác suất của nhãn chọn được so với ngưỡng `0.6`. Confidence API là metadata tùy chọn, tách biệt.

## Quy tắc định tuyến bắt buộc

1. Runtime phần leader cần chuẩn hóa, trích slot/`amount_candidate`, gộp `ConversationState` và chạy mask/rule trước. Phần mask/rule thuộc thành viên khác, không được xem là đã hoàn tất ở task 04.
   Ranh giới Jev/FAQ hiện nhận `ChatLab.answer(message, require_jev=True)` khi bộ rule bên ngoài yêu cầu Jev trước mọi FAQ (ví dụ khiếu nại hoặc vai trò số tiền chưa rõ). Bộ rule xử lý xong một lượt thì không gọi `ChatLab.answer` cho lượt đó. CLI chưa có bộ rule bên ngoài nên hiện dùng giá trị mặc định `False`.
2. Với câu độc lập không có thông số tiền/hồ sơ trong lượt, pending/follow-up, revision, unresolved vehicle hoặc session context, code thử social exact rồi grounded exact/verified-alias FAQ **một lần trước Jev**; chỉ hit qua validator mới được trả trực tiếp, và entry có intent/category `complaint` không được fast-hit. Các slot tiền/hồ sơ hiện được guard gồm budget, income, down payment, monthly payment limit, term, daily distance, quoted amount và signed-amount ambiguity.
   Khi `require_jev=True`, bỏ qua cả FAQ chính và social FAQ, gọi Jev intent; nếu không có adapter Jev thì hỏi làm rõ an toàn. Cờ này không tự suy từ mask hoặc số tiền trong module Jev/FAQ.
3. Cache miss/ineligible mới gọi Jev intent 14 nhãn; Jev không chọn FAQ. Complaint không được replay FAQ. Lượt có amount/profile/session parameter không bypass Jev. **Sau Jev không tra FAQ lần nữa.**
4. Intent nghiệp vụ đủ tin cậy đi AI source planner.
5. Jev chọn `unclear` hoặc xác suất nhãn chọn dưới `0.6` thì hỏi làm rõ và dừng lượt, không gọi AI planner/tool.
6. `smalltalk` và `out_of_scope` dừng ở nhánh code. Intent nghiệp vụ đủ tin cậy chuyển sang AI source planner như hint; tool/verifier kiểm chứng dữ liệu và nguồn.

## Hành vi lỗi và trace

Timeout, lỗi provider, JSON/schema sai, intent lạ, xác suất thiếu/không hữu hạn/ngoài `[0,1]` không được tự sửa thành intent gần nhất. Router dùng nhánh hỏi lại an toàn, không chuyển sang LLM/tool. Log chỉ lưu mã lỗi và metadata cần thiết, không chứa PII thô, API key hoặc nội dung phiên không cần thiết.

Trace cần phân biệt rõ `rule`, `jev_ask`, `llm`; với nhánh Jev ghi intent, `intent_probability`, `api_confidence` (nếu có), ngưỡng, lý do định tuyến và provider status. Không ghi FAQ `selected_key` trong object intent.

## Tách hợp đồng với FAQ

`JevClient.decide()`/`FAQDecision(selected_key, relevance, confidence)` là hợp đồng FAQ cũ và không còn dùng trên runtime Jev/FAQ của CLI. Không đổi tên hoặc tái sử dụng nó như intent classifier. FAQ chỉ dùng exact/alias cache đã kiểm; semantic miss không gọi Jev FAQ hoặc AI equivalence. AI source planner chỉ nhận `intent_hint` advisory khi Jev intent đã qua cổng xác suất.

## Phụ thuộc và điều kiện hoàn thành

- Phụ thuộc: hợp đồng 14 intent, adapter, cổng confidence, exact FAQ code gate và AI source planner.
- Đầu ra của task Jev/FAQ này: typed classifier, trace tách intent/FAQ cache, hint Jev→AI và mock live-path; không bao gồm mask/amount-role/tool/HITL.
- Hoàn thành phần đang sở hữu khi mock chứng minh exact verified FAQ hit an toàn trước Jev không gọi Jev/writer; miss và context nhạy cảm vẫn gọi intent đúng luồng; complaint không replay FAQ; hint đi cùng câu gốc/context; unclear/low-confidence dừng an toàn. Các tiêu chí mask/rule/amount/multi-turn thuộc task khác.
- Đo chất lượng riêng: FAQ cần tập câu hỏi độc lập có nhãn `expected_faq_key`/`expected_no_hit` và xác minh nguồn tại thời điểm chạy; báo `correct_hit / eligible_queries` cùng số hit sai và miss. Jev cần câu hỏi/context có nhãn trong 14 intent; báo accuracy, nhầm lẫn từng intent và tỷ lệ phải hỏi lại. Không dùng số mục FAQ hoặc lượt mock làm accuracy. `eval/golden/intent_cases.json` hiện rỗng nên chưa có kết quả đo Jev holdout.

**Chi tiết triển khai:** [task/04_jev_decision.md](../task/04_jev_decision.md) · **Nhật ký lịch sử phần 04 cũ:** [description/04_jev_decision.md](../description/04_jev_decision.md).

## Phương án khắc phục sau đánh giá live 32 câu (trạng thái triển khai)

Mục 1 đã triển khai trong Jev adapter/router. Mục 2 đã làm rõ các nhãn có căn cứ trong mô tả Jev; người dùng đã chốt “Xe nào có ABS?” và các câu hỏi liệt kê xe theo một tính năng là `vehicle_info`, còn hỏi nên mua mẫu nào theo nhu cầu là `recommend_vehicle`. Mục 3 cần tích hợp với phần rule/LLM của leader; không tự sửa phần đó trong task Jev/FAQ. Mục 4 chưa có holdout độc lập; 32 câu chỉ được chạy lại như development regression.

1. **Cổng Jev theo PL mục 4:** dùng xác suất của intent được chọn trong `probabilities` và ngưỡng 0,6 để quyết định đi tiếp. Giữ `answer.confidence` của API như số chẩn đoán riêng nếu có, không dùng nó làm cổng; nếu có thì vẫn kiểm kiểu/miền giá trị. `unclear` luôn hỏi lại dù xác suất cao. Response thiếu `confidence` riêng nhưng có phân phối hợp lệ không được coi là sai hợp đồng chỉ vì thiếu trường này. Trace và `intent_hint` phải chỉ rõ `intent_probability`, `api_confidence` (nếu có) và ngưỡng để không gọi hai số khác nhau cùng tên confidence. Cả adapter lẫn router phải dùng cùng một đại lượng; không chỉ sửa một bên.
2. **Giữ 14 nhãn, chốt ranh giới trước khi đổi mô tả:** `recommend_vehicle` gồm yêu cầu chọn/tư vấn nên mua xe nào theo nhu cầu, kể cả khi chưa đủ ngân sách hoặc quãng đường (thiếu slot do bước sau hỏi); `vehicle_info` cho hỏi xe nào có một tính năng, thông số một xe hoặc thông tin sở hữu chưa có nhãn riêng; `battery_policy` chỉ cho chính sách/thuê/đổi/bảo hành pin, không dùng cho thời gian sạc kỹ thuật. Người dùng đã chốt “Xe nào có ABS?” là `vehicle_info`. Trường hợp bảo hành xe/bảo dưỡng/ưu đãi cần người sở hữu taxonomy chốt có dùng `vehicle_info` làm nhãn rộng hay thêm nhãn mới; không tự thêm intent khi PL vẫn dùng 14.
3. **Ranh giới ngoài Jev:** câu khai hồ sơ phải được rule/session nhận trước Jev; câu nhiều ý vẫn đưa nguyên văn đến LLM và phải kiểm từng ý khi trả lời vì Jev chỉ có một intent chính. Tồn kho real-time ngoài MVP PL: nhánh sau Jev phải nói không có dữ liệu live hoặc hướng dẫn xác minh với showroom, không suy ra tồn kho từ `find_showroom`. FAQ exact trước Jev và chặn complaint giữ như hiện tại.
4. **Đo lại:** coi 32 câu live đã dùng để phân tích là tập phát triển, không dùng làm holdout. Người sở hữu nghiệp vụ duyệt các nhãn chồng lấn và cung cấp tập câu/context độc lập, gồm đủ 14 intent, câu nhiều ý, hồ sơ, khiếu nại lẫn tác vụ mua, lỗi chính tả và câu không thuộc MVP. Báo exact-match, bảng nhầm từng intent, tỷ lệ hỏi lại đúng/sai, và lỗi định tuyến khiếu nại riêng; không báo một tỷ lệ tổng như độ đúng sản phẩm khi chưa kiểm rule/FAQ/LLM đầu-cuối.
