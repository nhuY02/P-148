# Đánh giá phần 16 — 2026-10-11 (Asia/Bangkok)

**Phần 16 đạt các kiểm thử đã đo; dừng trước phần 17.**

## Kết quả thực đo

| Nhóm | Kết quả | Giới hạn |
|---|---|---|
| Test gốc | 259 test; 0 failure records, 0 errors | Có subtest; không suy số pass bằng phép trừ đơn giản |
| Acceptance | 62 test; 0 failures | FAQ paraphrase/repeat chạy qua pipeline schema2 kiểm bằng code |
| Baseline Task02 offline | 14/15 | FAQ repeat offline không còn ghi FAQ mới |
| Holdout giữ từ Task02 | 4/4 | Nhãn tự soạn trước đó; không phải đánh giá độc lập từ người khác |
| Tập tự soạn16 | 8/8 | Lần đầu6/8; sau dùng tìm lỗi là regression, không còn unseen holdout |
| Live baseline công khai | 5/5 ca, 7 lượt | Chỉ proxy checks của fixture; không phải accuracy tổng quát |

## Live lượt cuối

API thành công 17/17: Jev 7, planner 5, writer 5. Writer applied 5/5; validator vẫn giữ nguyên gate nội dung và nguồn.
Độ trễ cả ChatLab.answer(): p50 4.609s; p95 nearest-rank 7.038s trên 7 lượt. Bao gồm API, không gồm tải DataSource. FAQ hit bỏ planner/writer. Không đặt SLA tiền/tốc độ từ mẫu nhỏ khi chưa có ngân sách người dùng.

| Thành phần | Usage thật API trả |
|---|---|
| jev | {"input_tokens": 3973, "output_tokens": 371, "cost": 0.000166866} |
| planner | {"prompt_tokens": 6415, "completion_tokens": 446, "total_tokens": 6861} |
| evidence_review | {} |
| writer | {"prompt_tokens": 3028, "completion_tokens": 271, "total_tokens": 3299} |

Chi phí invoice tổng: chưa biết. Chỉ Jev có usage.cost trong mẫu; không gán USD nếu response không nêu currency, không suy chi phí writer/planner bằng 0. API retry/model/provider có thể khác môi trường sản xuất.

## So baseline và sửa lỗi

BASELINE_REPORT hiện tại Task02 đã đo15/15 offline (median0.472ms). Nay14/15 vì hợp đồng14/15 chủ ý không tạo FAQ offline/schema1; ca này được kiểm trên pipeline mới bằng controlled provider và live, sau sửa live đã hit. Lượt baseline đầu Task02 ghi5/15 trong description02 là mốc lịch sử khác, không thay báo cáo gốc. Không so latency offline với API như cùng workload.

- Parser VND: số tiền dạng 800000 đồng chưa đọc, fuzzy đổi đồng thành đường. Bổ sung số VND nguyên/thousands và bảo vệ đơn vị tiền; regression kiểm vai trò tiền/kỳ hạn không thành ngân sách.
- Tốc độ cực đại chưa được map attribute; mở synonym chung cho tốc độ/vận tốc tối đa/cực đại, không quy tắc riêng xe/case.
- Jev chọn FAQ c0 với confidence0.72 nhưng ngưỡng0.8 làm miss. Sau baseline thực, thêm ngưỡng verified FAQ0.7 chỉ khi code_equivalent=true; gate schema2/nguồn/TTL/condition/replay vẫn bắt buộc. Ngưỡng unverified0.8 giữ; model vẫn phải chọn. Hiệu chỉnh trên mẫu nhỏ, không coi đã calibration tổng quát.
- Instrumentation ban đầu gọi nhầm planner là writer do so tên trong prompt; sửa phân loại theo vai trò đầu system prompt và chạy lại live. Số gọi17 ở lượt cuối được phân loại đúng7/5/5.

## Kiểm từng phần, sửa và đo lại

Bổ sung chọn phần liên quan 2026-10-11:21test ở tests/test_evidence_relevance.py kiểm AIreview/ID/status/source và parser bằng providers giả lập. Trace/live instrumentation có component evidence_review riêng; chưa có số live/chi phí/độ trễ mới cho bước này. Xem description/16_evidence_relevance.md.

Bổ sung ngữ cảnh/JSON 2026-10-11: 21 regression mới dùng providers giả lập; xem description/16_context_and_json.md. Số live5/5 phía trên là artifact trước các sửa này, chưa kiểm live mới cho chúng. CLI hiện xuất JSON phiên local theo yêu cầu người dùng; runtime vẫn dùng RAM, không nạp bản xuất vào FAQ.

Chạy riêng 25 file test theo phần01–16 và compatibility/acceptance; kết quả từng test/traceback ở description/16_groups_recheck.json/txt. Chạy chung sau sửa: 259 tests, 62 acceptance; số failure/error trong bảng trên. Giữ kết quả đỏ ban đầu ở description/16_tests_before_recheck.json/txt và16_acceptance_before_recheck.json/txt, không sửa artifacts cũ.

- Pending clarification: câu mới về danh sách/gợi ý/mua xe bị giữ hoặc ghép vào câu trước; thêm tín hiệu new_question và hồi quy current planner, vẫn giữ short vehicle reply.
- QueryFrame ngân sách: distinct(value,operator) across recommend units chưa chặn trước executor; chặn trước execution, không cập nhật profile/FAQ ở ca mâu thuẫn.
- Executor recommend: bỏ qua updater hồ sơ cũ nên mất tuổi/sinh viên/nghề; giữ typed profile trong RAM, không coi là chứng cứ phù hợp hoặc lưu FAQ.
- Sau kiểm CLI: greeting/profile thuần không thuộc operation catalog; thêm typed session guard (vẫn gọi Jev), không cho model xếp chào thành out_of_scope hoặc tự suy nghề thành yêu cầu recommend. Câu ghép vẫn đi planner, không có lựa chọn thì không in header lựa chọn. Câu hỏi mở sau profile không khóa pending vehicle.
- Writer prompt trước cho diễn đạt missing trong khi validator13 yêu cầu nguyên nội dung. Sửa prompt chép nguyên thứ tự từ/dấu câu, chỉ lời dẫn cho phép; không nới validator.
- Nâng positive FAQ fixture bằng pipeline schema2 + nguồn thật, adapter compose_grounded, canonical_reference và acceptance hiện hành. Không bỏ test nguồn/TTL/đổi điều kiện/tampering. Test price-only giữ daily profile nhưng không yêu cầu claim phù hợp quãng đường.

Các kiểm thử xác minh tập ca đã có; không chứng minh độ đúng tổng quát hay calibration độc lập. Một số flow/acceptance vẫn kiểm compatibility offline/interpret; nhóm07–15 và positive FAQ/repeat kiểm đường QueryFrame/EvidenceBundle/compose_grounded hiện hành. Dừng ở16, chưa dọn runtime17.

## Dữ liệu và phạm vi

FAQ thật SHA256 e56883df3c71b57a82b2d8beb46e1bbef21a41a40fa9856e80a6fce3fba5be9f là hash hiện tại sau khi người dùng đã chạy CLI thật; không khẳng định bằng hash trước khi mở CLI. Test dùng DB riêng. Data fingerprint 63011b59b19f5da6cc681364b0e2bd4919d28a99b37f2ceba7a4f9caa27d3b5a khớp baseline. Mọi ca chạy FAQ :memory:, test filesystem dùng SQLite tạm; không sửa Data v4/.env/FAQ thật, không branch/commit/push.
User đã cho phép writer payload frame/bundle với baseline công khai; không gửi tập tiền/thu nhập tự soạn lên API. Tập tự soạn mới có nhãn trước đo, file evaluation_cases16.json; after-fix chỉ là regression. Tập held-out4 từ02 không dùng để viết sửa rule. Không có bộ holdout do bên ngoài cung cấp.

Artifacts JSON ghi query/frame/fact/source/route/output/call/usage/latency, không khóa API. 16_live_network_blocked.json là lượt sandbox API lỗi, không tính thành công. Một diagnostic fullsuite thiếu TEMP gây PermissionError riêng, không dùng làm kết quả cuối.


## Cập nhật phản hồi và vòng đời FAQ (2026-10-11)

Chính sách hiện hành theo xác nhận mới của người dùng: đáp án công khai đủ chứng cứ được giữ làm ứng viên; lưu khi người dùng chấp nhận rõ, chuyển sang câu hỏi mới hoặc thoát phiên. Không phản hồi được ghi là topic_change/session_close, không được ghi thành hài lòng. Revalidate nguồn và evidence trước mỗi commit.

- AI đọc phản hồi tự nhiên trong ngữ cảnh. `other` tiếp tục planner để xử lý tin nhắn; không có câu mẫu hỏi xác nhận/chỉ chỗ cần sửa. Planner/evidence review nhận được câu hỏi mới cũng giải quyết nhãn feedback chưa rõ.
- Khi bị chê, FAQ đang dùng thành disputed, ngừng hit; AI nhận câu gốc + phản hồi để phân tích lại. Bản mới phải qua gate nguồn/writer; lưu và thay câu hỏi/đáp án cũ cùng transaction. Không đủ nguồn thì chưa thay, FAQ cũ vẫn ngừng dùng.
- Production chuyển planner lỗi/unsupported, pending mơ hồ, số âm, needs_info và thiếu chứng cứ trả góp qua AI. Lượt session thuần mà Jev chưa chắc có AI session assessment. Offline/compatibility vẫn giữ guard tách biệt.
- `/quit`, EOF/Ctrl+C hoặc kết thúc CLI một lượt ghi close. `/reset` bỏ ứng viên. Tắt cưỡng bức chưa bảo đảm commit RAM. FAQ JSON và JSON phiên ghi feedback/revision/close; `--json` một lượt vẫn một JSON object.
- Kiểm mới:24/24 test riêng,283/283 tests và62/62 acceptance đạt. Providers giả lập, chưa gọi live mới; số live và nhóm file cũ ở dưới là lịch sử. Schema/shortlist lexical12/validator nội dung nguồn vẫn là giới hạn hiện hành. Chưa thực hiện17.

Log đầy đủ: [16_feedback_faq.md](description/16_feedback_faq.md). Thoát CLI cũ và chạy lại `./run.ps1 -Mode live --trace`.

