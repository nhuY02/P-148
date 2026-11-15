# 04 — Jev xét FAQ và mức liên quan

## Bổ sung trả lời tư vấn học sinh từ chứng cứ liên quan — 2026-10-13

- Trace người dùng cho “tôi là 1 học sinh nên mua xe nào” có Jev `recommend_vehicle`, AI chọn catalog Amio, Amio S, Evo Lite nhưng trạng thái `related_only` chặn Writer và trả thiếu dữ liệu. Đây là lỗi nhánh trình bày/chọn bước tiếp, không phải sai nhãn Jev.
- `logic.py` hiện xử lý riêng `recommend_vehicle` + `student` + `related_only`: nhóm tối đa ba mẫu đã được planner chọn, dùng tên/giá/tốc độ từ catalog có nguồn, gọi Writer viết ngắn với kiểm số/xe/nguồn và semantic review. Nếu Writer bị từ chối, code trình bày fact đã chọn. Câu trả lời hỏi tuổi/ngân sách/quãng đường trước khi chốt mẫu và không lưu FAQ theo hồ sơ cá nhân. Chỉ các nguồn thực dùng mới nằm trong `source_details`.
- Nhánh này không tạo khẳng định pháp lý về tuổi/bằng lái; câu tính năng không có fact trực tiếp như ABS vẫn giữ thông báo thiếu dữ liệu. Cập nhật `README.md` và `WORK_STATUS.md`.
- Chưa chạy test hay API live trong lượt này; chưa khẳng định đầu ra thực của provider. Cần khởi động lại server để Python nhận thay đổi và kiểm live khi người dùng yêu cầu.

## Triển khai phương án cổng xác suất và nhãn Jev — 2026-10-13

- Sửa `providers.JevIntentClient`: cổng dùng `probabilities[choice]` với `INTENT_PROB_MIN` mặc định 0,6 theo PL; hai tên cấu hình P148 cũ là fallback theo thứ tự. `answer.confidence` nếu có được kiểm và ghi riêng `api_confidence`, thiếu trường này không làm response xác suất hợp lệ thất bại. `logic.ChatLab._classify_turn` so lại đúng `intent_probability`, giữ `unclear` dừng; `intent_hint` gửi hai số tách tên. Thêm `INTENT_PROB_MIN` vào danh sách env được CLI nạp. FAQ precheck giữ nguyên.
- Khi kiểm đường AI, phát hiện nhánh sau FAQ miss tham chiếu `hit.valid` dù `hit` đã bị bỏ ở lượt refactor trước; có thể gây `NameError` trên lượt live gọi source planner. Đã xóa điều kiện và nhánh FAQ-hit không thể tới sau Jev. Test red trước sửa: 15 ca, 2 FAIL + 2 ERROR đúng ở cổng xác suất/thiếu confidence và `NameError`. Sau sửa, 18/18 targeted mock tests OK; `git diff --check` exit 0 (chỉ cảnh báo LF/CRLF).
- Làm rõ mô tả Jev cho ý định mua xe thiếu slot, thời gian sạc so với chính sách pin, và dùng `vehicle_info` cho thông tin sở hữu/hậu mãi chung khi có nguồn. Không tự chốt “Xe nào có ABS?”; không thêm intent mới. Profile, nhiều ý và tồn kho real-time vẫn cần kiểm trong rule/LLM của leader; không sửa phần đó hoặc FAQ dữ liệu.
- Chạy lại đúng 32 câu mẫu cũ bằng Jev live, không gửi dữ liệu cá nhân: [kết quả sau sửa](jev_intent_live_after_fix_20261013.json) đối chiếu [trước sửa](jev_intent_live_20261013.json). 32/32 response hợp lệ, **25/26** câu ánh xạ trước trùng nhãn (trước: 23/26), **30/32** qua cổng xác suất (trước: 27/32). Đổi nhãn: `rec_buy` unclear→recommend_vehicle, `info_charge` battery_policy→vehicle_info, `gap_warranty` battery_policy→vehicle_info. `rec_abs` vẫn vehicle_info thay vì mapping recommend_vehicle, cần team chốt. `gap_profile` và `gap_inventory` vẫn dưới ngưỡng; intent `unclear` có thể qua ngưỡng nhưng router vẫn hỏi lại.
- Usage sau sửa do API báo: 28.878 input tokens, 4.667 output tokens, 0,00121288 USD; latency trung bình 804 ms, trung vị 778 ms. Câu mẫu này đã dùng để chỉnh mô tả nên **chỉ là development regression**, không phải accuracy holdout; `eval/golden/intent_cases.json` vẫn rỗng. Không tuyên bố kết quả rule/FAQ/LLM đầu-cuối.

## Phương án khắc phục sau đánh giá live — 2026-10-13

- Theo yêu cầu “cho ra phương án khắc phục”, đã ghi thứ tự, vị trí sửa và kiểm tra dự kiến vào [spec](../spec/04_jev_decision.md) và [task](../task/04_jev_decision.md). Ưu tiên cổng xác suất theo PL (sửa cả adapter và router), sau đó chốt các ranh giới 14 nhãn, cuối cùng đánh giá trên tập nhãn độc lập; profile/multi-intent/tồn kho là điểm phối hợp với chủ sở hữu rule/LLM.
- Đây là kế hoạch dựa trên 32 kết quả live đã ghi; **chưa sửa `providers.py`/`logic.py`, chưa chạy test mới và chưa gọi API thêm** trong lượt lập phương án. Không đổi FAQ hay thêm intent khi nhãn hậu mãi/chủ đề ngoài MVP chưa được team chốt.

## Đánh giá Jev live và độ bao quát 14 intent — 2026-10-13

- Gọi trực tiếp `JevIntentClient.classify(question, {})` với model `typesafe/jev-1.13`, không gọi FAQ, Writer, rule hoặc LLM; input là 32 câu đã có trong `acceptance/golden_cases.py`, `baseline_cases.py`, `state/faq.json`, `social_faq.json` và prompt PL. Không dùng hội thoại cá nhân. Kết quả từng câu, top-3 xác suất, confidence, ngưỡng, thời gian và usage: [jev_intent_live_20261013.json](jev_intent_live_20261013.json).
- 26 câu được ánh xạ trước sang 14 intent để đối chiếu: **23/26 trùng nhãn (88,5%)**. Đây là tỷ lệ khớp với nhãn do người rà ánh xạ từ tài liệu dự án, **không phải accuracy holdout độc lập**; `eval/golden/intent_cases.json` vẫn rỗng. Mỗi intent có ít nhất một câu đối chiếu, nhưng `installment_request`, `find_showroom`, `out_of_scope`, `unclear` chỉ có một câu; chưa đủ chứng minh khả năng tổng quát. 6 câu còn lại là probe không gán nhãn đúng/sai.
- Ba lệch nhãn: `Tôi muốn mua xe` → `unclear` (0,95) thay vì `recommend_vehicle`; `Xe nào có ABS?` → `vehicle_info` (0,99) thay vì `recommend_vehicle`; `Amio S2 sạc tiêu chuẩn mất bao lâu?` → `battery_policy` (confidence 0,54, không qua ngưỡng) thay vì `vehicle_info`. Hai câu đầu có thể chấp nhận cách hiểu khác vì thiếu yêu cầu gợi ý rõ hoặc thuộc dạng tìm xe theo thuộc tính; cần người sở hữu taxonomy chốt nhãn, không tự tính là lỗi chắc chắn. Đối chứng hai câu gợi ý xe rõ trong FAQ đều được `recommend_vehicle` 1,0.
- 6 probe độ bao quát: `Tôi là học sinh` → `unclear` 0,42, không qua ngưỡng; câu hỏi vừa giá vừa sạc → `vehicle_info` 1,0 (chỉ một nhãn); bảo hành xe ngập nước → `battery_policy` 0,30, không qua ngưỡng; bảo dưỡng định kỳ → `vehicle_info` 0,47, không qua ngưỡng; ưu đãi tháng này → `vehicle_info` 0,61; tồn kho showroom → `find_showroom` 0,58, không qua ngưỡng. `profile` là dữ kiện cho rule/session theo PL; multi-intent vẫn cần giữ nguyên câu gốc cho LLM. Bảo hành xe, bảo dưỡng, ưu đãi và tồn kho thiếu nhãn riêng, đang rơi vào nhãn rộng/không chắc; riêng tồn kho real-time nằm ngoài MVP PL nên cần từ chối/giải thích đúng khả năng, không tự triển khai tool.
- Tất cả 32 request đánh giá nhận response hợp lệ, không lỗi API. Có 27/32 quyết định qua cổng confidence hiện tại, 5 không qua. Trung bình 737 ms/request, trung vị 666 ms; usage API báo 24.686 input tokens, 4.667 output tokens, chi phí 0,00103681 USD. Các tổng này không tính một smoke request kết nối chạy trước bộ 32 câu; không gồm FAQ/LLM hay mạng của ứng dụng đầy đủ.
- **Sai lệch hợp đồng cần quyết định:** prompt PL mục 4 yêu cầu cổng theo xác suất intent cao nhất (`INTENT_PROB_MIN` 0,6), còn `providers.py` hiện dùng `answer.confidence` riêng (`P148_JEV_INTENT_MIN_CONFIDENCE`). Probe tồn kho trả xác suất cao nhất 0,61 nhưng confidence 0,58; PL sẽ cho qua, code hiện hỏi lại. Không sửa adapter trong lượt đánh giá này; cần chốt theo PL trước khi thay cổng và hiệu chuẩn ngưỡng.
- Kết luận phạm vi: 14 nhãn bao phủ các luồng nghiệp vụ đơn lẻ đã liệt kê trong PL nhưng **không tự biểu diễn đầy đủ** câu khai hồ sơ, yêu cầu nhiều ý, và một số chủ đề hậu mãi/ưu đãi. Chưa có bằng chứng để khẳng định 14 nhãn bao quát mọi câu thực tế; cần nhãn độc lập nhiều lượt và người sở hữu taxonomy duyệt các trường hợp chồng lấn.

## Hoàn tất boundary Jev/FAQ intent-only — 2026-10-13

- Theo yêu cầu làm nốt các phần còn lại, giữ ranh giới `require_jev` từ phần trước; bỏ hẳn lần tra FAQ thứ hai sau Jev. Trên lượt độc lập an toàn, code thử social exact rồi FAQ grounded exact/verified alias một lần trước Jev. Pending/revision/context hoặc `require_jev=True` đi thẳng Jev; intent nghiệp vụ đủ tin cậy chuyển AI source planner với câu gốc, context và hint, không replay FAQ sau Jev. FAQ có intent `complaint` bị chặn ngay tại precheck dù Jev gán nhầm intent khác. `smalltalk` sau Jev dùng câu trả lời code.
- Test red trước sửa: 4 ca lỗi tái hiện complaint FAQ replay, lần tra FAQ thứ hai, social FAQ replay khi pending, và social exact đi sai thứ tự. Sau sửa, kiểm tập trung bằng Python bundled: `-B -m unittest discover -s chat_cli_lab/tests -p test_jev_upstream_priority.py -q` → 10/10 OK; `git diff --check` exit 0, chỉ có cảnh báo chuyển LF/CRLF. Mock test, không gọi provider thật. Bộ test cũ đang bị xóa theo yêu cầu trước; không khẳng định full suite đạt.
- Đối chiếu spec/task: precheck một lần, upstream priority, complaint block và context-sensitive skip đạt theo mock; không triển khai mask/rule. Tự rà thấy helper còn đường `after_intent` không thể tới và nhánh `validate_hit` với danh sách rỗng; đã bỏ để trace không ngụ ý có lần kiểm FAQ sau Jev.
- Dữ liệu đánh giá hiện có: `state/faq.json` 302 mục, gồm 184 `grounded` và 118 `review_only` (đếm tĩnh); `eval/golden/intent_cases.json` là `[]`. Không có tập câu hỏi/context độc lập gắn nhãn phù hợp để tính FAQ correct-hit rate hoặc Jev intent accuracy/confusion matrix. Không suy các số đó từ mock hay kho FAQ.
- File của lần hoàn tất này: `logic.py`, `tests/test_jev_upstream_priority.py`, `spec/04_jev_decision.md`, `task/04_jev_decision.md`, `PLAN_JEV_THEO_PL.md`, `README.md`, `LOGIC_AND_JEV.md`, nhật ký này và `../WORK_STATUS.md`. Bước tiếp theo khi có nhãn thật: chạy đánh giá riêng FAQ hit và Jev 14-intent; sau đó thảo luận kết quả.

**Thời điểm:** 2026-10-11 (Asia/Bangkok). **Trạng thái:** đã triển khai riêng phần 04; dừng trước phần 05.

## Nhật ký theo bước

1. Đọc `../WORK_STATUS.md` trước, sau đó `AGENT.md`, `spec/04_jev_decision.md`, `task/04_jev_decision.md`, kế hoạch Task 3 và code/test. Phát hiện Jev cũ vừa xét FAQ vừa phân loại message type/intent; `contract.validate_faq_decision` từ phần 01 chưa nối vào runtime. Kế hoạch Task 3 gộp kiểm FAQ hit, trong khi phân chia hiện tại đặt kiểm điều kiện hit ở phần 05; theo spec/task 04, chỉ đưa quyết định Jev tới ranh giới có kiểu và tạm đi FAQ miss.
2. Đổi `providers.JevClient.decide` chỉ hỏi `relevance` và, khi có shortlist, `selected_key` giữa `none`/`c0`…`c3`. Mã ánh xạ key đầy đủ, tránh đụng tiền tố. `reason` là mã chẩn đoán do code tạo từ choice, **không phải lời giải thích tự do của Jev**. Response gồm FAQDecision đã kiểm và trace `raw_response`/answers/usage/ánh xạ ứng viên. Sai schema, key lạ, mâu thuẫn, confidence sai bị lỗi; nhãn unrelated dưới ngưỡng 0,8 thành uncertain.
3. Nối validator vào `logic.ChatLab._classify_turn`, kể cả provider giả. Timeout/lỗi API/hợp đồng chuyển FAQDecision thành `selected_key=null`, `relevance=uncertain`, confidence 0; ghi loại lỗi và trace sẵn có. Writer tiếp tục diễn giải intent cho backend cũ trên nhánh FAQ miss. Chưa đưa selected key vào `parsed.faq_candidate`, nên cache live không thành hit trước kiểm điều kiện phần 05. Nhãn unrelated mới chỉ là quan sát, chưa chặn. `main.py` in trace mới; sửa bộ đo baseline nhận usage/fixture mới; ghi chú tài liệu `LOGIC_AND_JEV.md` là ảnh chụp cũ.
4. **Test riêng lần đầu:** `python -m unittest discover -s chat_cli_lab/tests -p test_jev_decision.py -v` → 5/5 OK. **Test chung lần đầu:** CLI 60 test, 3 FAIL + 15 ERROR; acceptance 62 test, 2 FAIL. Nguyên nhân: fixture cũ còn cho Jev quyết định intent và vài fake writer không có `interpret`; assertion cũ chờ live FAQ hit hoặc exception Jev. Chuyển fixture và assertion theo hợp đồng phần 04, giữ test kiểm luồng writer, sự kiện Jev mỗi lượt và sourced fallback.
5. **Test chung giữa chặng:** CLI 60/60 OK, acceptance 62/62 OK. Sau đó tự phản biện thấy choice FAQ + unrelated ở confidence thấp có thể lọt qua vì key bị bỏ trước kiểm mâu thuẫn; đã chặn theo **choice gốc**. Thêm kiểm response phải là object, test confidence thấp không chọn FAQ, và lưu nguyên response trong trace.
6. **Đo live chỉ trên baseline tổng hợp được cho phép:** lần thử trong sandbox lỗi DNS `URLError`; chạy lại với quyền mạng. Một câu thử “Lương tôi 8 triệu/tháng” → `uncertain`, 0,35. Sau đó gọi Jev trực tiếp với shortlist rỗng cho 8 câu đầu của các ca development đã chọn, không gọi writer, FAQ test không cần SQLite, không chạy holdout: `faq_same_condition=related 0,58`; `faq_changed_condition=related 0,58`; `out_of_scope=unrelated 0,98`; `missing_fast_charge=related 0,64`; `want_to_buy=related 0,66`; `income_8_month=uncertain 0,40`; `multi_question=related 0,67`; `evo_variants=related 0,13`. **Từ chối nhầm 0/7 ca liên quan trên mẫu này**; ca ngoài chủ đề 1/1 được nhận. Đây là quan sát live nhỏ, chưa phải tỷ lệ lỗi tổng quát. Không dùng nhãn unrelated để chặn cho tới khi có tập đánh giá lớn hơn ở phần định tuyến.
7. **Test cuối sau thay đổi code cuối:** `python -m unittest discover -s chat_cli_lab/tests -p test_jev_decision.py -v` → **6/6 OK**; `python -m unittest discover -s chat_cli_lab/tests -p 'test_*.py' -q` → **61/61 OK**; `python -m unittest discover -s chat_cli_lab/acceptance -p 'test_*.py' -q` → **62/62 OK**; `git diff --check` exit 0. Dùng Python `C:\Users\DELL\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe`, `PYTHONUTF8=1`, `TEMP`/`TMP` trỏ vào `chat_cli_lab/tests`. Không gọi API lại sau khi chỉ bổ sung field trace giữ nguyên request/decision.

## Đối chiếu spec và task

- Jev chỉ chọn FAQ/none và related/unrelated/uncertain: **đạt**; request không hỏi intent/message type, test kiểm tập câu hỏi gửi đi.
- Có FAQDecision typed và trace kể cả shortlist rỗng: **đạt**; câu rỗng shortlist vẫn hỏi relevance; trace gồm raw response và usage.
- Sai schema, key lạ, mâu thuẫn, timeout và confidence yếu: **đạt** theo fake provider/runtime; fallback uncertain, không tự nhận FAQ hit.
- Đo từ chối nhầm trước khi dùng unrelated chặn: **đạt trong phạm vi mẫu 8 câu live**; cổng chặn chưa bật, vì mẫu không đủ chứng minh an toàn.
- Kiểm điều kiện và dùng cache hit: **chưa làm theo ranh giới phần 05**. Kế hoạch Task 3 gộp nội dung này nhưng `spec/05_faq_hit_validation.md` là phần tiếp theo riêng.

## File và giới hạn

Sửa/tạo: `providers.py`, `logic.py`, `main.py`, `baseline_runner.py`, `live_baseline_runner.py`, `LOGIC_AND_JEV.md`, `tests/test_jev_decision.py`, `tests/test_config.py`, `tests/test_flow.py`, `tests/test_composition.py`, `acceptance/test_target_behavior.py`, `acceptance/test_invariants.py`, `spec/04_jev_decision.md`, `task/04_jev_decision.md`, `AGENT.md`, `description/04_jev_decision.md`, `../WORK_STATUS.md`.

Không sửa Data v4, `.env` hay FAQ SQLite thật. Test chạy với FAQ `:memory:` và fake provider; đo live chỉ gửi đúng câu tổng hợp baseline. Ngưỡng 0,8 là mặc định bảo thủ và có cấu hình `P148_JEV_RELEVANCE_MIN_CONFIDENCE`; dữ liệu live hiện chưa đủ hiệu chuẩn. FAQ hit live tạm là miss cho tới phần 05, nên số lượt writer ở câu lặp có thể tăng. Bước tiếp theo chỉ khi người dùng yêu cầu: làm phần 05 kiểm điều kiện FAQ và mở hit an toàn.

## Audit toàn lab 2026-10-12

Kiểm confidence relevance độc lập với selected FAQ; scope social confidence thấp không được trả social answer. Malformed selected_key/body/content chuyển ProviderError để routing xử lý. Test jev_decision 7/7 và regression trong audit 16/16; có red trước sửa.

Đối chiếu từng phần, lệnh, log red/fix/retest, full cuối 549/549 và acceptance 62/62: [nhật ký audit](audit_logic_20261012.md). Kết quả fixture/offline và API thật được ghi riêng; giới hạn/phần live còn mở xem nhật ký tổng. Yêu cầu kiểm toàn bộ hiện tại thay giới hạn dừng sau một phần của phiên cũ.

Kiểm cuối sau hardening metadata dedup/rewrite_proof và sửa “tối đa” bị nhầm đại từ: 19 regression methods, 39 module 552/552, full v3 552/552 (31.946s), acceptance v3 62/62 (0.365s). Các số 16 regression/549 ở đoạn trước là lượt trước sửa thêm. Log cuối và trạng thái API thật nằm trong nhật ký tổng.

## Migration Jev intent theo PL — 2026-10-13

Người dùng chốt Jev intent chạy trước, FAQ Jev giữ thành call/hợp đồng riêng sau đó. Không sửa/xóa phần nhật ký lịch sử phía trên.

### Thay đổi

- `providers.JevIntentClient` gửi một Choice question với 14 intent PL; nhận phân phối `probabilities`, kiểm nhãn/kiểu/range/tổng, đối chiếu `choice` và `confidence`, rồi áp `P148_JEV_INTENT_MIN_PROB` mặc định 0.6. Trace chỉ giữ model, usage và mã lỗi; không giữ raw response/tin nhắn.
- Live CLI khởi tạo adapter riêng. `logic.ChatLab` gọi intent trước FAQ; lỗi, `unclear` hoặc confidence thấp dừng ở hỏi làm rõ; smalltalk/out-of-scope dùng template; số tiền không có cue vai trò bị hỏi xác nhận trước khi dùng; complaint bỏ qua cả exact FAQ replay lẫn FAQ Jev. Intent/confidence được truyền cho Writer như hint; FAQ `JevClient.decide` giữ nguyên hợp đồng riêng cho lượt nghiệp vụ thường.
- Thêm contract/router tests; cập nhật hai test CLI để mock adapter mới. Không thay `.env`, Data v4, FAQ chính hoặc session journal.

### Kiểm tra thật

- `python -m unittest discover -s chat_cli_lab/tests -p 'test_jev_intent.py' -v` → 8/8 OK.
- Regression Jev 7/7; exact FAQ 5/5; social FAQ 9/9; config 2/2.
- Unit suite cuối: `python -m unittest discover -s chat_cli_lab/tests -p 'test_*.py' -q` → **566/566 OK**.
- Acceptance: `python -m unittest discover -s chat_cli_lab/acceptance -p 'test_*.py' -q` → **62/62 OK**; `git diff --check` exit 0.
- Dùng Python runtime Codex với `PYTHONUTF8=1`, `TEMP`/`TMP` trong `chat_cli_lab/tests`. Không gọi API live.

### Dọn tạm và giới hạn

Đã xóa 3 `__pycache__`, `state/audit_tmp` rỗng, `state/test_tmp`, và 4 `state/tmp*`. Trước khi xóa, các bản `faq.json` trong tmp được SHA256 đối chiếu trùng `state/faq.json` (`DA6EE4525ED4981E699B8BBBF527C5102469735442ACD5026291E339043AFEB7`). Giữ nguyên `state/faq.json`, `state/sessions`, logs/eval và tài liệu review.

Chưa gọi Jev API thật, chưa đóng băng/đánh giá holdout 50 case, chưa đo intent confusion matrix/latency/cost. Vì vậy đây là migration code + offline/mock verification, chưa phải nghiệm thu PL đầy đủ. Ngoài ra, intent classifier hiện được gọi trước exact FAQ trong live nên exact FAQ có thêm một model call; call budget thực tế cần xem lại khi làm baseline/validation.

## Thu hẹp phần sở hữu — follow-up 2026-10-13

Người dùng chốt phần được giao chỉ quanh Jev và FAQ. Đã bỏ khỏi runtime phần trả template smalltalk/out-of-scope, hỏi vai trò amount ở router và truyền intent/confidence vào Writer. Giữ Jev intent contract/provider, cổng confidence/fail-closed, thứ tự intent → FAQ Jev, trace tách hai decision và complaint không replay FAQ. Những nội dung rộng hơn của PL vẫn là yêu cầu/việc của thành viên khác, không phải việc đã làm ở phần này.

Mock live-path dùng `ChatLab(mode='live')` cùng fake intent provider và fake FAQ provider, không cần API key hay network. Lệnh: `python -m unittest discover -s chat_cli_lab/tests -p 'test_jev_intent.py' -v` → **7/7 OK**. Regression cuối sau thu hẹp: Jev 7/7, exact FAQ 5/5, social FAQ 9/9, config 2/2, candidate retrieval 11/11, FAQ equivalence 24/24. Chưa gọi API Jev thật.

Sau thu hẹp scope, kiểm tra toàn bộ lần cuối: unit `python -m unittest discover -s chat_cli_lab/tests -p 'test_*.py' -q` → **565/565 OK**; acceptance `python -m unittest discover -s chat_cli_lab/acceptance -p 'test_*.py' -q` → **62/62 OK**; `git diff --check` sạch.

### Điều chỉnh FAQ theo flow leader — 2026-10-13

- **Phát hiện:** `faq_exact.lookup()` từng cho exact `review_only` vào danh sách hit khi `validate_review_exact()` chỉ xác nhận câu hỏi trùng nguyên văn và cấu trúc bản ghi; `logic.ChatLab` sau đó có thể trả nội dung đó như `faq_review_hit` kèm cảnh báo. Điều này bỏ qua yêu cầu code phải xác minh được câu trả lời trước khi FAQ được trả.
- **Sửa:** exact lookup chỉ trả cache-hit nếu FAQ `grounded` vượt `validate_hit()` (scope, conditions, fingerprint, evidence/status). Exact `review_only` được trace là `review_only_discovery_only`, không được làm fast-hit; hàng này vẫn có thể xuất hiện trong candidate search để Jev khám phá nhưng code validator không chấp nhận nó làm đáp án.
- **Giữ nguyên ranh giới:** Jev intent gate trước exact/cache; complaint và intent unclear/low-confidence không đến FAQ. FAQ grounded exact/alias giữ fast-path code-verified. Các FAQ semantic vẫn theo candidate → Jev selection/relevance → code validation → grounded answer hoặc tiếp tục AI/source path.
- **Trace:** cache-hit ghi `verified_exact_cache_after_intent`, validation đầu/cuối và lý do code xác minh; Jev FAQ được đánh dấu không gọi vì hit đến từ cache đã kiểm.
- **File sửa:** `faq_exact.py`, `logic.py`, `tests/test_exact_faq_routing.py`, `spec/04_jev_decision.md`, `task/04_jev_decision.md`, `WORK_STATUS.md`.
- **Kiểm chứng:** chưa chạy test hoặc gọi provider sau chỉnh sửa; cần chạy regression FAQ exact, candidate, Jev gate và acceptance trước khi xác nhận runtime.

### Chuẩn hóa cấu trúc FAQ JSON — 2026-10-13

**Schema cho một FAQ:**

```json
{
  "key": "<canonical key>",
  "question": "<câu hỏi chuẩn>",
  "intent": "<intent>",
  "answer": [{"text": "<nội dung>", "sources": [{"source_id": "<id>", "title": "<tên nguồn>", "url": "<url>", "evidence_level": "<mức chứng cứ>"}]}],
  "validation": {
    "status": "grounded",
    "data_fingerprint": "<fingerprint>",
    "parameterized": false,
    "version": 3,
    "conditions": {"<scope/proof/source_records/...>": "<giữ nguyên>"}
  },
  "usage": {"hit_count": 0, "last_asked_at": "<ISO-8601>", "expires_at": "<ISO-8601>"},
  "aliases": []
}
```

File hiện tại đã chuyển sang root `schema_version: 2`. `storage.py` đọc được schema phẳng cũ và schema nhóm mới; mọi lần ghi tiếp theo dùng schema nhóm mới.

- 302 mục giữ nguyên, gồm 184 `grounded` và 118 `review_only`.
- Bỏ top-level `sources` vì đã xác minh ở cả 302 mục nó bằng chính xác phép gộp `answer[*].sources`; loader dựng lại đúng list này để giữ hash/validator.
- Bỏ `conditions.schema_version` vì 184 FAQ grounded có giá trị bằng `validation.version`; loader bổ sung lại giá trị này trong bộ nhớ trước khi validator chạy. 118 review-only không có trường đó.
- Bỏ `note` ở root vì chỉ là dòng hướng dẫn, không phải dữ liệu FAQ. Không xóa câu hỏi, đáp án, nguồn, aliases, proof, scope, fingerprint, thời hạn, trạng thái hay usage.
- Kích thước file giảm từ 1,187,725 xuống 1,052,182 bytes (giảm 135,543 bytes, khoảng 11.4%). JSON parse/round-trip và các bất biến số lượng/field được kiểm ngay trong migration. Chưa chạy unit/acceptance suite sau đổi loader/exporter.

## Cập nhật theo luồng leader — 2026-10-13

**Quyết định người dùng:** bỏ phần Jev semantic FAQ riêng đang có; đi theo luồng leader. Jev chỉ phân loại intent. FAQ chỉ là cache exact/alias được code kiểm chứng; miss chuyển qua AI source planner, nhận câu hỏi gốc + context + intent/confidence advisory. Không tạo alias semantic bằng AI trong runtime này.

**Thay đổi thực hiện:**
- `logic.py`: bỏ `JevClient.decide()` cho FAQ và `decide_social()`; bỏ AI review FAQ equivalence trong luồng chính. Giữ exact/verified-alias code lookup, validation status/scope/conditions/source/freshness, và không trả `review_only`. Smalltalk/out-of-scope dừng ở code sau Jev intent.
- `logic.py`/`providers.py`: truyền `intent_hint` (intent, confidence, threshold, `advisory_only=true`) cùng câu hỏi gốc/context đến source planner; system prompt nêu rõ đây chỉ là gợi ý, phải đối chiếu ý người dùng và grounding theo evidence.
- `main.py`: live CLI không còn khởi tạo Jev FAQ client; vẫn khởi tạo Jev intent + Writer.
- `tests/test_jev_intent.py`, `test_exact_faq_routing.py`, `test_config.py`, `test_social_faq.py`: cập nhật mock cho intent-only, FAQ code hit/miss, hint forwarding, không gọi FAQ Jev; temp test config nằm trong `state/` để tránh quyền temp mặc định của sandbox.
- Đồng bộ `spec/04_jev_decision.md`, `task/04_jev_decision.md`, `PLAN_JEV_THEO_PL.md`, `README.md`, `LOGIC_AND_JEV.md`. Nhật ký lịch sử trước đó trong file này giữ nguyên.

**Kiểm thử cuối:** `$py -B -m unittest chat_cli_lab.tests.test_jev_intent chat_cli_lab.tests.test_exact_faq_routing chat_cli_lab.tests.test_config chat_cli_lab.tests.test_jev_decision chat_cli_lab.tests.test_social_faq -v` — 30/30 đạt sau cập nhật. `git diff --check` sạch. Dùng Python runtime đóng gói tại `C:/Users/DELL/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe`. Không gọi Jev API/Writer API thật.

**Tự rà soát:** exact/alias hit vẫn phụ thuộc validator code; cache miss dùng AI evidence path; Jev FAQ không còn được gọi từ `ChatLab` hoặc khởi tạo CLI. `JevClient`/equivalence modules và tests legacy vẫn nằm trong repo để phục vụ các harness/đánh giá lịch sử khác; không xóa artifact/dữ liệu người dùng.

**Còn mở:** chưa chạy full unit/acceptance regression, chưa gọi API thật, chưa đo holdout 50 câu. Mask/rule và xử lý amount-role trước Jev chưa thuộc thay đổi này. `git diff --check` đã sạch.

## Live Jev intent smoke test — 2026-10-13

Đã gọi trực tiếp Jev (`typesafe/jev-1.13`) bằng ba câu tổng hợp, không có dữ liệu cá nhân. Chỉ gọi `JevIntentClient` để kiểm hợp đồng phân loại intent; không gọi Writer hoặc luồng trả lời.

| Nhãn kỳ vọng | Nhãn Jev | Max probability trong adapter | Kết quả | Latency |
|---|---|---:|---|---:|
| `vehicle_info` | `vehicle_info` | 1.0 | accepted, ngưỡng 0.6 | 1,582 ms |
| `complaint` | `complaint` | 1.0 | accepted, ngưỡng 0.6 | 653 ms |
| `out_of_scope` | `out_of_scope` | 1.0 | accepted, ngưỡng 0.6 | 784 ms |

Tổng ba request tuần tự: 2,325 input tokens, 436 output tokens, chi phí báo cáo $0.00009785, tổng latency 3,019 ms. Cả ba response được adapter hiện tại chấp nhận. Lưu ý: code đang gán `decision.confidence = max(probabilities)` và kiểm tra confidence API bằng giá trị đó; đây là lỗi hợp đồng vì API mô tả `confidence` và phân phối `probabilities` là hai trường riêng. Vì vậy số 1.0 ở bảng là max probability do adapter suy ra, chưa xác nhận confidence riêng của Jev. Smoke test n=3 xác nhận API trả đúng nhãn mẫu theo adapter hiện tại, không chứng minh accuracy toàn bộ 14 intent; chưa có holdout/confusion matrix và không kiểm tra FAQ hay Writer.
## Part 1 — Tách confidence khỏi probability — 2026-10-13

**Phạm vi:** sửa contract adapter Jev intent để không dùng max probability thay cho confidence; không thay thứ tự FAQ/Jev hoặc luồng leader trong phần này.

- `providers.JevIntentClient`: vẫn kiểm `choice` trùng nhãn có probability cao nhất và kiểm map probability; đọc/kiểm `confidence` độc lập trong `[0,1]`; gate dùng confidence API.
- Cấu hình mới: `P148_JEV_INTENT_MIN_CONFIDENCE`; giữ `P148_JEV_INTENT_MIN_PROB` làm fallback tương thích. Cập nhật `main.py` để cho phép nạp khóa mới.
- Thêm regression kiểm trường hợp max probability 0.8 nhưng confidence 0.55 phải bị chặn, confidence 0.93 phải được giữ riêng, và confidence ngoài miền phải fail-closed.
- Test cuối: `python -B -m unittest chat_cli_lab.tests.test_jev_intent -v` → **8/8 OK**. `git diff --check` sạch.
- Live Jev request tổng hợp sau sửa: `vehicle_info`; confidence API 1.0; max probability 1.0; accepted ở ngưỡng 0.6; 1,421 ms; usage 781 input + 145 output tokens; cost $0.000032802. Không gọi FAQ/Writer, không gửi PII.
- **Tự rà soát:** lần live này confidence và max probability tình cờ cùng bằng 1.0; regression mock chứng minh hai giá trị được tách khi khác nhau. Một request không xác nhận độ chính xác tổng thể.
- **Ghi chú thời điểm:** phần precheck dưới đây chưa được làm tại thời điểm bàn giao Phần 1; xem kết quả Phần 2 tiếp theo.

## Part 2 — FAQ precheck trước Jev — 2026-10-13

**Thay đổi:**
- `_classify_turn` thử `faq_exact.lookup()` trước Jev chỉ trên lượt live độc lập: không pending/follow-up, revision, unresolved vehicle/session context, hoặc amount/profile parameter theo lượt (budget, income, down payment, monthly limit, term, daily distance, quoted amount, signed amount ambiguity).
- Chỉ `grounded` exact/verified-alias hit vượt validator và không thuộc intent `complaint` mới trả ngay. Trace ghi `verified_exact_cache_before_intent`; Jev và Writer không được gọi.
- Nếu precheck miss hoặc không đủ điều kiện, lượt vẫn đi Jev intent như trước. Lookup miss đã chạy được dùng lại, không gọi lặp. Complaint không replay FAQ; review-only/tampered/expired vẫn không thể trả cache.
- Thêm regression cho exact hit bỏ Jev/Writer, pending và amount giữ intent classification, cache miss, complaint, review-only, tampered/expired và alias.

**File cập nhật trong Phần 2:** `logic.py`, `tests/test_exact_faq_routing.py`, `spec/04_jev_decision.md`, `task/04_jev_decision.md`, `README.md`, `LOGIC_AND_JEV.md`, `PLAN_JEV_THEO_PL.md`, `description/04_jev_decision.md`, `WORK_STATUS.md`.

**Kiểm chứng cuối:** `python -B -m unittest chat_cli_lab.tests.test_exact_faq_routing chat_cli_lab.tests.test_jev_intent -v` → **15/15 OK**; `git diff --check` sạch. Đây là test offline/mock, không gọi Jev API hoặc Writer API trong Phần 2.

**Giới hạn:** chưa chạy full unit/acceptance suite; chưa đo holdout/accuracy 14 intent. Luồng mask/rule trước Jev, phân vai số tiền và workflow tool/verifier/HITL vẫn ngoài phạm vi phần này. Không xóa file log/eval hay dữ liệu FAQ.

## Part 3 — Regression audit Jev/FAQ — 2026-10-13

**Phạm vi:** chạy full unit và acceptance để xem thay đổi Jev/FAQ có phá contract khác không; chỉ sửa lỗi thuộc Jev/FAQ hiện hành nếu test tái hiện được.

- Full unit command: `python -B -m unittest discover -s chat_cli_lab/tests -p 'test_*.py' -q`, với `TEMP/TMP` trỏ vào `chat_cli_lab/tests` theo hướng dẫn môi trường của repo. Kết quả: **568 tests; 60 failures, 12 errors**.
- Acceptance command: `python -B -m unittest discover -s chat_cli_lab/acceptance -p 'test_*.py' -q`, với `TEMP/TMP` trỏ vào `chat_cli_lab/tests`. Kết quả: **62 tests; 39 failures**.
- Sau hai lượt broad suite, chạy lại phạm vi trực tiếp: `python -B -m unittest chat_cli_lab.tests.test_exact_faq_routing chat_cli_lab.tests.test_jev_intent -q` → **15/15 OK**.
- Đối chiếu: các test trực tiếp của Jev intent, verified exact FAQ hit/miss, complaint, review-only và context/amount guard đạt. Nhiều test broad vẫn assert `JevClient`/`selected_key`/FAQ semantic selection; ví dụ acceptance `test_every_live_turn_calls_jev_including_faq_hit` yêu cầu gọi Jev trên cache-hit, trái với spec hiện hành. Acceptance suite import `CompatibilityChatLab`, không phải CLI production `ChatLab`. Một số test khác kiểm behavior pricing/tool/session hoặc temporary SQLite ngoài phần Jev/FAQ.
- Tự phản biện: không thể kết luận full project regression đạt từ 15 test mục tiêu; hiện có 72 unit fail/error và 39 acceptance fail chưa được phân loại từng ca. Không đổi runtime để ép legacy assertions pass vì chúng mâu thuẫn với quyết định Jev intent-only hoặc nằm ngoài ownership phần này. Chưa có bằng chứng cho thấy các fail broad là lỗi trong phần code Part 2.
- **File sửa trong Phần 3:** `description/04_jev_decision.md` và `WORK_STATUS.md` chỉ để ghi kết quả. Không sửa/xóa test, runtime, FAQ dữ liệu thật, log hoặc eval. Dọn ba thư mục FAQ tạm (`faq.sqlite3` + `faq_view.md`) do broad test tạo trong `state/`.
- **Trạng thái:** audit đã bàn giao nhưng full suite chưa đạt. Việc cập nhật test legacy theo contract mới cần một phần riêng, có scope cụ thể; chưa bắt đầu.

## Part 4 — Dọn Jev FAQ legacy theo flow leader — 2026-10-13

- Xóa `JevClient` (FAQ relevance/selected_key/social selection), `validate_faq_decision`, `WriterClient.assess_faq_equivalence`, `route_after_faq`, `SocialFAQ.jev_candidates()` và `should_probe_jev()`. Runtime còn `JevIntentClient`; FAQ exact/verified-alias do code kiểm.
- Xóa suite chuyên Jev FAQ cũ: `test_jev_decision.py`, `test_faq_candidates.py`, `test_faq_equivalence.py`, `test_faq_gate_trace.py`, `test_evaluation16.py`; xóa các live runner cũ phụ thuộc API Jev FAQ, `evaluation16.py`, `live_baseline_runner.py`, `description/keyword_candidate_retrieval.md`. Giữ log/eval JSONL và FAQ dữ liệu.
- Bỏ các assertion test dựa trên Jev relevance hoặc alias semantic; chuyển test cache lưu lại sang mock intent và canonical exact khi kiểm cache hit. Rà lại runner `run_natural_writer_checks.py` để không tham chiếu suite đã xóa.
- Test cuối sau cleanup và cập nhật fixtures: nhóm 11 module Jev/FAQ đạt **141/141**; `git diff --check` đạt. Không chạy full suite toàn lab hoặc acceptance.
- Auto-review từ chối xóa trọn `test_faq_hit.py` vì suite có kiểm tra validator FAQ code hiện hành. Giữ phần validator, gỡ riêng test routing Jev-selected cũ; flow mới được kiểm bởi `test_exact_faq_routing.py`.
- Không gọi API Jev live; không sửa FAQ JSON hoặc log/eval.

## Phần 1 mới — Nhận ưu tiên từ bộ mask/rule — 2026-10-13

- **Phạm vi:** chỉ tạo ranh giới nhận tín hiệu buộc Jev ở Jev/FAQ. Bộ mask/rule thuộc người khác và chưa có module gọi trong checkout; không tự tính mask hoặc vai trò số tiền.
- **Code:** `ChatLab.answer(message, require_jev: bool = False)` truyền tín hiệu qua `_answer_with_pending`, `_answer_turn` đến `_classify_turn`. Khi `True`, bỏ qua FAQ chính/social ở cả hai vị trí; Jev phân loại intent. Nếu adapter Jev vắng mặt, hỏi làm rõ và không gọi Writer. Trace phân biệt `skipped_by_upstream_jev_priority` với cache miss. Lượt thường giữ hành vi hiện có.
- **Test lần đầu:** `python -B -m unittest discover -s chat_cli_lab/tests -p test_jev_upstream_priority.py -v` → 5 test, 1 ERROR do test tự đưa `{}` vào đường sau Jev vốn cần `normalized_message`. Đã đổi test setup dùng `parse_message` thật.
- **Test sau sửa test setup:** cùng lệnh với Python đóng gói ở `C:\Users\DELL\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe` → 5/5 OK. Test mock kiểm FAQ bình thường có thể hit trước Jev; ưu tiên từ upstream không gọi FAQ chính/social cả trước/sau Jev; public `answer` truyền cờ trên đường live có planner; thiếu adapter fail-closed; cờ sai kiểu bị từ chối.
- **Đối chiếu spec/task:** Jev chỉ phân loại intent; không chọn FAQ. Ưu tiên upstream không tự quyết định intent hoặc vai trò tiền. CLI chưa được nối với bộ mask/rule, nên test chỉ chứng minh ranh giới sẵn sàng nhận tín hiệu; không tuyên bố flow leader end-to-end đã hoàn tất.
- **Tự rà soát:** phát hiện trace ban đầu sẽ ghi `code_verified_cache_miss` dù cache không hề được tra khi `require_jev=True`; đã đổi reason/path thành `skipped_by_upstream_jev_priority`. Bộ test legacy đã bị dọn khỏi `chat_cli_lab/tests` trước phần này; tạo duy nhất test mới cho hợp đồng hiện hành.
- **Kiểm tra cuối sau thay đổi cuối:** gọi Python đóng gói nêu trên với `-B -m unittest discover -s chat_cli_lab/tests -p test_jev_upstream_priority.py -q` → **5/5 OK**. `git diff --check` trên file phần này không có lỗi whitespace; Git chỉ cảnh báo chuyển LF/CRLF. Không chạy full unit/acceptance đã bị dọn, không gọi API live.
- **Còn mở:** phần 2 bỏ lookup FAQ lần hai trên luồng thường; phần 3 chặn mọi FAQ `complaint`; đo hit FAQ và chất lượng Jev ở bước riêng. Không gọi API live, không sửa dữ liệu FAQ thật.

## Jev intent live — 100 câu mới, 4 nhóm — 2026-10-13

**Phạm vi và cách lập nhãn:** soạn 100 câu tổng hợp mới trước khi gọi Jev, 25 câu mỗi nhóm đồng nghĩa/khác nghĩa/lỗi gõ/so sánh, trong `jev_100_cases_20261013.json`. Nhãn `expected_provisional` do người đánh giá đặt trước khi xem output, chưa được team duyệt; không trùng nguyên văn với 32 câu development trước đó. Context rỗng, gọi trực tiếp `JevIntentClient.classify`; không chạy FAQ, mask/rule, Writer hoặc toàn bộ chat. Giữ nguyên code/prompt/ngưỡng Jev ở lượt đánh giá này.

**Kiểm dữ liệu trước chạy:** JSON parse được; đúng 100 câu khác nhau, 25/nhóm, đủ 14 nhãn dự kiến, không có nhãn ngoài hợp đồng và không trùng nguyên văn bộ 32. SHA-256 của file case được lưu trong file kết quả để kiểm tra nhãn đã cố định trước lượt gọi.

**Kết quả API live:** lần đầu trong sandbox cả 100 lượt lỗi DNS `getaddrinfo failed`, không tính vào đánh giá Jev. Thử một câu công khai ngoài sandbox được phản hồi hợp lệ, rồi chạy lại 100 câu: 98 phản hồi hợp lệ, 2 lỗi provider tạm thời (`comparison_19`, `comparison_21`). Chỉ thử lại đúng 2 câu này một lần; cả hai sau đó hợp lệ. Lỗi đầu và `retry_count` được giữ trong `jev_100_live_20261013.json`. Kết quả cuối **100/100 phản hồi hợp lệ**, trong đó **94/100 trùng nhãn đối chiếu tạm**, **97/100 đạt cổng xác suất 0,6**, **4/100 đạt cổng nhưng lệch nhãn đối chiếu**, 3 câu `unclear` được Jev chọn đúng nhưng router thực tế vẫn hỏi làm rõ.

| Nhóm | Trùng nhãn tạm | Qua cổng 0,6 |
|---|---:|---:|
| Đồng nghĩa | 25/25 | 25/25 |
| Khác nghĩa | 23/25 | 24/25 |
| Sai chính tả | 24/25 | 25/25 |
| So sánh | 22/25 | 23/25 |

**Sáu ca lệch nguyên nhãn đã ghi trước khi gọi:**

| ID | Nhãn tạm → Jev | Xác suất; qua cổng | Nhận xét |
|---|---|---|---|
| `different_meaning_12` | `installment_info` → `deposit_request` | 0,82; có | Câu “Đặt cọc có phải là khoản trả trước khi vay mua xe không?” chồng lấn; cần duyệt nhãn tạm. |
| `different_meaning_19` | `compare_vehicles` → `vehicle_info` | 0,55; không | “Xe A và xe B xe nào có ABS?” có thể là so 2 xe hoặc hỏi xe nào có tính năng; cần áp dụng quy ước người dùng vừa chốt cho feature lookup. |
| `typo_18` | `deposit_request` → `vehicle_info` | 0,96; có | “Dat coc xe cần bao nhieu tien?”; lỗi rõ với nhãn tạm, độ chắc chắn của Jev không bảo đảm đúng. |
| `comparison_05` | `compare_vehicles` → `vehicle_info` | 0,60; có | “So mức bảo hành của xe A và xe B.”; Jev bỏ mất hành động so sánh. |
| `comparison_07` | `compare_vehicles` → `vehicle_info` | 0,54; không | “So trọng lượng hai mẫu A và B.”; cũng bỏ mất hành động so sánh. |
| `comparison_16` | `cost_estimate` → `compare_with_gasoline` | 0,61; có | Câu vừa yêu cầu số tiền cho 100 km vừa đặt xe điện cạnh xe xăng; cần chốt ưu tiên tính toán hay so sánh. |

**Thấp ngưỡng nhưng đúng nhãn:** `comparison_06` = `compare_vehicles` với xác suất 0,59, nên router sẽ hỏi lại dù nhãn dự đoán trùng nhãn tạm. Hai ca lệch dưới ngưỡng là `different_meaning_19` và `comparison_07`. Tổng usage báo từ 100 phản hồi hợp lệ: 90.447 input tokens, 14.607 output tokens, chi phí API báo $0,00379877; thời gian xử lý lượt thành công trung bình khoảng 1.287 ms, median 818 ms. Các số này chỉ cho Jev trực tiếp, không gồm phần chat khác.

**Đối chiếu/tự rà soát:** 14/14 nhãn có câu dự kiến và đều xuất hiện trong dự đoán, nhưng số câu/nhãn không đều (3–17), nên không suy ra 14 nhãn bao quát lưu lượng người dùng thật. Câu tổng hợp do một người đặt, nhãn chưa được chủ sở hữu taxonomy duyệt và một số ca chồng lấn như bảng trên; **94/100 chỉ là tỷ lệ trùng nhãn tạm trên bộ mới, không phải accuracy đã xác nhận**. Không sửa nhãn sau khi xem dự đoán để tăng điểm. Không dùng 100 câu này để chỉnh prompt rồi tiếp tục gọi chúng là holdout. Không có kiểm chứng chất lượng nguồn, FAQ hit, câu trả lời cuối, session hoặc mask/rule.

**Bước tiếp theo:** chủ sở hữu taxonomy duyệt 3 ranh giới `feature lookup vs compare`, `deposit vs installment`, `numeric cost vs gas comparison`; dùng câu thực đã ẩn danh và nhãn độc lập để đo lại trước khi đổi prompt/ngưỡng. Nếu chỉ sửa một lỗi rõ trong phần Jev, ưu tiên câu đặt cọc sai chính tả và câu so sánh 2 xe, rồi kiểm trên tập mới khác.

## Chốt luồng Jev → nguồn → đáp án — 2026-10-13

- Người dùng xác nhận câu hỏi “xe nào có tính năng”, ví dụ “Xe nào có ABS?”, là `vehicle_info`. Đã làm rõ `INTENT_DESCRIPTIONS` và hướng dẫn Choice trong `providers.py`: hỏi danh sách xe có tính năng → `vehicle_info`; xin tư vấn nên mua mẫu nào theo nhu cầu → `recommend_vehicle`. Đồng bộ quyết định hiện hành vào spec/task. Không đổi 14 nhãn, ngưỡng hay FAQ.
- Đối chiếu đường code hiện có, không viết lại: `logic.py::_classify_turn` thử FAQ exact/verified alias an toàn trước Jev; FAQ miss gọi Jev; gửi câu hỏi gốc/context và `intent_hint.advisory_only=true` cho `plan_with_context`. `source_context.py` mở chứng cứ theo đợt; `source_answers.py` kiểm danh tính/scope nguồn; `logic.py::_source_answer` chỉ gửi nguồn được chọn sang Writer và kiểm phần diễn đạt. Intent không map cứng sang FAQ key, fact hoặc đáp án; sau Jev không tra FAQ lần nữa.
- Kiểm dữ liệu chỉ đọc cho ví dụ ABS: `data_v4/structured/vehicles.json` có 19 xe với các khóa feature USB/reverse/auto_hold/side_stand_sensor/pedals, không có ABS; `data_v4/rag/processed/rag_chunks.jsonl` không tìm thấy ABS/chống bó cứng; file FAQ 302 mục không có câu hỏi ABS. Đường source planner hiện dùng dữ liệu đã xử lý này nên không có chứng cứ để nêu tên xe có ABS. Không tự điền tên xe hoặc sửa Data v4/phần leader.
- Lượt này sửa mô tả Jev và tài liệu theo quyết định người dùng, không gọi API và không chạy test sau sửa; kết quả 100 câu trước đó là **trước** thay đổi mô tả, không được dùng làm chỉ số sau sửa. Chỉ đối chiếu tĩnh code và dữ liệu.

## Trang HTML kiểm tra Jev/FAQ cục bộ — 2026-10-13

- **Yêu cầu:** trang đơn giản nhập câu và xem đường FAQ/Jev. Tạo `jev_faq_lab.html` và cầu nối `jev_faq_lab_server.py`; chạy `python -B jev_faq_lab_server.py` từ `chat_cli_lab`, mở `http://127.0.0.1:8765/`. Server chỉ bind localhost và giữ API key phía Python. Jev riêng gọi API với context rỗng. Nút FAQ→Jev dùng `ChatLab._classify_turn` hiện hành, không có Writer; FAQ gốc được copy sang thư mục tạm, xóa khi reset/đóng server.
- **Giới hạn bắt buộc:** lần thử kiểm luồng đầy đủ FAQ→Jev→AI bị auto-review từ chối vì AI planner có thể gửi catalog/RAG nội bộ tới API ngoài mà yêu cầu hiện tại chưa cấp phép rõ. Sau từ chối, đã bỏ endpoint Writer khỏi server và sửa HTML để chỉ kiểm FAQ/Jev. Endpoint cũ `/api/chat` hiện trả 404; không có đường cho AI source planner/Writer trong trang này. Trang ghi rõ đây không phải đáp án đầu-cuối khi FAQ miss. Không thử lách việc bị từ chối.
- **Kiểm lần đầu:** HTTP GET `/` = 200, `/api/health` = 200; input rỗng = 400. Jev riêng câu công khai “Xe nào có ABS?” = `vehicle_info`. Boundary cùng câu = FAQ miss, Jev được gọi. “Xe nào rẻ nhất?” = FAQ hit, Jev không được gọi; `require_jev=true` bỏ qua FAQ. File FAQ gốc so SHA-256 trước/sau không đổi.
- **Tự rà và chỉnh:** boundary khi thiếu Writer ban đầu trả mã nội bộ `unresolved`, dễ bị hiểu là Jev chưa phân loại; đổi mã giao diện thành `jev_classified` nếu Jev đã qua cổng, vẫn giữ `decision_source` để chẩn đoán. Đổi nhãn giao diện từ “đặt lại phiên” sang “đặt lại FAQ thử” vì mỗi câu hiện được kiểm độc lập. Đồng bộ README.
- **Kiểm cuối sau sửa:** GET HTML 200 (6.314 bytes); health `jev_ready=true, ai_writer_enabled=false`; `/api/jev` ABS 200 → `vehicle_info`; `/api/boundary` ABS 200 → `jev_classified`, `verified_exact_cache_miss`, Jev called; `/api/boundary` “Xe nào rẻ nhất?” 200 → `faq_hit`, `verified_exact_cache_before_intent`, Jev not called, answer 168 ký tự; `/api/chat` = 404; reset = 200; SHA-256 FAQ thật không đổi. Đây là kiểm localhost + Jev live một câu, không kiểm API Writer hoặc đáp án cuối.

## Bổ sung nút Jev → đáp án, bỏ FAQ — 2026-10-13

- **Phạm vi và quyền gửi dữ liệu:** người dùng đồng ý rõ cho trang thử gửi câu hỏi và các mục catalog/RAG P-148 cần thiết tới API AI cấu hình trong `.env`. Thêm nút thứ ba và endpoint `/api/full` gọi `ChatLab.answer(question, require_jev=True)` với `JevIntentClient` và `WriterClient` thật. Dùng bản sao FAQ tạm; nút này luôn bỏ qua lookup FAQ, nhưng đáp án đủ điều kiện có thể được lưu vào bản sao. Cấu hình tool execution giữ như CLI live hiện tại: tắt.
- **Tách phiên:** đường boundary vẫn chỉ chạy `_classify_turn` với dummy Writer; đường đầy đủ giữ `ChatLab` riêng để có ngữ cảnh hội thoại. Nút reset xóa cả hai trạng thái và bản sao FAQ. Trace trả nhãn/xác suất Jev, đường FAQ, trạng thái và ID nguồn, Writer cùng trạng thái lưu FAQ; không trả API key hoặc dữ liệu phiên đầy đủ. HTTP chỉ bind `127.0.0.1`; POST bắt buộc JSON, chặn Origin khác trang local.
- **Kiểm lần đầu:** Python AST parse `jev_faq_lab_server.py` đạt; `git diff --check` không báo lỗi whitespace. Server mở mặc định trong sandbox không cho client ngoài sandbox kết nối; khởi động lại trong môi trường được duyệt rồi `/api/health` báo cả hai key đã có.
- **Live 1, câu công khai “Giá VinFast Evo200 là bao nhiêu?”:** Jev gọi và trả `vehicle_info`, xác suất 1,0; FAQ path `skipped_by_upstream_jev_priority`; AI selection `status=none`, không chọn nguồn, đáp án nói thiếu dữ liệu; Writer được gọi nhưng rewrite bị từ chối vì `rewrite changed number`, FAQ không lưu. Đây là kết quả thật của provider, không gọi là đáp án đúng.
- **Live 2, sau reset, câu công khai “VinFast Evo200 đi được bao nhiêu km mỗi lần sạc?”:** Jev gọi, `vehicle_info` 1,0, bỏ qua FAQ; planner chọn `catalog:vinfast-evo:range_km` ở mức `related_only`; câu trả lời có cảnh báo chưa đủ để kết luận trực tiếp và dẫn nguồn về Evo 83 km, không khẳng định số của Evo200. Writer rewrite cũng bị từ chối vì `rewrite changed number`; dùng fallback có nguồn, không lưu FAQ. Ca này cho thấy route đầu-cuối hoạt động nhưng chất lượng chọn nguồn/Writer chưa đạt câu mẫu này; không sửa phần leader trong lượt làm UI.
- **Tự rà và chỉnh:** nút đầy đủ lúc thiếu AI key có thể bật lại sau một thao tác khác; thêm `writerReady` để luôn giữ nút tắt. Làm rõ checkbox chỉ áp dụng cho nút FAQ→Jev, và reset xóa cả phiên. README ghi rõ dữ liệu gửi đi và giới hạn tool.
- **Kiểm cuối sau chỉnh UI:** GET `/` có nút `id="full"` và `/api/full`; health `jev_ready=true, ai_writer_enabled=true`; reset 200; SHA-256 FAQ gốc trước/sau vẫn `717AF58A0F3F85D85C48A200F68C3DDC5C7A21F97C64E654CF595107E03D7644`. Hai lượt live ở trên chạy trước chỉnh duy nhất về trạng thái nút trong HTML; không gọi lại API vì backend không đổi.

## Rút gọn đáp án và mở nguồn theo yêu cầu — 2026-10-13

- **Yêu cầu mới:** AI viết ngắn theo dữ liệu có sẵn; mỗi ý có link nguồn ngắn; chỉ khi người dùng yêu cầu mới hiển thị nguyên văn nguồn/metadata. Ca “Xe nào có ABS?” chỉ có 5 tài liệu tính năng không chứa ABS, nên không được biến chúng thành danh sách xe có ABS.
- **Thay đổi:** đường `_source_answer` giữ `related_only` thành thông báo thiếu chứng cứ ngắn, không render các tài liệu không chứng minh đáp án; vẫn giữ tài liệu đã chọn ở `source_details` để xem khi yêu cầu. Với `direct`, Writer nhận cờ `concise`, được bỏ fact ngoài câu hỏi; local check vẫn chặn số/đơn vị/xe/ngày mới và URL/citation do Writer tạo, reviewer kiểm độ đủ theo yêu cầu thay vì mọi chi tiết nguồn. Proof FAQ ghi cờ `concise` để replay cùng quy tắc. Nếu Writer bị từ chối, dùng thông báo ngắn thay cho dump nguồn.
- **Giao diện:** các marker `[n]` do code gắn được thay bằng link URL nguồn trong đáp án; citation metadata và text tài liệu không hiện trong trace mặc định. Người dùng bấm `Xem nguồn chi tiết` hoặc nhập `nguồn chi tiết` trong nút full mới thấy nội dung đã chọn. Nguồn được chuyển bằng textContent/DOM và chỉ nhận URL HTTP(S).
- **Giới hạn:** lượt này không chạy test hoặc gọi API live theo chỉ dẫn cấp trên cho task hiện tại. Đã khởi động lại server localhost ở cổng 8765 để nạp Python mới; chưa có kết quả xác nhận chất lượng Writer sau thay đổi. FAQ thật và Data v4 không bị sửa. Luồng tool giữ nguyên.

## Câu so sánh tổng quát xe điện–xe xăng — 2026-10-13

- **Quan sát người dùng:** “xe điện có ích lợi gì so với xe xăng” → Jev `compare_with_gasoline` 1,0, planner `related_only`, chọn hai chunk `common_misconceptions` không giải thích lợi ích; sau thay đổi trước đó, UI nói thiếu dữ liệu nhưng vẫn hiện hai chunk này khi mở nguồn chi tiết.
- **Kiểm dữ liệu:** tìm trong `data_v4/rag/processed` và `data_v4/structured` không thấy chứng cứ về ưu điểm/lợi ích xe điện so với xe xăng. Hai FAQ gần chủ đề trong `state/faq.json` ở trạng thái `review_only`, chỉ nói thiếu dữ liệu xe xăng để so sánh chi phí. Không lấy `common_misconceptions` làm chứng cứ cho lợi ích.
- **Quyết định của người dùng:** cho AI dùng kiến thức chung và ghi rõ chưa kiểm chứng. Triển khai riêng cho câu định tính tổng quát được Jev gắn `compare_with_gasoline`, không có mẫu xe hay yêu cầu số liệu/chi phí. `WriterClient.general_comparison` trả tối đa hai câu không số, hãng, URL/citation; code thêm nhãn chưa kiểm chứng và không gắn nguồn/không lưu FAQ. Nếu API từ chối hoặc nội dung sai giới hạn, vẫn trả thiếu dữ liệu. `source_details` chỉ có khi status `direct`; các chunk `related_only` không còn được hiển thị như nguồn cho đáp án không dùng chúng.
- **Giới hạn kiểm chứng:** chưa gọi API live hoặc chạy test sau sửa theo chỉ dẫn cấp trên cho task hiện tại; không có bằng chứng rằng câu trả lời kiến thức chung sẽ được provider chấp nhận. Không thay dữ liệu P-148, không tạo nguồn giả và không áp dụng kiến thức chung cho so sánh định lượng/mẫu xe cụ thể.

## Gộp link nguồn trùng trong trang thử — 2026-10-13

- Người dùng đưa đáp án có nhiều fact Evo/Amio cùng trỏ lại URL sản phẩm tương ứng; citation `[2]` là nguồn metadata không có URL, nên hiển thị thô gây khó hiểu.
- Chỉ sửa lớp HTML: bỏ marker citation `[n]` khỏi phần văn bản hiển thị, thu thập citation đã dùng, gộp theo URL và liệt kê mỗi URL một lần ở dòng `Nguồn` dưới đáp án. Nguồn không có URL hiện tên và `(không có link)`; không mượn URL sản phẩm để gắn sai cho fact từ nguồn nội bộ. Trong phần nguồn chi tiết, link trùng cũng chỉ thêm một lần.
- Giữ nguyên answer/citation JSON từ backend và FAQ proof; không sửa fact, source ID hoặc URL dữ liệu. HTML được đọc lại mỗi GET nên người dùng chỉ cần refresh. Chưa chạy test/API live sau sửa theo chỉ dẫn cấp trên; chưa xác nhận hiển thị trực tiếp bằng browser.
