# Mục 3 — giảm context chứng cứ, giữ đường mở rộng

Ngày 2026-10-12. Chỉ mục 3; không sửa gate/duplicate FAQ thuộc mục 4.

## Hiện trạng và nguyên nhân

Pool hiện có 442 bản ghi: 212 catalog và 230 document. Trước sửa, mỗi plan_sources gửi nguyên văn mọi record cùng metadata dạng object; các lượt live trước khoảng 75k input tokens. Tên khóa/metadata lặp nhiều, còn câu hỏi một xe vẫn nhận toàn tài liệu mọi xe. Không dùng lượng ký tự để giả làm số token API.

Đọc WORK_STATUS, AGENT, spec/task17 và kế hoạch thu gọn có đường mở rộng. Task17 là yêu cầu cleanup lịch sử; scope sửa này dựa trên kế hoạch đã chốt tại PLAN_FAQ_GATE_AI và chuỗi mục 1–4 hiện tại.

## Thiết kế đã triển khai

- Giữ **toàn bộ catalog**, gồm mọi giá/biến thể pin/sạc/điều kiện; không tìm catalog bằng từ khóa câu hỏi.
- Cấp nguyên văn mọi tài liệu chung và mọi tài liệu của xe trong turn_context đã xác định. Mọi tài liệu còn lại có mục lục ID/entity/preview 180 ký tự; AI đọc ý nghĩa để chọn, không có lexical shortlist hoặc ngưỡng loại câu hỏi.
- AI có thể trả read_ids. Chọn ID document chưa mở cũng tự kích hoạt mở nguyên văn và lập kế hoạch lại. Preview không được dùng trực tiếp làm chứng cứ cho writer/FAQ.
- none/related_only/out_of_scope chưa có tool hợp lệ mở toàn pool để kiểm lại. Scope unresolved mở full ngay, không tiêu tốn vòng mục lục cho xe chưa nhận diện. Khi đổi yêu cầu đọc sau vòng mở mục tiêu, chuyển full; tối đa 2 lượt mở rộng.
- Tool không hợp lệ, kể cả status=direct, không được dùng để bỏ qua fallback. Lượt full nhận lỗi/ref có sẵn để AI lập lại kế hoạch; không tạo giá trị hoặc ref mới. Validator/tool admission hiện có vẫn quyết định chấp nhận.
- Wire dùng bảng columns/rows cho evidence và index: bỏ key lặp, giữ nguyên ID/text/condition/number/source_ids. Có test roundtrip mọi record. Không cắt text tài liệu đã mở hoặc thay fact bằng tóm tắt AI.
- Giữ feedback lần đầu trong các lượt mở rộng; không xác nhận/dispute hai lần. Source repair mục 2 vẫn độc lập, tối đa thêm một call khi validation lỗi; repair dùng full evidence.
- Trace source_context ghi stage/reason, record/index count, selection từng lượt, input characters và usage API. planner_usage cộng usage các lượt lập kế hoạch; source_recovery.usage giữ riêng call sửa.

File runtime: source_context.py mới, logic.py, providers.py. Test/harness: tests/test_source_context.py, tests/run_live_source_context.py; cập nhật fixtures tại tests/test_source_answers.py và tests/test_vehicle_context.py để phản ánh read/full expansion. Tài liệu: README, LOGIC_AND_JEV, PLAN_FAQ_GATE_AI, description17 và WORK_STATUS. Data v4/.env/FAQ thật giữ nguyên; test dùng RAM FAQ.

## Test đầu, đối chiếu và tự phản biện

Baseline mục 2: 10/10. Regression mục 3 đầu 7 test báo 9 errors do module chưa có; đây là test chức năng mới chưa triển khai, không phải tái hiện lỗi production. Sau triển khai, một test kích thước fail: chỉ mục lục chưa đủ giảm payload. Thêm bảng lossless để bỏ metadata key lặp; 7/7 đạt.

Suite đầu 497 còn một test giả định request luôn có document đầy đủ; thay kiểm bằng khả năng truy cập document qua index hoặc nguyên văn, giữ assertions về đúng đáp án/xe/FAQ. Sau đó 498/498 và acceptance 62/62 đạt. Output lỗi đầu quan sát trong phiên, không dựng artifact lại.

Vòng live đầu cho thấy nhiều ý/thiếu nguồn tốn tới 3 lượt và đề xuất tool sai ref ngăn fallback. Tự rà: cấp sẵn tài liệu chung/xe đang hỏi; scope unresolved dùng full; kiểm tool trước bỏ qua fallback. Sau đó 501 test còn một assertion đòi index không rỗng, dù scope unresolved hợp lệ đã mở full. Đổi assertion nhận cả full/index; test mới kiểm union mọi ID để không giảm coverage.

Tự rà tiếp phát hiện status=direct với tool sai cũng cần fallback. Thêm regression và lỗi/ref sẵn có trong request mở rộng. Fixture “tool hợp lệ không cần mở rộng” trước dùng compare_vehicles arguments={} vốn không hợp lệ (thiếu entities), nên đổi sang calculate_operating_cost arguments={} được contract cho phép; không nới tool validator. Output thật trước sửa fixture tại source_context_checks/*_before_fixture_correction.txt.

Các yêu cầu đạt: nguồn còn truy cập đủ, nguyên văn trước trả lời, điều kiện/numeric/source giữ nguyên, bounded expansion, feedback không lặp, trace từng call. Không thêm embeddings hoặc semantic search service: model đọc toàn mục lục theo ý nghĩa; đây không phải bảo đảm model luôn chọn đúng.

## Benchmark live paired

Mỗi câu chạy full và compact với model/prompt hiện hành, Jev thật, RAM FAQ mới; baseline full cấp nguyên pool dạng records như luồng trước. Không nạp FAQ/history thật hoặc sửa FAQ bền vững. Câu tổng hợp và public payload gửi tới hai API đã được phép. Đây là bộ development tự soạn, không phải holdout độc lập; chạy mỗi cấu hình một lần mỗi vòng, model có biến thiên.

Artifacts giữ riêng: [vòng đầu](live_source_context.jsonl), [vòng cuối 7 cặp](live_source_context_final.jsonl), [kiểm lại tool sau sửa cuối](live_source_context_tool_recheck.jsonl). [Summary](live_source_context.summary.json) dùng 6 cặp đầu từ vòng cuối và PAY-07 từ kiểm lại tool; không thay/xóa output chưa đạt.

| Ca | Input full → compact, gồm mọi call Vilao của lượt | Kết quả kiểm |
| --- | --- | --- |
| Mua Evo “hết bn tiền” | 76,948 → 47,038 | Đúng giá mua gồm pin ở cả hai |
| Quãng đường không dấu | 77,723 → 47,908 | Có range Evo 83 km/1 pin và giới hạn thực tế; không yêu cầu hai cấu hình nên không ép selection giống full |
| Giá chưa gồm pin | 76,988 → 47,079 | Đúng giá chưa pin 18,800,000; không thay bằng giá gồm pin |
| Giá + bảo hành | 78,986 → 115,028 | Cả giá và nguồn bảo hành/điều kiện được giữ; compact cần fallback, tốn hơn |
| Honda Vision thiếu nguồn | 76,130 → 66,057 | Cả hai none; không lấy xe khác thay thế |
| Loanh quanh 30tr | 80,726 → 50,162 | price_query nearest, không biến thành ngân sách trần |
| Trả góp, kiểm lại cuối | 77,544 → 115,093 | Full còn input reference/role mismatch; compact sửa qua fallback, gọi tool hợp lệ và trả needs_info |

Tổng 545,045 → 488,365 input tokens, giảm **10.4%**; Vilao calls 20 → 22. Các câu giá/range/nearest giảm khoảng 38%; hai ca cần mở rộng tăng khoảng 46–48%. Không kết luận mọi câu rẻ hoặc nhanh hơn. Cả 7 compact cuối không source_error; PAY-07 không còn tool_request_error sau fallback.

Giới hạn PAY-07: “lãi 8% một năm” chưa thành typed ref annual_interest_rate_percent trong parser hiện tại. Tool cuối báo thiếu lãi suất, không bịa số để tính. Lỗi cách đọc input này có cả luồng full, chưa sửa trong mục 3. Câu range compact còn đưa thêm đoạn FAQ có nguồn; chưa coi đây là kiểm chứng độ ngắn gọn của mọi đáp án. FAQ/writer vẫn qua admission/replay/verify hiện có, không sửa validator để benchmark đạt.

## Test cuối và bàn giao

Sau thay đổi cuối: riêng 15/15, suite chung 502/502, acceptance 62/62; 0 failures/errors/skips. py_compile và git diff --check đạt (Git chỉ báo chuẩn hóa LF/CRLF).

Artifacts [summary](source_context_checks/summary.json), [test riêng](source_context_checks/targeted_final.txt), [suite chung](source_context_checks/tests_final.txt), [acceptance](source_context_checks/acceptance_final.txt). Lệnh dùng C:\python\python.exe, unittest discover, PYTHONUTF8=1 và TEMP/TMP trong chat_cli_lab/tests; loader riêng mỗi suite. Các kết quả trước tự rà giữ dưới cùng thư mục.

Dừng sau mục 3. Tiếp theo mục 4: gate/trace/trùng FAQ. Full fallback có thể tăng token/call; AI vẫn có thể đánh giá coverage sai và dữ liệu ngoài catalog không tự có thêm. Không nối web hay sửa nguồn để tạo đáp án thiếu.

## Follow-up từ log Kinet — 2026-10-12

Log người dùng gửi cho câu “cho tôi biết thông tin về mẫu xe Kinet” cho thấy planner nhận 46,256 input tokens ở lượt đầu và 47,672 ở câu hỏi tiếp theo. Trace đã chọn đúng ID xe Kinet nhưng initial compact payload vẫn giữ 212 catalog records đầy đủ cùng index mọi tài liệu. Writer bị từ chối với `rewrite changed vehicle`; raw proposal không được lưu, nên không có cơ sở để nới entity guard hoặc kết luận đây là false positive.

Thay đổi tiếp theo giữ nguyên nguyên tắc AI tự chọn chứng cứ, không dùng từ khóa để loại câu: khi turn_context có entity ID đã resolve từ câu hiện tại hoặc phiên, initial payload mở nguyên văn toàn bộ catalog/tài liệu của entity đó. Mọi catalog/tài liệu khác vẫn có ID/entity/field và preview ngắn trong index; ID AI chọn được mở nguyên văn rồi lập kế hoạch lại. Chuyển full pool vẫn là fallback nếu scope chưa rõ, ID sai, thiếu chứng cứ hoặc chưa đạt coverage. Preview không được dùng làm fact.

Fixture public Data v4 theo pool Kinet: payload compact cũ 130,973 ký tự, mới 71,532 ký tự, giảm 45.4% ký tự ở initial planner request. Đây là đo kích thước JSON với cùng request fixture, không phải token/cost live. Không gọi API live trong follow-up này.

Khi Writer bị từ chối, fallback giờ bỏ heading Markdown và nhãn nội bộ `THÔNG TIN NGUỒN`, giữ nguyên nội dung và citations nguồn. Entity/number/source guards không đổi. Test đầu source_context 16/16; test đầu source_answers 15/15; self-review phát hiện hai test route dùng fixture trả ID Amio trong context Evo, khiến luồng mới mở nguồn ngoài scope thêm một call. Fixture đã được sửa để trả ID đúng xe; suite cuối 521/521 và acceptance 62/62. py_compile và diff check đạt.

Giới hạn: chưa tái hiện được output Writer làm phát sinh `rewrite changed vehicle`, vì log live không lưu proposal; chỉ sửa cách trình bày fallback, không khẳng định đã sửa nguyên nhân từ chối. Nếu AI chọn nhiều tài liệu, fallback vẫn có thể dài; token/cost thực tế cần đo live với câu tổng hợp được cho phép.
