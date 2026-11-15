# 17 — Dọn luồng cũ và cập nhật tài liệu

## 2026-10-11 — Phạm vi và điểm bắt đầu

Người dùng yêu cầu làm17 sau triển khai18 và lượt kiểm lại01–16/18. Đã đọc WORK_STATUS, AGENT, spec/task17 và code; lấy code hiện tại làm chuẩn. Phần16 có kiểm controlled đạt, nhưng không dùng live lịch sử để suy phiên bản mới đạt. Cleanup được kiểm lại offline và live trong lượt này; chưa chứng minh accuracy tổng quát.

## Bước1 — Dọn và giữ đường thay thế

- logic.py bỏ fallback writer.interpret và adapter recommend về executor nhãn cũ; mọi QueryFrame hợp lệ thực thi EvidenceExecutor hoặc cập nhật phiên có kiểu. Thiếu giao diện planner trả unresolved có lý do, không âm thầm dùng intent cũ.
- Tách rule executor API-free sang offline_runtime.py, giữ offline hoạt động. Xóa dead FAQ cache bridge. Nhãn frame_labels chỉ phục vụ trace/session, không làm kế hoạch thực thi live.
- providers.py bỏ compose cũ và cờ tool plan không còn dùng; giữ plan/compose_grounded, session/feedback/evidence/tool assessment. planner.py đổi tên legacy_interpretation thành frame_labels.
- Chính sách trả góp live chuyển vào EvidenceExecutor sau validation QueryFrame, dùng installment.advise có nguồn như trước. Offline vẫn có gate riêng. Chính sách thiếu dữ liệu và mô phỏng tool18 là hai yêu cầu khác nhau.
- tests/compatibility_fixtures.py giữ adapter interpret/compose lịch sử riêng. Bốn file tests flow/routing/composition/faq_hit và hai acceptance dùng adapter này khi cần; CLI vẫn import lớp production. Đây là tests nhãn lịch sử, không phải kiểm production AI. Tests QueryFrame/EvidenceBundle/FAQ hiện hành và8tests cleanup kiểm đường thay thế.
- main.py đổi trace “Nhãn dùng” thành “Kế hoạch dùng”. README, LOGIC_AND_JEV, PLAN_FAQ_GATE_AI, report_faq, AGENT và acceptance/README đồng bộ runtime và giới hạn.

## Bước2 — Test đầu, lỗi và cách xử lý

1. Suite316 ban đầu:2failure records và40errors. Khi tách executor đã bỏ nhầm biến parameterized còn dùng chọn route. Khôi phục biến, không phục hồi dead cache block.
2. Lượt316 tiếp theo còn3failures/2errors: fixture trả góp chưa đưa điều kiện tiền vào QueryFrame; tests money-role còn đòi nhánh legacy; phiên thu nhập thiếu câu chọn phương thức mua; test gọi provider.compose đã xóa. Sửa fixture với đúng raw spans/roles, kiểm tiền giữ vai trò qua planner/session, phục hồi bước chọn cash/installment, đổi provider test sang compose_grounded. Không đổi câu hỏi/checks evaluation.
3. Acceptance lần đầu lỗi import key_for từ adapter; sửa import từ logic. Sau sửa316tests và62acceptance đạt; thêm8tests cleanup để chặn hồi quy fallback/live dispatch/policy/CLI class.

Các lỗi đầu được quan sát qua output runner trong phiên; chưa có JSON riêng cho từng lượt đỏ này. Không ghi chúng thành các test đạt hoặc suy số pass từ failure records.

## Bước3 — Live theo quyền có sẵn, tự phản biện và sửa

Chỉ dùng5ca baseline công khai đã cho phép: faq_same_condition, faq_changed_condition, out_of_scope, missing_fast_charge, multi_question. Đích Jev `https://openrouter.ai/api/alpha/decisions`, planner/review/writer `https://api.vilao.ai/v1/chat/completions`; kiểm endpoint trước chạy. FAQ :memory:, không gửi tập thu nhập/tiền tự soạn hay scenario tool18 mới.

- Invocation đầu thiếu CASE_FILTER: NameError trước API. Lượt sandbox23attempts/0success bị ProviderError; artifact sandbox_live_attempt.json. Chạy ngoài sandbox theo quyền đã cấp, automatic review chấp thuận.
- Live đầu21/21calls thành công, checks2/5. Ca multi_question có hai bundles grounded nhưng review hạ phần giá xuống related_only, làm mất giá. Prompt cũ yêu cầu mỗi bundle đáp ứng mọi ý của toàn câu hỏi. Sửa prompt review đánh giá bundle i theo question_unit i; giữ gate nguồn/điều kiện và quyền AI chọn mức liên quan, không ép grounded luôn thành direct.
- Hai invocation kiểm lại bị chặn trước API do nhầm tên lab.env rồi biến endpoint env; sửa đọc .env và kiểm endpoint từ clients. Không in key và không sửa .env.
- Rerun riêng multi_question:4/4calls thành công,1/1check đạt; route multi, đủ giá và thời gian sạc, writer applied.
- Live cuối5ca:22/22calls thành công, checks3/5. faq_same_condition hit FAQ; out_of_scope và multi_question đạt. Writer applied3/3lượt được gọi.

### Hai ca còn lệch baseline

| Ca | Kết quả thực tế | Đối chiếu và giới hạn |
| --- | --- | --- |
| faq_changed_condition | Giá chưa gồm pin không có fact trực tiếp; related_only trích đoạn phân biệt các loại giá, có nguồn | Check cũ chưa chấp nhận related_only. Không trả lại giá gồm pin cho câu đã đổi điều kiện; không FAQ cho phần liên quan. |
| missing_fast_charge | Không có fact DC; related_only trích đoạn sạc tiêu chuẩn4.5giờ và đoạn phân biệt capability, có nhãn giới hạn | Check cũ cấm4.5giờ nên vẫn fail. Số được ghi rõ là sạc tiêu chuẩn, không thành thời gian DC, nhưng nguy cơ người đọc nhầm còn tồn tại. Không cắt đoạn nguồn/đổi checks để ép pass. |

Không tuyên bố5/5live hoặc phần16 đã vượt toàn bộ checks hiện hành. Cleanup17 hoàn thành việc tách runtime và đồng bộ tài liệu; độ đúng model và cách trình bày phần liên quan còn giới hạn nêu trên. Việc đưa đoạn liên quan khi thiếu trực tiếp là yêu cầu mới của người dùng, nên giữ kết quả thô và giải thích thay vì sửa nhãn baseline.

## Bước4 — Test cuối và đối chiếu

Runtime Python bundled ở `C:\Users\DELL\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe`, bật PYTHONUTF8=1, TEMP/TMP trỏ chat_cli_lab/tests. Runner unittest discover verbosity2 ghi JSON/text riêng; evaluation16.OUT trỏ description/17_checks, không ghi đè artifacts16 lịch sử.

```powershell
python -B -m unittest discover -s chat_cli_lab/tests -p 'test_cleanup.py' -v
python -B -m unittest discover -s chat_cli_lab/tests -p 'test_*.py' -v
python -B -m unittest discover -s chat_cli_lab/acceptance -p 'test_*.py' -v
```

| Kiểm | Kết quả thực đo |
| --- | --- |
| Cleanup17 riêng |8/8,0failure/error |
| Suite tests |324/324,0failure/error |
| Acceptance |62/62,0failure/error |
| Controlled prospective16 |8/8 |
| Holdout02 |4/4 |
| Frozen baseline offline |14/15; FAQhit offline không có AI verification để lưu |
| Live cuối, checks nguyên bản |3/5,22/22API calls thành công |
| Syntax/doc links |63Python files parse được,20links nội bộ hợp lệ |
| git diff --check |Đạt |

Đối chiếu spec/task: đã bỏ production interpret/compose và cache dead, giữ offline với tests; validated recommendation/policy/session có đường thay thế; CLI class không dùng test adapter; trace và các tài liệu yêu cầu đã cập nhật. Data v4 chỉ đọc, tests dùng DB riêng; không sửa FAQ thật/.env, không commit/push/branch/stash. Không kiểm live tool18 hay backend src.services còn thiếu ngoài phạm vi.

## Artifacts và bàn giao

[summary.json](17_checks/summary.json) tổng hợp; targeted_final/tests_final/acceptance_final .json/.txt lưu tests;16_offline_evaluation.json lưu hội thoại; live_before_review_prompt.json giữ live trước sửa;16_live_multi_question.json lưu rerun riêng;16_live_evaluation.json là live cuối. Tiền invoice chưa biết; APIusage không chứng minh chi phí toàn bộ.

Dừng sau17. Các giới hạn còn lại: live3/5theo checks cũ, đoạn sạc tiêu chuẩn có thể gây nhầm khi hỏi DC, shortlist lexical không bao phủ mọi câu, tool18 mới chỉ controlled và backend cũ thiếu services. Không tự triển khai phần mới.

## 2026-10-11 — Sửa lỗi sau bàn giao17 theo “xử lý lỗi đi”

### Nguyên nhân và test trước sửa

Hai vấn đề còn mở được xử lý trong lượt này. Nhánh evidence_review trước dùng status=related_only/none thay trạng thái chứng cứ trực tiếp; đây là hai chiều khác nhau nên trace và checks hiểu sai. Renderer bỏ bundle.missing và không nêu câu hỏi con còn thiếu. Prompt review cho phép chọn cả đoạn thông số khác điều kiện, gây nhầm thời gian sạc tiêu chuẩn thành DC.

Thêm2regression tại tests/test_evidence_relevance.py: phần hướng dẫn sạc phải giữ no_evidence/relevance riêng, không có4.5giờ và không FAQ; missing details phải được giữ. Test trước sửa23tests có2failures, đúng hai lỗi status và missing bị bỏ. Kết quả đỏ quan sát trong output phiên, không tạo artifact giả cho output chưa lưu.

### Cách xử lý và tự phản biện

- logic.py giữ units.status theo chứng cứ trực tiếp, relevance theo AI review; none/related_only có status=no_evidence. route related_only giữ nguyên. Không đổi frozenchecks hoặc coi phần liên quan là grounded.
- evidence_review.py giữ missing details, thêm canonical_question của QueryFrame đã kiểm để người đọc biết yêu cầu nào chưa được trả lời. Đổi mã trường/vehicle ID trong missing thành tên đọc được; giữ nguyên đoạn nguồn đầy đủ và citations.
- providers.py hướng AI chọn đoạn giải thích khác biệt điều kiện, tránh đoạn giá/thời gian/thông số của điều kiện khác; không hardcode đáp án hoặc ID theo xe. Chỉ bổ sung quy tắc chọn chứng cứ chung, AI vẫn chọn ID được cấp.
- Test không ép no_evidence thành direct, không nới FAQ, không cắt qualification nguồn. Những lời nhắc model chưa bảo đảm mọi câu mới đều đúng; kiểm live trên đúng phạm vi được phép.

### Test sau sửa và live cuối

Dùng cùng Python/UTF8/TEMP và unittest discover như phần trên; runner ghi artifacts mới tại17_fix_checks, giữ nguyên17_checks trước sửa.

| Kiểm | Kết quả |
| --- | --- |
| Riêng evidence relevance |23/23,0failure/error |
| Suite chung |326/326,0failure/error |
| Acceptance |62/62,0failure/error |
| Controlled prospective / holdout02 |8/8 và4/4 |
| Frozen baseline offline |14/15, giới hạn FAQhit offline giữ nguyên |
| Live5baseline công khai, checks nguyên bản |5/5,22/22API calls thành công |

Live chỉ5ca và hai đích đã được người dùng cho phép; FAQ :memory:, Data/.env đọc, không payload cá nhân mới. faq_changed_condition nêu rõ thiếu giá chưa gồm pin, giữ đoạn phân biệt loại giá và không dùng lại giá gồm pin. missing_fast_charge nêu rõ thiếu thời gian DC, AI chỉ chọn đoạn hướng dẫn capability, không đưa4.5giờ. FAQ cùng điều kiện vẫn hit, câu ngoài phạm vi và câu nhiều ý đạt; writer applied3/3lượt được gọi. Không thay checks baseline để đạt5/5.

Artifacts: [summary sau sửa](17_fix_checks/summary.json), targeted/tests/acceptance_final.json/txt,16_offline_evaluation.json và16_live_evaluation.json. README/DATA_CONTRACT/LOGIC_AND_JEV cập nhật cách đọc status/relevance; WORK_STATUS lưu trạng thái mới. Chi phí invoice chưa biết; tool18 vẫn chưa đo live trong lượt này, backend thiếu services ngoài phạm vi. Dừng sau sửa lỗi được yêu cầu.

## Bổ sung 2026-10-12 — mục 1 đồng bộ ngữ cảnh xe

Giữ xe rõ ràng dù source lỗi; FAQ/Jev/planner/tool/writer dùng cùng phạm vi câu nối và trace giữ raw/resolved question. Test cuối: riêng 15/15, suite 477/477, acceptance 62/62. Live câu nối: scope 4/4, writer validated 3/3 đáp án có chứng cứ; ca xe chưa biết còn lỗi source selection và được giữ cho mục 2. Mở đầu lỗi dùng provider giả có kiểm soát, câu nối gọi API thật; FAQ RAM. Chi tiết nguyên nhân, cách xử lý, giới hạn và artifacts tại [log mục 1](17_vehicle_context.md). Dừng sau mục 1; chưa sửa recovery ID, payload lớn hoặc gate FAQ.

## Bổ sung 2026-10-12 — mục 2 phục hồi kế hoạch chứng cứ

Gộp ID trùng hợp lệ; ID lạ/sai kiểu/quá số lượng/status sai được ghi cụ thể và cho AI sửa tối đa một lần, sau đó kiểm lại đầy đủ. Retry rỗng hợp lệ chuyển none, không lấy xe thay thế hoặc lưu FAQ. Tool/feedback đã xử lý không bị lượt sửa thay đổi. Test cuối riêng 10/10, suite 487/487, acceptance 62/62. Live cuối ba ca có lỗi đầu controlled: không source_error 3/3, writer applied 3/3; Jev 3/Vilao 7 calls. [Log nguyên nhân, cách xử lý và giới hạn](17_source_recovery.md). Dừng ở mục 2; payload/gate FAQ còn ở mục 3–4.

## Bổ sung 2026-10-12 — mục 3 context chứng cứ có đường mở rộng

Catalog đầy đủ + tài liệu chung/xe đang hỏi + mục lục phần còn lại; AI chọn read_ids theo ý nghĩa, preview không là chứng cứ. Khi thiếu/uncertain/tool sai thì mở full, bounded; unresolved mở full ngay. Bảng columns/rows giữ nguyên nội dung/số/điều kiện/nguồn. Live cuối 7 cặp: tổng input545045→488365 (-10.4%), Vilao20→22calls; 7 compact không source_error. Câu đơn giảm~38%, hai ca mở rộng tốn hơn; lãi “8% một năm” chưa thành typed ref nên tool báo thiếu input. [Log, test và giới hạn](17_source_context.md). Dừng mục3, chưa sửa gate FAQ mục4.

## Bổ sung 2026-10-12 — mục 4 gate/trace/trùng FAQ

Default/includes price chỉ cùng scope khi lookup cùng fact; Jev selected đạt ngưỡng/replay đúng nguồn trả ngay. Raw decision, confidence/threshold và suppression/validation được giữ trong trace. Exact/alias đã kiểm trả0model; writer canonical có proof + cùng source plan/records/scope dùng key cũ thêm alias, không gộp vì cùng xe/giá hoặc xóa FAQ thật. Test cuối17/17 riêng,519/519 chung,62/62acceptance. Live8ca từ public fixture controlled, followup API thật:2exact/alias0call,1Jev accepted0.90 trả0Vilao,0.78dưới0.80 vẫn1AIreview; tổngJev6/Vilao10,source_error0. [Log nguyên nhân, test và giới hạn](17_faq_gate_trace.md). Dừng sau bốn mục; lỗi parser lãi suất và chi phí full expansion còn riêng.


## Bổ sung 2026-10-14 — summary đường FAQ/API trong trace CLI

Người dùng cần phân biệt FAQ cache hit với các lần gọi Jev/API để kiểm soát chi phí. `main.py` khi bật `--trace` nay có khối `Kiểm tra FAQ/API` tóm tắt FAQ HIT/MISS, Jev Intent API, Jev trả lời trực tiếp, AI API chọn nguồn (số lượt nếu `source_context.stages` có trace), Writer, verifier, usage/cost provider trả và trạng thái lưu FAQ nếu result có.

Phân biệt `decision.intent_trace` (Jev phân loại intent) với `decision.jev_trace` (luồng Jev trả lời riêng). Trường hợp trace người dùng gửi là FAQ miss, Jev Intent API called=true, Jev trả lời riêng called=false, code chọn giá từ thuộc tính có cấu trúc, Writer và verifier called=true. `Data faq` có trong output vì `main.py` chỉ thêm trường này khi lượt lưu FAQ thành công. Không suy `Jev gốc.called=false` thành không dùng bất cứ API Jev nào.

Không chạy CLI hoặc test theo yêu cầu người dùng tự kiểm tra; chưa xác nhận output hiển thị sau thay đổi. Cost được in khi provider có trả trường cost, không tự tính giá tổng từ token.
