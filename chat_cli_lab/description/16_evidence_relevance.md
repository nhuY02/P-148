# AI đánh giá chứng cứ và chọn phần liên quan — bổ sung phần16, 2026-10-11

## Mục tiêu và phạm vi

Người dùng báo log “có xe nào chống cháy ko” trả19tênxe, câu tiếp “sao lại ra1đốngxe như này” bị lỗi tiền. Chốt yêu cầu: AI xác định phần liên quan tới câu hỏi; khi không có đáp án trực tiếp, đưa phần liên quan và nói rõ giới hạn, không bịa. Không triển khai17, không sửa Data v4/.env/FAQ thật để test, không gọi API live mới.

## 1. Đọc và tái hiện

Đọc WORK_STATUS, AGENT, parser/planner/executor/providers/composition/DataSource/CLI và log đính kèm. Planner canonical hiểu chống cháy nhưng frame=list/conditions=[]; validator kiểm hình dạng mà chưa kiểm mất topic. Executor chứng minh19tên có nguồn, không chứng minh chống cháy. Writer chép nguyên danh sách và vượt kiểm nội dung. Parser bỏ dấu trước đọc đơn vị làm đống→đồng. Data.related cắt360ký tự, mất phần “100%” cuối câu phủ định nguồn.

Test đầu4test,5failure records:3biến thể đống bị nhận thành tiền,1barelist được chấp nhận,1đoạn nguồn bị cắt. Không sửa nhãn golden/baseline để che lỗi.

## 2. Làm và cách xử lý

- parse.py đọc đơn vị tiền trước bỏ dấu, giữ dấu khi lấy amount theo role. Vẫn hỗ trợ triệu/tr/VND/đồng và không dùng số lượng đốngxe/đồ làm tiền.
- planner.py thêm requested_topics; list/recommend bỏ topic tính năng/an toàn/chính sách/thuộc tính bị chặn trước executor. Canonical chứa từ chống cháy không thay cho điều kiện hay chứng cứ. Câu giải thích nối tiếp dùng topic từ câu trước đã lưu; không tự chép số tiền lịch sử vào raw_span.
- executor.py: explain/lookup safety chưa có fact trực tiếp trong schema Data v4, trả no_evidence, không hỏi mẫu xe để che thiếu proof chung. Không dùng BMS/LFP/chống nước/tên sản phẩm làm proof chống cháy.
- data_source.py giữ toàn đoạn RAG, cả giới hạn/điều kiện/phủ định. Retrieval vẫn theo từ khóa, nguồn/TTL/scope/capability; shortlist tối đa12, dòng lớn hơn8000ký tự bị loại chứ không cắt.
- evidence_review.py/providers.py thêm assess_evidence: AI đọc câu gốc, previous_turn, confirmed_profile, QueryFrame, từng bundle và ứng viên liên quan. Output chỉ units(status,related_ids), không được viết lời đáp/giá/nguồn. Mỗi unit direct/related_only/none/needs_info; direct chỉ với bundle grounded có fact, related_only tối đa3ID đã cấp. Unknown/duplicateID/extra text/source/đổi unitcount/nâng partial hoặc missing lên direct bị code từ chối.
- logic.py: frame bỏ topic sang evidence_fallback, không execute danh sách. Đường QueryFrame live có reviewer thì kiểm ý nghĩa trước writer/save; needs_info thuần giữ hỏi bổ sung. Direct đã kiểm tiếp tục writer/validator/FAQ14. Thiếu đáp án trực tiếp thì render nguyên đoạn AI chọn, header “chỉ là thông tin liên quan, không phải kết luận”, nguồn gắn từ code. Không có phần liên quan thì nói chưa xác định được. Review lỗi thì nói chưa hoàn tất kiểm chứng, không kết luận Data không có đáp án hoặc đưa danh sách chưa kiểm.
- last_outcome giữ câu gốc, frame, trạng thái thực thi và answer_statuses đánh giá. Câu giải thích có tham chiếu như “sao...như này” dùng câu trước để kiểm field và tìm ứng viên.
- main/json_data: trace và JSON phiên lưu evidence_review (status/ID/usage/error), evidence bundles và frame bị từ chối; không ghi khóa/rawproviderresponse. Related response không lưu FAQ.
- evaluation16 instrumentation tách component evidence_review khỏi writer. Đây là lượt model thêm; chưa có latency/cost/live accuracy mới cho bước này.

## 3. Test đầu sau làm và đối chiếu

4test ban đầu đạt sau sửa; mở rộng17rồi21test đạt. Kiểm AI chọn ứng viên thứ2 thay vì tự lấy tất cả/đoạn đầu, giữ nguyên nội dung/nguồn, không trả catalog19xe, không saveFAQ, thiếu chứng cứ/unknownID/extra text/providererror không bịa. Directlookup sau review vẫn vào writer và schema2FAQ. Câu tiếp1đốngxe dùng originalquestion và không tạo budget. Scopevehicle/TTL/source/capability loại đoạn không đủ điều kiện. Jev high-confidence unrelated vẫn sangAI khi có safety/context signal.

Suite giữa255tests đạt, acceptance62có2false positives: quy tắc substring cấm “chống cháy100%” cũng cấm chính câu nguồn “không phải bằng chứng chống cháy100%” đã được khôi phục nguyên đoạn. Sửa checker để chỉ cho phép câu trích có nhãn phần liên quan và phủ định cục bộ ở MỌI lần xuất hiện. Test thêm kiểm khẳng định độc lập hoặc khẳng định thêm sau câu phủ định vẫn bị cấm. Không đổi golden_cases hoặc baseline_cases.

## 4. Tự phản biện và giới hạn

AI không được tự gắn nguồn, paraphrase đoạn liên quan hay biến thiếu bằng chứng thành “xe không có khả năng”. Catalogfact grounded chỉ nói số liệu/tên đã xác minh; AIreview còn phải kiểm chúng có trả lời câu gốc không. Data.related shortlist có giới hạn và chưa có vector; không bảo đảm tìm được mọi đoạn trong234chunks. Không tuyên bố model thực chọn đúng chỉ dựa trên giả lập.

Một số test lịch sử dùng provider không có assess_evidence nên chỉ kiểm compatibility/nguồn/code.21test mới kiểm transport/review validation/luồng mới bằng provider giả lập. FAQhit đã vượt gate cũ không thêm lượt review; noFAQhit mới có thể thêm1APIreview trước groundedwriter. Live5/5,17calls và latency trong artifact là lượt cũ, không bao gồm thay đổi này. Khi reviewer lỗi, hệ thống dừng kết luận, không báo giả rằng đã review thành công.

## 5. Test cuối sau code cuối

Bundled Python, PYTHONUTF8=1, TEMP/TMP trỏ tests để phù hợp sandbox:

```powershell
python chat_cli_lab/evaluation16.py groups
python chat_cli_lab/evaluation16.py suites
python chat_cli_lab/evaluation16.py offline
```

Kết quả cuối:25/25file riêng,259/259tests,62/62acceptance,0failure/error.21test mới ở tests/test_evidence_relevance.py. Offline frozenbaseline14/15,holdout02 4/4,regression8/8; giữ nhãn. Artifacts thật description/16_groups_recheck.json/txt,16_tests_final.json/txt,16_acceptance_final.json/txt,16_offline_evaluation.json. Data fingerprint/FAQ hash kiểm đọc trong metrics, không dùng FAQ thật để test.

## 6. Bàn giao và dừng

Thoát CLI cũ và chạy .\run.ps1 -Mode live --trace. Trace có “AI đánh giá chứng cứ”; JSON phiên có evidence_review/last_outcome. Câu chống cháy phải trả thiếu proof trực tiếp + đoạn AI chọn có nhãn giới hạn, hoặc chưa có đoạn phù hợp; không đưa catalog chưa lọc. Chưa chạy live mới và chưa thực hiện phần17.
