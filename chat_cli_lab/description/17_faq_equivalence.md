# FAQ tương đương, Jev và alias — 2026-10-11

## Yêu cầu, phạm vi và điều kiện đạt

Người dùng yêu cầu sửa thiết kế FAQ tương đương, ghi log và test lặp nhiều trường hợp trùng câu, cùng nghĩa, giống nhưng khác yêu cầu/điều kiện. Đã đọc WORK_STATUS, AGENT, spec/task/description05, code04/05 và tài liệu hiện hành. Kế hoạch thu gọn toàn bộ chứng cứ chỉ được ghi vào PLAN_FAQ_GATE_AI.md, chưa triển khai trong lượt này.

Người dùng cho phép bộ câu và ngữ cảnh tổng hợp mới cùng FAQ công khai tới https://openrouter.ai/api/alpha/decisions và https://api.vilao.ai/v1/chat/completions. Live không gửi lịch sử thật, hồ sơ riêng hoặc toàn catalog. Các FAQ seed được tạo bằng code/controlled provider trong RAM và kiểm nguồn thật Data v4; không coi seed này là kết quả writer live. Không sửa Data v4/.env/FAQ thật, không branch/stash/commit/push.

Điều kiện đạt: Jev nhận mô tả phạm vi; câu tương đương chưa có alias được kiểm nghĩa và replay; alias hỏi lại không gọi model; câu khác yêu cầu/điều kiện không dùng nguyên FAQ; alias hết hạn/disputed/nguồn đổi/answer đổi không được dùng; SQLite và JSON có alias; giữ hồi quy hiện hành.

## Thay đổi và lý do

1. `faq_equivalence.py` cấp answer_contract: câu chuẩn, scope, trạng thái, entity/field/text/conditions của chứng cứ. Jev có nội dung để phân biệt cùng chủ đề và cùng đáp án, thay vì chỉ đọc “giá evo”. Contract được kiểm nguồn trước khi cấp; độ dài mỗi đoạn tối đa600ký tự, tối đa20record/FAQ.
2. `providers.py` cải thiện prompt Jev về paraphrase, nhiều ý, phủ định và các loại chi phí. Không hạ ngưỡng Jev. Câu mới chưa có alias vẫn cần AI kiểm nghĩa độc lập, dù Jev đã chọn với confidence cao; replay nguồn không tự chứng minh nghĩa của câu mới.
3. `WriterClient.assess_faq_equivalence` chỉ đọc câu, ngữ cảnh và tối đa4FAQ phù hợp, trả selected_key/relation/confidence. Phân biệt equivalent/related/different/uncertain; equivalent phải đáp ứng toàn bộ yêu cầu. Chỉ equivalent confidence>=0.90 được xét lưu alias; không hạ ngưỡng để ép pass. Không dấu/viết tắt không tự làm thay đổi ý.
4. Code chỉ cho review alias khi public_request, scope khớp, literal số khớp và FAQ direct, không tool. Revalidate nguồn, hash, TTL, fingerprint, trạng thái trước và sau call. Thông tin private/phiên riêng và scope khác bị chặn. Related-only/tool FAQ vẫn dùng cơ chế exact hiện hành, chưa được alias.
5. `storage.py` thêm bảng faq_alias: normalized question, canonical_key, scope_json, payload_hash. Alias trỏ cùng FAQ, không sao chép đáp án. Rewrite/upsert FAQ xóa alias cũ để không tự truyền xác nhận nghĩa sang đáp án mới. Disputed/expiry/fingerprint/payload không đạt thì không phục vụ alias. Alias có trong JSON export; SQLite là nguồn chính.
6. Shortlist vẫn lexical tối đa4, ưu tiên exact alias. Nếu không overlap, chỉ schema3 có bounded fallback4ứng viên; đây chỉ là proposal, không là hit hay tìm kiếm semantic đầy đủ. Schema2 giữ hành vi cũ. Jev/AI/guard vẫn quyết định khả năng dùng đáp án. Bounded shortlist có thể bỏ lỡ FAQ khi DB lớn.
7. Trace/JSON ghi faq_equivalence và usage; hỏi lại alias có reason verified_alias_question và không gọi Jev/Vilao. Nếu review sai schema/lỗi/uncertain/không đủ confidence, giữ luồng nguồn hiện hành. Không biến review thất bại thành bằng chứng rằng catalog không có dữ liệu.

## Test đầu, lỗi và cách xử lý

- Test đầu riêng:43methods OK nhưng có27methods legacy bị import qua wildcard. Loại wildcard để số báo cáo không trùng. Bộ mới ban đầu16methods, sau kiểm restart/expiry/race/scope/pending/cạnh tranh là22methods; có nhiều subtests.
- Full đầu405methods:3failures do bounded fallback vô tình áp dụng schema2; sửa fallback chỉ schema3.24errors do TEMP sandbox ngoài workspace không mở SQLite/ghi JSON được; cấu hình TEMP/TMP cho runner vào chat_cli_lab/tests, không sửa runtime để che lỗi môi trường.
- Full sau đó405methods còn1error thiếu import WriterClient sau bỏ wildcard; sửa import. Runner ban đầu không discover acceptance vì dùng lại loader/top-level; dùng TestLoader độc lập cho mỗi suite.
- Bộ kiểm giữa chặng62/62riêng,410/410unit,62/62acceptance OK. Sau bổ sung cạnh tranh và sửa trace/JSON, chạy kiểm cuối với kết quả ở summary_final.json.

## Live: đo thực tế và sửa lại

Lệnh chung: bundled Python `-B`, PYTHONUTF8=1. Live đầu trong sandbox25ProviderError do mạng, không coi là25sai nghĩa. Chạy lại ngoài sandbox mạng với quyền user đã xác nhận; không đổi đích hoặc payload.

1. `tests/live_faq_equivalence.py description/faq_equivalence_checks/live_first_network.json`:25ca live components,24/25đạt. “Evo bao nhieu tien” được AI chọn equivalent nhưng confidence0.88 <0.90; false miss, không phải trả sai FAQ. Thêm chỉ dẫn không dấu/viết tắt không tự giảm chắc chắn khi ý rõ, giữ ngưỡng.
2. Chạy lại cùng25ca → `live_second.json`:25/25đạt. Đây là bộ development tự soạn, có ca dùng chỉnh prompt; không phải holdout độc lập. Bộ gồm8equivalent và17khác/mơ hồ. AI review + guard có0false hit trong bộ này. Jev raw chọn đúng ứng viên ở8/8equivalent,7/8qua ngưỡng; vẫn raw chọn c0 cho5ca không equivalent, gồm câu mua hết bao nhiêu confidence0.80. Vì vậy không tuyên bố Jev riêng đúng100%, không dùng nó một mình để nhận alias mới. Max input tokens của compact AI review trong bộ này667; đây là review FAQ2record, không phải token của toàn luồng source miss.
3. `tests/live_faq_alias_reuse.py` → `live_integration.json`:9/9ca. Production ChatLab với Jev/AI thật, seed RAM controlled, cố ý chặn source miss trong harness để không gửi full catalog.4cách hỏi mới cùng nghĩa gọi[1Jev,1Vilao], lặp mỗi cách gọi[0,0]; exact cũng[0,0].4ca âm kiểm không hit: mua hết tiền mơ hồ, lăn bánh, nhiều ý, chê đáp án. Không đánh giá chất lượng đáp án source miss trong harness này.
4. `tests/live_faq_competing.py` → `live_competing.json`:12/12ca giữa4FAQ công khai (giá Evo, quãng đường Evo, giá Evo Grand, giá Amio S2);8ca chọn đúng key và4ca không được dùng nguyên đáp án. Seed/RAM controlled, API review/decision thật.

## Kiểm cuối và đối chiếu

Lệnh: `python -B chat_cli_lab/tests/run_faq_equivalence_checks.py final`, Python bundled tại C:/Users/DELL/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe. Runner cấu hình TEMP/TMP trong tests; xuất stdout thực và TestResult. Bằng chứng nằm trong faq_equivalence_checks/summary_final.json, targeted_final.txt, unit_final.txt, acceptance_final.txt. **Kết quả cuối:63/63riêng,411/411unit,62/62acceptance**,0failures/0errors, sau thay đổi runtime cuối. Lượt test cuối trước bổ sung competing test410unit là lịch sử, không thay kết quả411hiện hành.

Test phủ: exact không dấu/case/khoảng trắng;5paraphrase rồi hỏi lặp;9câu cùng xe khác ý;9scope sai kể cả model giả lập muốn approve; mua tổng chi phí mơ hồ; confidence thấp; lỗi API/schema/key; source/hash tamper; dispute/expiry/rewrite; export/restart; recheck sau model call; pending revision; cạnh tranh giá và quãng đường. Controlled labels chỉ chứng minh code routing/guards, không chứng minh model hiểu tiếng Việt. Live components và integration ở trên cung cấp bằng chứng model riêng trong phạm vi ca đã chạy.

Đối chiếu: contract cho Jev, alias qua semantic + scope + replay, repeat0calls, invalidation và JSON có bằng chứng test. Tự phản biện phát hiện schema2 regression, import/runner lỗi và false miss không dấu; đã sửa và kiểm lại. Rủi ro còn: model có thể nhận nghĩa sai ngoài bộ ca; shortlist4hữu hạn; literal số/scope bảo thủ có thể miss cách diễn đạt tương đương; tool/related-only chưa alias. Câu “mua hết bao nhiêu” không được tự mặc định giá mua khi mơ hồ với lăn bánh.

File runtime sửa/tạo: faq_equivalence.py, logic.py, providers.py, storage.py, faq_hit.py, json_data.py. Tests/runners: test_faq_equivalence.py, run_faq_equivalence_checks.py, live_faq_equivalence.py, live_faq_alias_reuse.py, live_faq_competing.py. Docs: README, AGENT, LOGIC_AND_JEV, PLAN_FAQ_GATE_AI, spec/task04–05, log này, WORK_STATUS; artifacts faq_equivalence_checks. Mở lại CLI để nạp code mới; dừng sau sửa FAQ này.

### Hoàn tất hiển thị URL thô làm nhãn link nguồn FAQ (2026-10-14)

- **Nguyên nhân:** API sau rebuild đã trả FAQ exact với `sources[].url` đúng, nhưng frontend lấy `sources[].title` làm nhãn anchor. Nhãn trước đó là tên rút từ slug hoặc tên registry; đường chat fallback trước rebuild từng trả raw archive không có URL.
- **Sửa:** `chat_cli_lab/curated_faq.py` đặt `title=url` cho citation lấy từ trường `source`; `url` vẫn giữ cùng giá trị để frontend tạo anchor bấm được. Không đổi JSON hoặc Data v4.
- **Kiểm tra offline:** Python khởi tạo CuratedFAQ từ `src/db/faq_content.json`; câu exact “Sạc pin tại nhà thế nào cho an toàn?” trả hai source HTTPS và với mỗi source `title == url`.
- **Đang làm:** rebuild image backend để áp dụng nhãn URL lên web; chưa chạy API xác nhận sau thay đổi này.
- **Bước tiếp:** rebuild service backend; gửi lại câu exact, xác nhận runtime FAQ hit và `sources[].title/url` đều là URL; cập nhật kết quả cuối.
- **Kết quả cuối:** rebuild `docker compose up -d --build backend` thành công. POST lại đúng câu qua API đang dùng bởi frontend trả `route=faq_hit`, `faq_source=src/db/faq_content.json`, `match_type=exact`; `sources` có hai mục, cả `title` và `url` đều lần lượt là URL trang hướng dẫn pin và trang tài liệu xe máy điện. Response answer giữ nguyên, Jev/Writer không gọi.
- **Đối chiếu giao diện:** `frontend/src/features/consultation/ConsultationExperience.tsx` render anchor href=`source.url` với nhãn `source.title`; do vậy nhãn giờ là URL bấm được. Có thể cần gửi lại câu hỏi hoặc tải lại trang để thay response cũ đang nằm trong giao diện.
- **Vấn đề còn tồn tại:** không xác nhận thao tác click trong browser; response API và code render đều xác nhận đường link/nhãn.
- **Trạng thái:** hoàn tất yêu cầu hiển thị URL nguồn FAQ.
