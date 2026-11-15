# Writer tự nhiên, FAQ và alias có giới hạn — 2026-10-11

## 1. Yêu cầu và phạm vi

Người dùng yêu cầu triển khai writer viết lại câu hỏi chuẩn và đáp án rồi lưu, alias trỏ cùng FAQ, tránh phình dữ liệu; test và test lại. Đã đọc WORK_STATUS, AGENT, spec12/task13/description13, code và log FAQ hiện hành. Source/tool WriterClient production được thay; QueryFrame/fixtures lịch sử giữ validator literal. Kế hoạch thu gọn toàn context nguồn vẫn chưa triển khai.

Quyền live đã có trong phiên: câu/ngữ cảnh tổng hợp và FAQ/chứng cứ công khai tới Vilao; writer payload công khai cũng được user cho phép trước đó. Lượt này chỉ kiểm writer/verifier tại https://api.vilao.ai/v1/chat/completions. Không gửi lịch sử thật, hồ sơ riêng, toàn catalog; không sửa Data v4/.env/FAQ thật, không branch/stash/commit/push. FAQ test RAM hoặc thư mục tạm dưới tests, được dọn bởi TemporaryDirectory.

Điều kiện đạt: diễn đạt không trùng literal được hiển thị/lưu; câu chuẩn do AI viết cùng nghĩa; source/tool và cảnh báo còn đúng; reject bản sai/lỗi review; FAQ/alias reuse đúng lời đã lưu không gọi writer/verifier; alias bounded/dedup/TTL/cleanup và invalidation có test; log phân biệt controlled/live.

## 2. Thiết kế và thay đổi

- `natural_writer.py`: kiểm cấu trúc part, số, cặp giá trị–đơn vị, xe, ngày hiệu lực, URL/citation/PII. Writer có thể đổi từ và trật tự từ trong từng part, nhưng giữ ID/thứ tự/coverage; không gộp/bỏ part. Nguồn do code gắn, không nhận citation từ model.
- Writer có thể đưa các điều kiện số có thật của đúng record vào lời đáp (ví dụ tốc độ thử30km/h/người lái65kg), không coi mọi số mới là bịa. Allowance chỉ từ record có text/sources trùng part gốc; không lấy số từ phần của xe khác. Tráo giá trị–đơn vị bị chặn. Mã policy kỹ thuật chứa ngày không được đếm như một ngày hiệu lực thứ hai; ngày trong nội dung vẫn phải giữ đúng, kể cả đổi ISO sang ngày/tháng/năm.
- `WriterClient.compose_grounded` nhận natural_rewrite cho production source/tool; AI viết canonical_question và answer_parts tự nhiên. Không tóm tắt bỏ fact/bullet; canonical null nếu không public hoặc đáp án thiếu/related-only. Không thêm hồ sơ/constraint/xe vào câu chuẩn. Raw user question và revision_feedback tách để feedback sửa văn phong không đổi mục tiêu factual.
- Nếu text/canonical đổi, gọi `verify_rewrite` riêng: từng part phải entailed và complete; câu chuẩn phải equivalent. Review JSON/type/id/order được code kiểm nghiêm. Không chắc/lỗi/không được nguồn hỗ trợ → fallback câu nguồn, không lưu bản viết lại bị bác. Literal nguyên chứng cứ/reference code không cần review thêm.
- Lưu lời rewrite thực tế, canonical do AI viết và rewrite_proof (hash evidence/items, context vehicle, canonical, acceptance). Cache dùng original_question/scope làm identity ổn định, không dùng văn phong canonical làm key mới. Mỗi hit replay nguồn/tool hiện tại, kiểm proof/hash và cấu trúc; không gọi model để kiểm lại lời từng được chấp nhận. Legacy schema3 không có proof vẫn kiểm literal như trước; không tự nâng FAQ cũ.
- Original question và canonical đã kiểm có alias tự động khi scope tương thích. Writer có thể ghi rõ default giá gồm pin trong canonical; chỉ cho khác price_type từ unspecified sang purchase_with_battery khi projection đúng nguồn/điều kiện hiện tại, không nới pin/vùng/loại chi phí tùy ý. Câu chuẩn đã lưu có thể hit ngay; “chưa gồm pin” không được dùng nhầm.
- Feedback sau alias dùng FAQ.original_question và key gốc, không biến alias thành FAQ khác khi sửa. Khi câu gốc/scope/selection/records/tool replay không đổi và lời mới được kiểm, giữ alias có hash cũ hợp lệ và cập nhật binding sang đáp án mới. Khi nguồn/điều kiện thay đổi, clear alias; disputed/TTL/tamper tiếp tục chặn. Alias được code kiểm scope/source lúc dùng lại; không giữ alias bằng việc đổi hash nếu hash cũ đã sai.
- Bảng faq_alias chỉ giữ câu, key, scope/hash, created_at/last_asked_at/hit_count, không sao chép answer/evidence. **Tối đa32alias/FAQ**, gồm alias tự động; dedup bằng fold/case/whitespace/punctuation hiện hành. Không dùng30ngày thì không hit; tự dọn khi mở/search, save cũng dọn key hiện tại và giới hạn số lượng; prune dọn orphan. Rewrite không gia hạn mọi alias. Thêm index usage; metadata có trong JSON export. FAQ rows hết hạn vẫn giữ lịch sử đến --prune, alias được dọn riêng.

## 3. Test đầu và tự phản biện

1.14tests đầu có2failures: timestamp fixture ở tương lai làm mới alias bị evict theo LRU; sửa fixture dùng quá khứ. Feedback sau alias nhắm câu alias, tạo key khác; sửa faq_hit.answered_question thành original_question. Sau sửa14/14đạt.
2.Full425/425đạt ở mốc đầu. Live đầu4/6đạt; mã policy chứa ngày bị đếm nhầm là fact và tên Evo trong phần chung bị coi là thêm xe. Tách metadata ID, cho ngữ cảnh xe người dùng hỏi vào part chung, nhưng reviewer vẫn phải bác claim riêng chưa có nguồn.
3.Live lượt2 đạt3/6. Range thêm30km/h và65kg có thật trong conditions nhưng guard chỉ nhìn text; thêm allowance gắn đúng record. Tài liệu bị writer tóm tắt bỏ fact và nearest thêm điều kiện: làm rõ prompt phải giữ đầy đủ part, kiểm lại allowance số/đơn vị, không nới mất coverage. Live lượt3 đạt6/6.
4.Bộ giữa chặng87targeted/435unit còn1failure: literal response/reference code của fixture cũ bị guard canonical mới coi là thêm xe. Literal chứng cứ/code reference giữ đường trusted cũ; canonical do AI đổi mới qua guard/reviewer mới. Sau sửa87/435/62đạt.
5.Phản biện thêm: cache proof phải gắn câu chuẩn thực lưu; giữ alias khi update về literal nhưng evidence không đổi; không phục hồi alias tampered; canonical không chứa profile dù không có số; ngày và cặp giá trị–đơn vị không được đảo. Thêm test restart/tool/related-only/bounds/TTL/private/canonical/default pin. Một lần chèn test gặp IndentationError; sửa vị trí block rồi chạy lại, không coi lỗi import là pass.
6.Phát hiện canonical tự nhiên đã lưu có thể chưa hit vì request_text vẫn là câu gốc; thêm canonical alias và scope projection có giới hạn. Kiểm lại canonical gồm pin vẫn hit sau sửa cùng evidence; canonical chưa gồm pin không hit.

## 4. Live và kiểm cuối

Lệnh live: bundled Python `-B chat_cli_lab/tests/live_natural_writer.py <artifact>`, PYTHONUTF8=1, chạy ngoài sandbox mạng theo quyền đã cho phép.6ca: giá Evo, quãng đường, sạc, bảo hành, liên quan chống cháy, nearest30triệu. Source selection controlled, writer và verification API thật; không đo tính đúng của source selector trong bộ này.

- `live_first.json`:4/6.
- `live_second.json`:3/6; guard đã chặn bản chưa đạt, không trả/lưu sai để ép pass.
- `live_third.json`:6/6.
- `live_final.json`:6/6; cả6first writer+verifier gọi2lượt, repeat FAQ gọi0writer/verifier và giữ đúng đáp án. Có canonical AI viết thật (giá mua gồm pin, tầm hoạt động, thời gian sạc, bảo hành, khoảng30triệu); related-only giữ null và dùng câu gốc làm FAQ.
- `recheck_live_writer_artifact.py`: chạy lại outputs live_final qua guards/cache proof mới nhất offline; `live_final_recheck.json`6/6, không gọi API. Đây là recheck output thật, không phải live mới.

Live là bộ development tự soạn, đã dùng để chỉnh prompt/guard; không phải holdout độc lập. Verifier vẫn là model cùng provider/model, khác request và vai trò; không chứng minh mọi mệnh đề đúng tuyệt đối. Code chứng minh số/đơn vị/xe/date/provenance/replay trong phạm vi guard, semantics còn phụ thuộc reviewer.

Lệnh offline cuối: `python -B chat_cli_lab/tests/run_natural_writer_checks.py final` bằng C:/Users/DELL/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe. Runner đặt TEMP/TMP trong tests, ghi TextTestRunner thật và TestResult vào natural_writer_checks/targeted_final.txt, unit_final.txt, acceptance_final.txt, summary_final.json. **Cuối94/94targeted,442/442unit,62/62acceptance**,0failures/0errors sau thay đổi runtime cuối. Các mốc425/435/438/440/441trước là lịch sử.

## 5. Dung lượng alias và giới hạn

`measure_alias_storage.py` dùng DB tạm,1FAQ,100lần chèn chuỗi alias sinh bằng code (không phải100câu được AI hiểu). Sau cùng giữ32alias, answer không đổi; table không có answer/evidence. SQLite32768→73728bytes (32→72KiB), JSON6530→40609bytes; bằng chứng `alias_storage.json`. Chỉ minh họa với chuỗi/thư mục test này, không suy kích thước cố định mỗi FAQ. Alias không làm nhân bản toàn đáp án hoặc catalog. Tổng dữ liệu vẫn tăng theo số FAQ và độ dài câu; SQLite có thể giữ free pages sau delete để tái sử dụng, không cam kết file co ngay khi prune.

Lượt viết mới thường có source selection + writer + verifier; verifier thêm1request khi rewrite thay nội dung. Đây là kiểm chứng lời mới, không phải feedback call riêng cho mọi câu. FAQ exact/alias hợp lệ vẫn0Jev/Vilao theo cơ chế hiện hành. Tool còn có review riêng. Giá/token/API hóa đơn không đo ở lượt này.

Đối chiếu: rewrite/canonical hiển thị và lưu có controlled/live evidence; source/date/number/units/conditions có guards và negative tests; alias retention/invalidation/caps/TTL/export/restart có tests; test chung giữ hồi quy. Source context đầy đủ chưa thu gọn. Parts vẫn có ID/count/order; chưa hỗ trợ writer gộp cả đáp án thành một part hoặc đổi đơn vị số. Khi writer/reviewer không đạt, dùng nguồn an toàn và không lưu bản đề xuất.

File sửa/tạo: natural_writer.py, providers.py, logic.py, verified_cache.py, faq_equivalence.py, faq_hit.py, storage.py; tests/test_natural_writer.py, live_natural_writer.py, run_natural_writer_checks.py, measure_alias_storage.py, recheck_live_writer_artifact.py; README, AGENT, LOGIC_AND_JEV, PLAN_FAQ_GATE_AI, spec/task12–14; log này/natural_writer_checks; WORK_STATUS. Mở lại CLI để nạp code mới; dừng sau writer/alias, chưa làm kế hoạch nguồn tiếp theo.

## Follow-up: fallback source answer sau khi Writer bị từ chối — 2026-10-12

Khi `natural_writer.apply` từ chối diễn đạt lại, `_source_answer` vẫn trả chứng cứ gốc an toàn. Fallback mới giữ nguyên text và citations, đổi heading Markdown thành nhãn đọc được, bỏ nhãn `THÔNG TIN NGUỒN`, và thêm lời dẫn minh bạch nếu có chứng cứ. Không nới kiểm tra entity/số/đơn vị/nguồn; log trước không lưu proposal nên chưa xác định được nguyên nhân cụ thể của `rewrite changed vehicle`. Test fallback riêng nằm trong `tests/test_source_answers.py`; test cuối source_answers 15/15, unit suite 521/521, acceptance 62/62. Fallback vẫn giữ đủ nội dung được chọn nên có thể dài khi planner chọn nhiều tài liệu.

## Audit toàn lab 2026-10-12

Bổ sung numeric sign guard sau khi tái hiện rewrite đổi dấu âm; source replay không thay semantic verifier. Test natural_writer 31/31 và regression audit. Writer rejected giữ source fallback; provider failure không được tính pass live.

Đối chiếu từng phần, lệnh, log red/fix/retest, full cuối 549/549 và acceptance 62/62: [nhật ký audit](audit_logic_20261012.md). Kết quả fixture/offline và API thật được ghi riêng; giới hạn/phần live còn mở xem nhật ký tổng. Yêu cầu kiểm toàn bộ hiện tại thay giới hạn dừng sau một phần của phiên cũ.

Kiểm cuối sau hardening metadata dedup/rewrite_proof và sửa “tối đa” bị nhầm đại từ: 19 regression methods, 39 module 552/552, full v3 552/552 (31.946s), acceptance v3 62/62 (0.365s). Các số 16 regression/549 ở đoạn trước là lượt trước sửa thêm. Log cuối và trạng thái API thật nằm trong nhật ký tổng.
