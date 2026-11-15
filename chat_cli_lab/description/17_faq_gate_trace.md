# Mục 4 — gate, trace và FAQ trùng

Ngày 2026-10-12. Tiếp theo các mục 1–3; chỉ xử lý gate/replay/trace và admission FAQ trong lượt này.

## Nguyên nhân và yêu cầu

Đọc WORK_STATUS/AGENT/spec/task17, kế hoạch FAQ và code hiện tại. Các docs task17 là cleanup lịch sử; phạm vi sửa hiện tại dựa trên chuỗi mục 1–4 đã chốt.

- eligible trước bắt scope giống nguyên dict: price_type=unspecified khác purchase_with_battery dù cả hai replay cùng fact giá mặc định gồm pin. Jev đã chọn key vẫn bị bỏ sang planner.
- Logic xóa selected_key khi pending/revision, hoặc thay bằng AI decision, nhưng chưa ghi quyết định Jev trước đó và lý do loại. Provider bỏ key dưới threshold nhưng trace chưa có summary ngưỡng.
- Key FAQ dựa vào wording câu gốc. Hai câu được writer/semantic verifier chuẩn hóa về cùng canonical, cùng nguồn/phạm vi vẫn có thể tạo hai row.
- exact_question chỉ nhận một canonical duy nhất. Alias đã kiểm vẫn đi Jev; hai row cũ có cùng canonical có thể làm exact miss.

## Cách sửa

1. **Replay cùng điều kiện:** cho phép khác riêng price_type unspecified/includes-battery khi mỗi price fact khớp lookup mặc định của scope đang hỏi. Mọi scope khác vẫn bị loại; không áp dụng cho giá chưa pin, lăn bánh, private/tool/related-only. Replay dùng original_question và stored scope đã được kiểm; không viết lại metadata để ép key khớp.
2. **Không vượt confidence/relevance:** hit bị low_confidence hoặc relevance_not_related không được replay bằng confidence giả 1. Ngưỡng provider giữ nguyên (mặc định 0.8, code-equivalent 0.7); không dùng probability thay confidence. Confidence non-finite/sai kiểu bị chặn.
3. **Trace:** provider.faq_selection giữ raw key/option, confidence, threshold, accepted và reason. decision.faq_gate giữ quyết định Jev ban đầu, provider gate, exact checks, suppression pending/revision, validation đầu/cuối và replay reason. Quyết định cuối vẫn ở faq_decision; CLI/JSON hiện có hiển thị/lưu trường mới, không cần sửa serializer.
4. **Exact/alias:** faq_exact mở proposal canonical/alias, kiểm nguồn/payload hash/scope/TTL/disputed trước trả. Alias hợp lệ đi 0 model calls và cập nhật usage; không ghi im lặng thành hài lòng. Nhiều row exact được kiểm từng row; kế hoạch chứng cứ xung đột không chọn tùy tiện. Review-only exact vẫn có nhãn chưa kiểm chứng theo quyền người dùng đã chốt.
5. **Ngăn tạo row trùng:** chỉ khi canonical mới có rewrite proof đã kiểm, direct source plan/records giống row đang valid và scope tương thích, dùng key cũ + thêm alias câu mới. Payload/proof gốc và user_confirmed giữ nguyên; JSON restart vẫn replay đúng key. Không gộp vì cùng xe/cùng con số. Không gộp tool, related-only, expired/disputed, thay nguồn/điều kiện hoặc thiếu canonical proof. Revision replacement vẫn đi quy trình cập nhật riêng.

Không chạy migration xóa FAQ thật. Hai row cũ an toàn cùng canonical vẫn có thể trả exact bằng source replay; dữ liệu cũ còn nguyên. Canonical null hoặc canonical khác cách viết chưa đủ để tự suy tương đương và gộp: alias semantic review vẫn cần thiết.

Files: logic.py, providers.py, faq_equivalence.py, verified_cache.py, storage.py; faq_exact.py mới; tests/test_faq_gate_trace.py, tests/run_live_faq_gate_trace.py mới; test_exact_faq_routing.py cập nhật theo contract alias hiện hành. Tài liệu README/LOGIC_AND_JEV/PLAN_FAQ_GATE_AI/description17/WORK_STATUS. Không sửa Data v4, .env hoặc FAQ thật để test.

## Test đầu và tự phản biện

Baseline equivalence 24/24 và natural_writer 31/31. Regression đầu 5 ca: 2 failures (gồm pin không replay, tạo key trùng), 3 errors (thiếu gate trace). Sau sửa đầu 5/5 đạt. Output đầu quan sát trong phiên, không dựng artifact lại.

Suite đầu 513 test còn một failure của test lịch sử yêu cầu alias phải gọi Jev. AGENT hiện hành đã quy định exact/alias đã kiểm 0 model calls. Cập nhật test vẫn yêu cầu storage.exact_question không coi alias là canonical, nhưng runtime replay alias qua gate riêng; không bỏ kiểm proof hoặc đổi golden acceptance.

Tự rà thêm expiry/disputed, giá chưa pin cùng canonical không gộp, confidence non-finite, low confidence/uncertain không bị replay nâng thành approved, revision/pending giữ raw choice, duplicate cũ/conflict exact, JSON restart và user_confirmed. Fixture alias tampered đầu dùng chính original_question còn tự replay bằng metadata gốc độc lập với alias; đổi fixture sang câu alias khác wording để kiểm đúng alias hash. Giữ output trước sửa tại [checks trước tự rà](faq_gate_trace_checks/summary_before_self_review.json).

Phát hiện early alias hit chưa cập nhật alias usage; sửa để alias đang dùng không bị TTL coi là bỏ không. Test kiểm hit_count tăng nhưng user_confirmed vẫn false.

## Test cuối

Python C:\python\python.exe, unittest discover từng suite, PYTHONUTF8=1, TEMP/TMP trong chat_cli_lab/tests. Kết quả **17/17 riêng, 519/519 chung, 62/62 acceptance**, 0 failures/errors/skips. py_compile và git diff --check đạt (chỉ có cảnh báo LF/CRLF).

Artifacts: [summary](faq_gate_trace_checks/summary.json), [riêng](faq_gate_trace_checks/targeted_final.txt), [chung](faq_gate_trace_checks/tests_final.txt), [acceptance](faq_gate_trace_checks/acceptance_final.txt). Dedup/proof/JSON restart đo bằng providers controlled; không trình bày thành đo độ chính xác semantic model thật.

## Live cuối và đối chiếu

Mỗi ca có RAM FAQ mới, seed giá Evo công khai bằng providers controlled; lượt hỏi dùng Jev/Vilao thật tại hai API được phép. Không nạp lịch sử thật/FAQ thật, không xuất raw provider response hoặc secrets. Bộ development nhỏ, không phải holdout độc lập.

| Ca | Đường chạy | Jev / Vilao calls | Ý nghĩa |
| --- | --- | --- | --- |
| GIA EVO! | alias/exact → FAQ | 0 / 0 | Trả row đã kiểm |
| Evo có giá bao nhiêu? | canonical exact → FAQ | 0 / 0 | Trả row đã kiểm |
| Giá mua gồm pin Evo | Jev → AI equivalence → FAQ | 1 / 1 | Raw c0=0.78 dưới threshold0.80; không phải Jev accepted rồi bị gọi AI thừa |
| Evo bao nhieu tien | Jev → replay FAQ | 1 / 0 | c0=0.90 accepted, không gọi AI |
| Giá Evo chưa pin | Jev → nguồn/writer/verify | 1 / 3 | c0=0.50, không dùng giá gồm pin; hai row khác điều kiện là hợp lệ |
| Giá + sạc đầy Evo | Jev → nguồn/writer/verify | 1 / 3 | none, không trả nguyên FAQ chỉ giá |
| Giá Viper | Jev → nguồn/writer/verify | 1 / 3 | none, không trả giá Evo |
| Thủ đô Pháp | Jev → out_of_scope | 1 / 0 | Dừng trước Vilao |

Tổng Jev6/Vilao10, source_error0; hai ca 0 model calls, một Jev accepted hit 0 Vilao. [Từng ca](live_faq_gate_trace.jsonl), [summary](live_faq_gate_trace.summary.json). Live chạy trước bổ sung cuối alias usage; test cuối bao phủ thay đổi usage, không chạy lại API chỉ để kiểm counter.

## Giới hạn và bàn giao

Jev vẫn có thể chọn sai nghĩa khi scope giống; prompt/contract/confidence là lớp đánh giá nghĩa, code chỉ chứng minh nguồn/phạm vi còn hợp lệ. Không tự tạo alias từ Jev choice; alias mới cần review hoặc writer canonical proof. Không cam kết mọi paraphrase được chọn; live0.78 là ví dụ còn cần AI.

Bốn mục đã triển khai và có log riêng. Dừng sau mục 4. Các giới hạn trước vẫn còn: parser chưa đọc “8% một năm” thành annual interest ref, full expansion có thể tốn thêm token/call và writer có thể bị từ chối khi rewrite không đạt. Chưa sửa những vấn đề đó trong lượt này.
