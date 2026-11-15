# Jev intent và FAQ theo luồng leader

**Trạng thái:** đang theo flow intent-only của leader. Jev phân loại intent trong 14 nhãn cố định; Jev không chọn FAQ, không trả lời và không đánh giá semantic equivalence.

## Luồng hiện hành

0. Bộ mask/rule bên ngoài có thể gọi `ChatLab.answer(message, require_jev=True)` để buộc Jev trước mọi FAQ; rule đã trả lời thì không gọi Jev/FAQ. CLI hiện chưa nối bộ mask/rule nên dùng mặc định `False`.
1. Nếu lượt độc lập, không có pending/revision/session context hoặc tham số cá nhân cần phân biệt, code tìm social exact rồi FAQ grounded exact/verified alias một lần trước Jev.
2. Chỉ FAQ grounded vượt kiểm nguồn, scope, điều kiện, fingerprint và freshness mới được replay; hit kết thúc bằng đáp án có nguồn.
3. Nếu cache miss hoặc lượt phụ thuộc context, gọi `JevIntentClient`.
4. Response sai hợp đồng, `unclear` hoặc xác suất intent chọn dưới 0.6 thì hỏi làm rõ và dừng lượt.
5. `smalltalk`/`out_of_scope` xử lý bằng code/template. Complaint không replay FAQ; sau Jev không tra FAQ lần hai.
6. Intent nghiệp vụ được gửi cho AI source planner dưới dạng `intent_hint` advisory cùng câu hỏi gốc và context. AI chọn evidence; code kiểm nguồn/điều kiện trước khi trả lời.
7. FAQ miss không gọi Jev để chọn FAQ và không dùng AI equivalence để lưu câu hỏi mới thành alias.

## Phần đã làm

- Thêm điểm nhận `require_jev` cho luồng Jev/FAQ; khi được bật, mọi FAQ bị bỏ qua và thiếu adapter Jev sẽ hỏi lại an toàn. Đây là ranh giới để team mask/rule tích hợp, chưa phải module mask/rule đã chạy.
- Tách confidence API khỏi probability từng intent; xác nhận `choice` là nhãn có probability cao nhất và gate theo xác suất nhãn đó như PL. Confidence API tùy chọn chỉ để chẩn đoán.
- Thêm exact/verified-alias precheck an toàn trước intent Jev.
- Xóa Jev FAQ decision provider, validator hợp đồng Jev FAQ, router `route_after_faq`, social Jev probe và Writer FAQ-equivalence review không còn dùng trên flow này.
- Xóa suite/harness riêng cho Jev FAQ candidate selection, semantic equivalence và các runner live theo flow cũ. Giữ log/eval JSONL lịch sử và dữ liệu FAQ.

## Kiểm tra hiện tại

- Cổng xác suất và ranh giới FAQ/AI mới: 18/18 targeted mock tests đạt; `git diff --check` exit 0, chỉ cảnh báo LF/CRLF. Bộ test cũ đã bị dọn theo yêu cầu trước nên không có kết quả full suite hiện hành.
- Jev live chạy lại cùng 32 câu development: 32/32 response hợp lệ, 25/26 câu đã ánh xạ trùng nhãn (trước sửa 23/26), 30/32 qua cổng xác suất. Kết quả từng câu ở `description/jev_intent_live_after_fix_20261013.json`. Đây không phải holdout accuracy và không kiểm toàn luồng rule/FAQ/LLM.

## Phạm vi còn lại

- Chưa có holdout độc lập đủ lớn để xác nhận accuracy/confusion matrix cho 14 intent.
- Không sửa mask/rule, amount-role, tool/verifier/HITL ngoài phần Jev/FAQ.
- Nhãn “Xe nào có ABS?” cần team chốt; profile, câu nhiều ý và tồn kho cần owner rule/LLM kiểm tích hợp. Trong checkout hiện tại bộ test cũ, kể cả `test_faq_hit.py` và `test_exact_faq_routing.py`, đang bị xóa theo yêu cầu trước; không dùng kết quả lịch sử của chúng để chứng minh runtime hiện tại.
