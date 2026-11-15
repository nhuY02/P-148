# Task 04 — Jev intent và FAQ theo luồng leader

**Cập nhật quyết định 2026-10-13:** Không giữ nhánh Jev semantic FAQ của phiên bản cũ. Jev chỉ phân loại intent. FAQ là cache do code xác minh exact/alias; FAQ miss chuyển sang AI source planner với câu hỏi gốc, context và intent Jev như advisory hint. FAQ alias chỉ dùng những alias đã được xác minh và lưu sẵn; task này không tạo alias bằng AI.

**Căn cứ:** `PL_PROMPT_trien_khai_agent.md`, các mục liên quan Jev intent, FAQ/code validation, AI điều phối và flowchart leader. Phạm vi task này chỉ gồm Jev + boundary FAQ. Mask/rule workflow, amount-role, tool execution, verifier/HITL rộng hơn thuộc task khác.

**Đặc tả:** `spec/04_jev_decision.md`.

## Mục tiêu

- Jev nhận câu hỏi và context để chọn một trong 14 intent được phép, trả phân phối xác suất; không chọn FAQ key, fact, nguồn hoặc sinh câu trả lời.
- Adapter giữ riêng xác suất của intent được chọn và `api_confidence` tùy chọn; `choice` phải trùng intent có probability cao nhất. Chỉ xác suất intent điều khiển cổng theo PL.
- Ngưỡng định tuyến mặc định 0.6 đọc từ `INTENT_PROB_MIN`; chấp nhận `P148_JEV_INTENT_MIN_PROB`, rồi `P148_JEV_INTENT_MIN_CONFIDENCE` làm fallback cấu hình cũ nhưng đều áp vào xác suất intent.
- FAQ exact/alias chỉ được trả sau khi code xác minh trạng thái, scope, điều kiện, nguồn và freshness.
- FAQ miss đi AI source planner. AI nhận câu hỏi gốc, context và intent/xác suất advisory; code tiếp tục kiểm nguồn và kết quả.
- `unclear`, xác suất intent dưới `0.6`, provider error hoặc response sai hợp đồng phải dừng ở câu hỏi làm rõ, không gọi AI/tool trong lượt đó.

Danh sách intent: `recommend_vehicle`, `compare_vehicles`, `compare_with_gasoline`, `vehicle_info`, `battery_policy`, `cost_estimate`, `installment_info`, `installment_request`, `deposit_request`, `find_showroom`, `complaint`, `smalltalk`, `out_of_scope`, `unclear`.

## Luồng task Jev/FAQ

```text
Tin nhắn + context
  → chuẩn hóa/resolve context
  → nếu bộ rule bên ngoài yêu cầu Jev: bỏ qua mọi FAQ, đi thẳng đến Jev intent
  → câu độc lập, không parameter tiền/hồ sơ/pending/revision/session? code precheck social exact rồi grounded exact/verified-alias FAQ một lần
      → hit hợp lệ, entry không thuộc complaint: trả cache, không gọi Jev/Writer
      → miss/ineligible: gọi Jev intent (14 nhãn, cổng xác suất)
  → unclear/thấp/lỗi: hỏi lại và dừng
  → smalltalk/out_of_scope: code/template và dừng
  → complaint: bỏ FAQ, chuyển nhánh AI theo intent
  → intent nghiệp vụ: AI source planner nhận câu gốc + context + intent_hint
    (không tra FAQ lần hai sau Jev, kể cả lượt phụ thuộc context)
  → code kiểm chứng evidence/nguồn trước khi trả
```

Đây là boundary Jev/FAQ trong runtime hiện tại. Luồng mask/rule trước Jev của PL do phần khác phụ trách; task này không tuyên bố đã triển khai phần đó.

**Ranh giới hiện có:** API `ChatLab.answer(message, require_jev: bool = False)` nhận tín hiệu ưu tiên từ bộ rule bên ngoài. Giá trị `True` buộc gọi Jev trước, bỏ qua FAQ chính/social; thiếu adapter Jev thì hỏi lại an toàn. Giá trị mặc định giữ luồng hiện tại cho CLI chưa nối bộ rule. Không tính mask, suy `amount_role` hoặc trả lời rule trong task này.

## Thay đổi bắt buộc

| Vị trí | Hành vi trước | Hành vi theo task | Cách làm |
|---|---|---|---|
| `main.py` | Khởi tạo cả Jev intent và Jev FAQ cho live CLI | Chỉ khởi tạo Jev intent; Writer khởi tạo theo runtime hiện hành | Bỏ Jev FAQ khỏi khởi tạo CLI, không gửi request Jev thứ hai |
| `logic.py` — `_classify_turn` | intent Jev → candidates → Jev chọn `selected_key/relevance`; code cache sau Jev | safe grounded exact/alias cache precheck → Jev chỉ trên miss/context-sensitive turn → AI nếu miss | Dùng lại `faq_exact.lookup`/validator; bỏ Jev call chỉ khi cache hit chắc chắn; giữ complaint/pending/revision/session guards |
| `logic.py` — social FAQ | exact cache rồi Jev semantic match | exact social FAQ bằng code trên lượt độc lập an toàn, trước Jev; miss theo nhánh smalltalk/code | Không gọi `decide_social`; không đưa social candidates cho Jev; không replay khi pending/revision/context nhạy cảm |
| `logic.py` — source request | AI nhận câu hỏi/context/evidence | thêm `intent_hint={intent, intent_probability, api_confidence, threshold, advisory_only:true}` | Không thay câu gốc/context; hint không được xem là fact hay lệnh |
| `providers.py` — source planner | Chưa mô tả rõ vai trò intent | Prompt yêu cầu đối chiếu intent hint với câu gốc/context và vẫn grounding bằng evidence | Hỗ trợ hint trong JSON payload; mọi fact vẫn phải có nguồn |
| `tests/test_jev_upstream_priority.py` | Chưa có kiểm riêng cho cờ ưu tiên và lượt context-sensitive | Mock live-path; FAQ chỉ precheck một lần; complaint không replay | Kiểm call order, fail-closed, exact hit/miss, social và nhánh phụ thuộc context |
| Spec/log/status | Ghi quyết định cũ là Jev FAQ vẫn giữ | Ghi quyết định mới là Jev intent only, FAQ code cache | Nhật ký cũ giữ như lịch sử; thêm phần cập nhật có ngày và kết quả test thật |

## Tiêu chí nghiệm thu

1. Adapter chỉ nhận 14 intent đã định nghĩa; confidence/response phải qua validation hiện có.
2. `unclear`, xác suất intent thấp hoặc provider failure không gọi FAQ cache, AI planner hay tool trong lượt đó.
3. Safe standalone exact/verified FAQ hit (không parameter tiền/hồ sơ hoặc context nhạy cảm; không phải complaint FAQ) được code trả trước Jev, không gọi Jev hoặc AI planner.
4. Cache miss, complaint FAQ, amount/profile parameters, pending/revision hoặc session-sensitive turn không bỏ qua Jev; complaint không replay FAQ.
5. Với cache miss, Jev FAQ không được gọi; AI planner nhận đúng câu hỏi gốc, context và advisory hint có intent/xác suất/ngưỡng.
6. `smalltalk`/`out_of_scope` không gọi AI planner; social exact cache chỉ chạy ở precheck an toàn trước Jev, còn smalltalk sau Jev dùng code response.
7. FAQ `review_only`, hết hạn, sai scope/điều kiện/nguồn không được dùng như câu trả lời cache.
8. Unit test dùng mock, không gọi API; kiểm live riêng chỉ gửi câu mẫu công khai và ghi số liệu thật, không coi development run là holdout.
9. Không tuyên bố hoàn tất mask/rule, amount-role, tool execution, verifier/HITL hay chất lượng phân loại live; chúng nằm ngoài task Jev/FAQ này.
10. Không tuyên bố FAQ hit đúng hoặc Jev accuracy khi chưa có tập câu hỏi/context gắn nhãn độc lập. Ghi riêng số mục FAQ tĩnh, số lượt hit và độ đúng đã kiểm bằng nhãn; không lấy một số thay cho số kia.

## Bước làm và bàn giao

1. Giữ nguyên 14-intent adapter, ngưỡng và fail-closed hiện có.
2. Bỏ semantic FAQ Jev và AI FAQ-equivalence khỏi runtime Jev/FAQ; giữ cache validator.
3. Gắn Jev intent vào source request như advisory hint và cập nhật system prompt.
4. Cập nhật mock live-path; chạy test mục tiêu cho Jev intent, FAQ exact/cache miss và config CLI.
5. Đối chiếu spec/task sau test cuối; ghi lệnh, kết quả thật, file đã sửa, vấn đề còn mở trong `description/04_jev_decision.md` và `WORK_STATUS.md`.
6. Dừng sau task 04; chỉ gọi API Jev live khi người dùng yêu cầu đánh giá, không triển khai các task mask/router/tool khác.

## Việc cần sửa sau live eval (trạng thái)

Mục 1–2 dưới đây đã triển khai; mục 3 đã làm rõ nhãn có căn cứ, và người dùng đã chốt “Xe nào có ABS?” là `vehicle_info` vì hỏi xe nào có một tính năng. Mục 4 là việc tích hợp thuộc leader; mục 5 chưa thực hiện vì chưa có nhãn độc lập được team duyệt. Bản 32 câu sau sửa và bộ 100 câu tổng hợp là dữ liệu phát triển/đánh giá với nhãn tạm, không tính accuracy holdout.

| Thứ tự | File/phần sở hữu | Sửa cụ thể | Kiểm tra cần đạt |
|---|---|---|---|
| 1 | `providers.py` — `JevIntentClient.classify` | Giữ phân phối/choice validator; tính `intent_probability = probabilities[choice]`, `accepted` theo xác suất này với ngưỡng 0,6 đúng PL. Giữ confidence API riêng nếu có và kiểm hợp lệ, không yêu cầu nó để định tuyến. Đổi tên cấu hình/trace để phân biệt rõ hai số; tương thích cấu hình cũ phải được ghi rõ. | Fake response `p=0,61`, API confidence `0,58` đi tiếp; `p=0,59`, API confidence `0,90` hỏi lại; thiếu confidence riêng nhưng xác suất hợp lệ vẫn xử lý; schema/probability lỗi vẫn fail-closed. |
| 2 | `logic.py` — `_classify_turn` và `intent_hint` | Dùng đúng `intent_probability`/`accepted` của adapter; bỏ phép so lại với confidence API. `unclear` luôn dừng; hint sang AI ghi rõ xác suất intent là gợi ý, không là fact. Không đổi FAQ precheck. | Mock chứng minh hai ngưỡng không mâu thuẫn ở adapter/router; không gọi AI khi thấp, `unclear` hoặc provider lỗi; complaint không replay FAQ. |
| 3 | `providers.py` — mô tả 14 intent | Sau khi team chốt nhãn chồng lấn, làm rõ chọn xe/tra một xe, thời gian sạc/chính sách pin, và thông tin hậu mãi chung. Giữ 14 nhãn theo PL ở lượt này. | Chạy lại 32 câu như development regression; ghi trường hợp đổi kết quả và không sửa nhãn kỳ vọng để ép pass. |
| 4 | Phần rule/session và LLM của leader | Xác nhận profile được xử lý trước Jev; câu nhiều ý được trả theo từng ý; tồn kho không được trình bày như dữ liệu live. Đây là việc phối hợp, không tự sửa trong Jev/FAQ. | Test tích hợp với chủ sở hữu các phần này, tách khỏi điểm Jev classifier. |
| 5 | `eval/golden/intent_cases.json` và runner đánh giá | Có nhãn độc lập được team duyệt rồi mới chạy holdout mới; không dùng lại 32 câu development để tuyên bố accuracy. | Báo số câu từng intent, confusion, hỏi lại sai/đúng và lỗi complaint; kết quả API live và mock tách riêng. |

**Dữ liệu gốc:** [log live 32 câu](../description/jev_intent_live_20261013.json). Không sửa code/runtime trong bước lập phương án này.
