# Phản hồi tự nhiên, lưu khi chuyển câu/thoát và sửa FAQ — 2026-10-11

## Yêu cầu và quyết định đã chốt

Người dùng yêu cầu mọi trường hợp chưa chắc chắn phải qua AI phân tích, không đưa câu mẫu thay cho phân tích. AI đọc phản hồi tự nhiên; không dùng regex bắt “đúng rồi” để tự xác nhận hài lòng.

Ban đầu người dùng yêu cầu chỉ lưu khi hài lòng và đáp án đúng. Trong lúc triển khai, người dùng đổi rõ thành: không phản hồi vẫn lưu và dùng lại; bị chê thì chạy AI và cập nhật câu hỏi/đáp án. Hai câu trả lời xác nhận: lưu khi **chuyển câu hỏi hoặc thoát phiên**, và **tạm ngừng dùng FAQ bị chê, kiểm chứng trước khi lưu/cập nhật**. Im lặng không được ghi thành xác nhận hài lòng.

Người dùng chạy CLI và báo nhánh `feedback_pending` hỏi “Bạn muốn hỏi thêm hoặc chỉnh điểm nào trong đáp án vừa rồi?”. Đã bỏ nhánh/câu hỏi này. Khi AI trả `other`, runtime tiếp tục planner với tin nhắn và ngữ cảnh. Nếu feedback classifier chưa thấy câu hỏi mới nhưng planner/frame và AI evidence review xác định được câu hỏi mới, đó cũng là sự kiện chuyển câu hỏi; không hỏi xác nhận.

## Phát hiện và cách xử lý

1. `save_public` trước đây lưu ngay sau kiểm chứng, không có vòng đời phản hồi. Hiện kiểm đủ điều kiện trước, giữ ứng viên trong RAM và JSON phiên; SQLite/FAQ JSON chỉ ghi ở explicit_accept/topic_change/session_close.
2. Compatibility writer tự replace đáp án FAQ sau viết lại. Đã bỏ cập nhật tự động này; schema2 admission có gate nguồn và sự kiện lưu.
3. Planner lỗi chỉ fallback cho riêng requested_topic_omitted. Nay mọi lỗi planner và planner_unsupported/unresolved ở provider production đều chuyển qua AI evidence assessment. Không coi API lỗi là dữ liệu không có đáp án.
4. Pending mơ hồ và số âm trước đây có nhánh hỏi mẫu trước AI. Production có interface assessment sẽ qua planner, gồm ngữ cảnh pending; legacy/offline vẫn có guard tương thích. Needs_info cũng được AI review. Câu trả góp production qua planner trước guard tính toán; thiếu chứng cứ/thông tin được review tiếp.
5. Với greeting/profile thuần mà Jev chưa chắc, production có AI session assessment riêng trước nhánh session; assessment thất bại/không xác nhận thì qua planner. Regex hiện chỉ đề xuất kiểu lượt thuần, chưa thay bằng hiểu ngôn ngữ hoàn toàn tổng quát.
6. Bị chê: loại ứng viên chưa lưu; nếu đáp án lấy từ FAQ, đổi hàng đó thành `disputed` ngay, loại khỏi shortlist/hit. Lưu câu gốc, đáp án cũ và phản hồi trong revision_context; buộc planner chạy lại, không được FAQ hit. Đáp án mới vẫn qua executor/review/writer/validator.
7. Lưu bản sửa: đọc lại DataSource và fingerprint thật, replay evidence và validate nguồn/text. Nếu key đổi, INSERT bản mới và DELETE hàng cũ disputed cùng transaction SQLite; lỗi transaction rollback. Nếu không đủ chứng cứ, FAQ cũ tiếp tục disputed, không phục hồi tự động.
8. API feedback lỗi không được xem là im lặng hay tự lưu. Phản hồi quá dài không được bỏ qua để lưu ứng viên cũ. `/reset` bỏ ứng viên; `/quit`, EOF/Ctrl+C hoặc kết thúc CLI một lượt gọi close_session. Tắt cưỡng bức process chưa có close event, không bảo đảm lưu ứng viên RAM.
9. CLI/JSON ghi feedback_review, session_review, revision_context, faq_save và sự kiện close. FAQ JSON in khi lưu ở phản hồi, chuyển câu hoặc thoát. CLI một lượt `--json` vẫn là một JSON document với session_close, không in hai object cạnh nhau.

## Test lần đầu, đối chiếu và sửa

- 15 test riêng đầu đạt. Full suite đầu:274 tests,22 failures,3 errors; giữ nguyên log tại `16_feedback_tests_initial.txt`.
- Phần lớn test đỏ yêu cầu FAQ lưu ngay sau trả lời theo chính sách cũ; positive seeds chuyển sang kết thúc phiên tường minh bằng finish_answer. Test nguồn/TTL/condition/privacy/tampering không bị bỏ. Golden/baseline không đổi nhãn.
- Những test compatibility không có assessment vẫn giữ guard offline/legacy; tests mới có interface production kiểm nhánh AI cho pending/signed/needs_info/installment/session.
- Test sửa câu hỏi sang tốc độ ban đầu dùng “tốc độ” chung, trong khi field là max_speed_kmh; giữ gate field và đổi ca kiểm thành yêu cầu **tốc độ tối đa** để kiểm đúng field. Ca tốc độ chung chưa được tuyên bố hiểu đầy đủ; planner bị chặn vẫn qua AI review.
- Bổ sung kiểm bản sửa thay cả canonical_question và answer; lỗi DELETE rollback INSERT; source đổi trước commit; phản hồi mơ hồ/API lỗi; phiên khác hit; không lưu đoạn chỉ liên quan; JSON CLI một lượt; ca `other/has_new_request=false` người dùng báo.

## Test cuối sau sửa runtime

Python: `C:\Users\DELL\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe`. Đặt PYTHONUTF8=1, TEMP/TMP vào thư mục tests để sandbox cho phép SQLite/file tạm.

```powershell
python -m unittest discover -s chat_cli_lab/tests -p test_feedback_faq.py -v
python chat_cli_lab/evaluation16.py suites
```

- **24/24** test riêng; log `16_feedback_tests_final.txt`.
- **283/283** tests và **62/62** acceptance,0failure/error; `16_tests_final.json/txt`, `16_acceptance_final.json/txt` do runner sinh.
- `git diff --check` đạt. Không sửa Data v4, .env hay FAQ thật để test; mọi SQLite ghi của test là :memory:/thư mục tạm. Người dùng có chạy CLI thật trong lúc sửa, không khẳng định FAQ thật bất biến xuyên toàn phiên.

## Giới hạn và bước tiếp theo

Các lượt mới dùng providers giả lập; không gọi API live mới trong tác vụ này. Log người dùng chứng minh feedback model thực có thể trả `other` cho lượt của họ, chưa chứng minh độ chính xác tổng quát. Số live5/5/17API từ lượt trước không đo code mới, AI session/feedback/review mới tăng số gọi và chưa đo latency/cost.

Chỉ FAQ lookup công khai đủ nguồn và điều kiện được lưu; recommend cá nhân, phần liên quan/no_evidence/needs_info không được lưu dùng chung dù người dùng chấp nhận. Không phản hồi không chứng minh đúng; code revalidation và nguồn vẫn bắt buộc. AI vẫn dùng QueryFrame/schema hiện hành và shortlist lexical tối đa12đoạn; chưa tự đọc/tìm toàn corpus, writer vẫn chịu validator giữ nội dung nguồn.

Thoát CLI đang chạy, mở lại `./run.ps1 -Mode live --trace`. Đối chiếu feedback_review/evidence_review, JSON close/save/revision. Không thực hiện phần17.
