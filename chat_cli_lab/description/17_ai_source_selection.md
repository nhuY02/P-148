# 17 — Điều chỉnh theo yêu cầu: bỏ gate câu chữ, AI chọn chứng cứ

## 2026-10-11 — Mục tiêu và thay đổi thiết kế được duyệt

Người dùng xác nhận phương án AI đọc câu/ngữ cảnh, tìm dữ liệu và kết quả tool để trả lời, giữ kiểm nguồn/phép tính, rồi yêu cầu "bỏ bộ lọc giúp tôi". Đây là điều chỉnh kiến trúc sau17 theo yêu cầu mới, không coi luồng QueryFrame cũ là bắt buộc. Đã đọc WORK_STATUS, AGENT, code; đối chiếu spec/task17 và yêu cầu mới. Không sửa Data v4, .env, FAQ thật; không branch/stash/commit/push; không gọi inference live trong lượt này.

## Cách thực hiện

- WriterClient.plan_sources là đường production khi FAQ không hợp lệ; bỏ gate lexical verified_conditions/_field_supported/entity-in-message/list-field/resume/negated-purchase ở đường này. Jev unrelated không từ chối trước AI. Các hàm QueryFrame vẫn phục vụ fixtures/providers cũ và offline, không xóa mã còn dùng để test lịch sử.
- source_answers.evidence_pool cấp tên catalog, fact có nguồn và điều kiện, biến thể pin/sạc, toàn bộ đoạn RAG hợp lệ có nguồn. Kiểm hiệu lực/capability của nguồn là kiểm dữ liệu, không là gate từ khóa câu hỏi. Hiện442 record. Không nối web tìm tài liệu ngoài; chỉ dữ liệu P-148 đã có.
- AI chọn ID và mức đáp ứng direct/related_only/none/out_of_scope; chưa đủ câu trả lời dùng phần liên quan có cảnh báo. Code bác ID lạ/trùng, source/status mismatch; không cho AI tạo fact hoặc citation.
- Tool giá code nhận nearest/minimum/maximum/</<=/>/>=. Target là VND nguyên dương có raw_span trong câu và lượng tiền khớp. nearest xếp5 mẫu theo độ chênh lệch, không tự đặt ± hoặc <=. Tool hiện giá mua gồm pin national; mọi đồng giá giữ cho cực trị. Không coi catalog là toàn thị trường.
- Tool18 giữ schema typed refs và tính số đã triển khai; source plan có thể yêu cầu tool và chọn thêm tài liệu cho câu ghép. Không nới raw numeric/provenance checks của tool18.
- Writer nhận chứng cứ đã chọn và parts có nguồn; phải giữ facts/điều kiện. Sai thì trả phần nguồn gốc. Không cho model viết số/fact ngoài chứng cứ. Lỗi bước chọn chứng cứ được báo là lỗi AI chưa hoàn tất, không giả thành catalog không có dữ liệu.
- Giữ trạng thái last_outcome/current_vehicles cho phiên và lưu source_selection/selected_evidence/source_error vào JSON. Trace chỉ tóm tắt ID/count, không in lặp toàn chứng cứ.
- FAQ mới một fact catalog công khai phải khớp projection theo điều kiện phiên, writer validated và canonical do code cấp. Lưu khi accept/topic_change/session_close, source revalidation; cache kiểm source_records + hash + signature. Related-only/tài liệu/nhu cầu ngân sách không tự lưu FAQ. FAQ cũ còn dùng validator hiện có, miss quay về AI.

## Test đầu và phản biện, xử lý

1. 8/8 test riêng ban đầu,356/356 unit controlled/offline đạt trước bổ sung FAQ.
2. Phản biện: đường mới không được làm mất lưu/reuse FAQ hay ngữ cảnh. Bổ sung admission/revalidation source records và test save-close-hit. Test10ca:4errors do dùng tên slots thay parsed ở dispatch; sửa tên biến. Sau đó1failure FAQhit do source evidence_level metadata khác data.cite chuẩn; chuẩn hóa citation, test10/10 đạt.
3. Phản biện: pool chỉ cấu hình mặc định, bỏ mất pin/sạc nhanh; bổ sung variants và tên catalog. Bộ giá chỉ dùng fact giá mua mặc định có nguồn/điều kiện national. Nguồn có cấu hình khác vẫn cấp để AI đọc.
4. Phản biện: pending resume/negation trước AI còn chặn câu, source error gây hiểu nhầm thiếu dữ liệu, writer có thể đổi số, FAQ có thể giữ sai điều kiện pin. Bỏ gate lexical trên production mới, giữ câu gốc và pending trong context; phân biệt lỗi bước AI; test reject writer tamper và FAQ condition mismatch. Thêm test production WriterClient qua mocked HTTP chứng minh không gọi plan/verified_conditions cũ.

## Test cuối sau thay đổi code cuối

Python bundled C:\Users\DELL\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe; PYTHONUTF8=1, TEMP/TMP=chat_cli_lab/tests. Chạy unittest.discover với top_level_dir là thư mục suite và pattern tương ứng, log JSON/txt bằng TextTestRunner thật:

- riêng tests/test_source_answers.py:14tests,0failure,0error;
- toàn tests/test*.py:362tests,0failure,0error;
- acceptance/test*.py:62tests,0failure,0error.

Bằng chứng: ai_source_selection_checks/summary.json và targeted_final/tests_final/acceptance_final.txt. Toàn bộ controlled/offline, không API. Production client được kiểm qua mock post_json; bộ348ca lịch sử vẫn dùng fixtures cũ, không suy chúng chứng minh model live mới hiểu ngôn ngữ.

Ví dụ controlled_nearest.json, câu "có những xe nào loanh quanh 30tr": Evo Grand Limited29.9M, Feliz II28.7M, Evo Grand Premia27.9M, Feliz202526M, Vero X34.9M; có citation, header không coi mức30M là trần. Đây là chứng minh phép xếp code trên Data hiện tại với selection giả lập, không phải output AI live.

## Đối chiếu và giới hạn

Yêu cầu bỏ gate câu chữ đạt trên đường WriterClient hiện hành; nguồn/tool và JSON/FAQ vẫn kiểm. Offline giữ quy tắc cũ. Chưa đo model live mới, độ đúng chọn tài liệu/hiểu scope cần đo thật; code không thể bảo đảm nhận định direct của AI đúng về ý nghĩa. Không chấp nhận writer viết facts mới để đánh đổi kiểm chứng. Cấp toàn pool tăng token/context và chi phí. Tool giá hiện chưa tính theo giá vùng riêng/chưa pin/điều kiện khác; tool18 refs vẫn là hợp đồng kiểu dữ liệu, không là tìm web tự do. Test riêng mới không chứng minh mọi câu hỏi đều trả lời được.

File sửa/tạo: source_answers.py; providers.py, logic.py, public_faq.py, json_data.py, main.py; tests/test_source_answers.py; README, LOGIC_AND_JEV, AGENT, report_faq, PLAN_FAQ_GATE_AI; log này, ai_source_selection_checks; WORK_STATUS.

Đã dừng sau thay đổi này. Mở lại CLI live để nạp code mới; không tự triển khai FAQ xã giao hoặc phần khác.

## Audit toàn lab 2026-10-12

Thêm guard explicit xe/điều kiện trước direct và FAQ; numeric price query sở hữu tập xe hiển thị. Giữ semantic source planning, không thêm topic keyword gate. Test source_answers 15/15 và audit regressions 16/16; xem log tổng cho red/fix/retest và live.

Đối chiếu từng phần, lệnh, log red/fix/retest, full cuối 549/549 và acceptance 62/62: [nhật ký audit](audit_logic_20261012.md). Kết quả fixture/offline và API thật được ghi riêng; giới hạn/phần live còn mở xem nhật ký tổng. Yêu cầu kiểm toàn bộ hiện tại thay giới hạn dừng sau một phần của phiên cũ.

Kiểm cuối sau hardening metadata dedup/rewrite_proof và sửa “tối đa” bị nhầm đại từ: 19 regression methods, 39 module 552/552, full v3 552/552 (31.946s), acceptance v3 62/62 (0.365s). Các số 16 regression/549 ở đoạn trước là lượt trước sửa thêm. Log cuối và trạng thái API thật nằm trong nhật ký tổng.
