# Mục 2 — phục hồi kế hoạch chứng cứ

Ngày 2026-10-12. Phạm vi: lỗi chọn chứng cứ của plan_sources; chưa thực hiện giảm payload (mục 3) hoặc gate/trùng FAQ (mục 4).

## Nguyên nhân

select trước gộp ID lạ, ID trùng, sai kiểu và vượt 20 ID thành một lỗi “unknown/duplicate evidence identity”. Runtime bỏ selection bị từ chối nên khó biết AI sai ở đâu. direct/related_only không có chứng cứ cũng dừng ngay bằng lỗi kỹ thuật.

## Cách xử lý và đối chiếu yêu cầu

- source_answers.py phân biệt lỗi danh sách, kiểu ID, số lượng, ID lạ và ID trùng. Validator nguồn, phép tính/số tiền và status vẫn bắt buộc.
- source_recovery.py chỉ gộp ID trùng khi toàn bộ ID có thật và danh sách ban đầu không vượt 20. Không chọn ID gần giống, không âm thầm bỏ ID lạ để trả phần còn lại.
- Khi validation lỗi, AI nhận source_repair gồm lỗi cụ thể và selection bị từ chối, cùng pool nguồn/câu hỏi/ngữ cảnh. Chỉ gọi thêm plan_sources tối đa một lần rồi kiểm lại đầy đủ. Không có lỗi thì không thêm call.
- Lượt sửa không xử lý lại feedback, không thay tool_requests đã được kiểm trong lượt đầu. Nếu sửa chứng cứ vẫn lỗi, tool hợp lệ vẫn được giữ theo contract hiện hành.
- Nếu lượt sửa vẫn direct/related_only với kế hoạch đúng cấu trúc nhưng không có ID, price_query hay tool, code kết thúc bằng none. Đây là từ chối đưa kết luận thiếu nguồn, không phải tìm được đáp án. Trace ghi outcome=abstained_no_evidence; không lưu FAQ cho ca này.
- Trace source_recovery giữ selected_ids bị từ chối (tối đa 40), ID lạ/trùng, số lượng/sai kiểu, các attempts, usage retry và applied/retried. planner_usage vẫn là call đầu, usage call bổ sung ở source_recovery. JSON phiên hiện hành chứa decision nên không cần sửa serializer.

File: source_recovery.py (mới), source_answers.py, logic.py, providers.py; tests/test_source_recovery.py và tests/run_live_source_recovery.py (mới). Cập nhật fixture lỗi liên tục ở tests/test_vehicle_context.py và tên lỗi cụ thể trong tests/test_tool_answers.py. Không sửa Data v4, FAQ thật, .env hoặc writer validation.

## Test đầu và tự phản biện

Lệnh baseline: `C:\python\python.exe -m unittest discover -s chat_cli_lab/tests -p test_source_answers.py`: 14/14 đạt. Regression đầu 5 ca đều fail trước sửa; sau sửa đầu 5/5 đạt. Output đầu được quan sát trong phiên, không tạo lại artifact giả.

Suite đầu 482 test lỗi 2 failures/14 errors vì fixture mục 1 cấp proposal theo từng lượt người dùng; retry mới tiêu thụ proposal của câu kế tiếp. Cập nhật fixture để source_repair trả lại lỗi cố tình tạo, giữ kiểm mục 1 khi lỗi thực sự còn tồn tại. Không nới assertion về đúng xe hoặc FAQ. Suite sau đó 486 test còn một failure vì test tool mong chuỗi lỗi gộp cũ; đổi sang tên lỗi ID lạ mới. Artifact [suite trước tự rà cuối](source_recovery_checks/tests_before_self_review.txt) giữ output thật.

Live đầu cho thấy AI sửa ID lạ được, nhưng ca Honda vẫn trả kế hoạch rỗng direct sau retry. Bổ sung none khi kế hoạch rỗng hợp lệ, không lấy Evo thay Honda. Thêm regression cho shape/type, quá 20 ID, lỗi mạng khi retry, tool bị AI thêm, status mismatch và không lưu FAQ khi hết chứng cứ. Test vẫn chặn số tiền bịa và lỗi ID lạ lặp lại.

Runner tổng hợp đầu dùng lại một TestLoader giữa hai thư mục khiến discover acceptance lỗi import; runner cuối dùng loader riêng mỗi suite. Không coi lỗi runner là acceptance đã đạt.

## Kiểm live

Ba câu tổng hợp/public catalog; initial plan cố tình lỗi bằng provider giả, Jev, repair và writer gọi API thật tại hai đích đã được phép. Không dùng lịch sử thật; FAQ chỉ RAM; không ghi FAQ/session thật. Hai vòng dùng store mới, không sửa log vòng trước.

| Ca | Lỗi ban đầu | Vòng cuối |
| --- | --- | --- |
| REC-01: tôi muốn mua xe Evo | ID lạ | AI chọn name/price Evo có thật, related_only với cảnh báo; writer accepted |
| REC-02: giá mua Evo gồm pin | ID giá trùng | Code gộp ID, không retry planner; source_lookup; writer accepted |
| REC-03: Honda giá bao nhiêu | direct rỗng | Retry vẫn rỗng; none/thiếu dữ liệu, không lấy xe khác, không FAQ |

Vòng đầu Jev 3/Vilao 8 calls, ca Honda còn source_error. Vòng cuối Jev 3/Vilao 7 calls, cả 3 không còn source_error; writer applied 3/3. Hai FAQ lưu chỉ trong RAM cho hai đáp án có nguồn. Đây không phải benchmark source planner hoàn chỉnh: lỗi đầu được chèn có kiểm soát.

Artifacts: [live đầu](live_source_recovery.jsonl), [live cuối](live_source_recovery_final.jsonl). Payload retry vẫn khoảng 75k input tokens; giảm payload thuộc mục 3. Retry thêm chi phí/latency cho lượt lỗi, không bảo đảm AI luôn sửa đúng. Provider lỗi network/JSON ngay ở call đầu giữ đường lỗi hiện có; không tự lặp vô hạn.

## Test cuối và bước tiếp theo

Kết quả sau thay đổi cuối: regression 10/10, suite 487/487, acceptance 62/62; 0 failures/errors/skips ở cả ba suite.

Kết quả test cuối ghi tại [summary](source_recovery_checks/summary.json), [regression](source_recovery_checks/targeted_final.txt), [suite](source_recovery_checks/tests_final.txt), [acceptance](source_recovery_checks/acceptance_final.txt). Chạy unittest discover với Python C:\python\python.exe, PYTHONUTF8=1, TEMP/TMP trong chat_cli_lab/tests; mỗi suite có loader riêng.

Dừng sau mục 2. Mục 3 giảm evidence payload với kiểm coverage; mục 4 gate/trace/trùng FAQ vẫn chưa thực hiện.
