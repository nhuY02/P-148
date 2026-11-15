# Rà logic và kiểm thử chat_cli_lab — 2026-10-12

## Phạm vi và quyền thực hiện

Người dùng yêu cầu đọc code, kiểm từng phần, sửa logic sai, ghi log và test toàn bộ; cho phép test live đến khi không tìm thấy lỗi trong bộ kiểm đã chạy. Yêu cầu này mở phạm vi ra toàn lab, thay giới hạn dừng sau một phần của quy trình cũ. Vẫn giữ chu trình test, đối chiếu, tự phản biện, sửa, test cuối.

Đã đọc WORK_STATUS.md trước code; AGENT.md, README và acceptance/README. Checkout `NguyenMinhHien`, HEAD ban đầu `98c6a9f`, không có thay đổi sẵn. Data v4/.env/FAQ thật chỉ đọc; test live dùng câu tổng hợp và store riêng, không nạp session cá nhân. Giữ cấu hình Tool18 tạm tắt ở CLI live. Không branch/commit/push.

## Tiến trình

- Baseline `unittest discover -s chat_cli_lab/tests -p test_*.py -v`: 533 tests, 24 errors vì sandbox TEMP không ghi/xóa được. Chạy lại với TEMP/TMP trỏ `chat_cli_lab/state/audit_tmp`: 533/533 OK (30.297s). Không sửa code để che lỗi môi trường. Acceptance baseline 62/62 OK (0.375s).
- Thêm 8 test regression gồm nhiều subtest. Trước sửa: 14 failures, 5 errors. Tái hiện: uncertain/provider error ở social thành từ chối; scope confidence thấp vẫn nhận social; malformed response gây AttributeError; relevance confidence invalid bị che bởi confidence chọn FAQ; source đúng ID nhưng sai xe/pin/giá/vùng/sạc vẫn hiển thị direct.
- Sửa `providers.py`, `logic.py`, `source_answers.py`, `json_data.py`. Source scope validation giữ chứng cứ sai điều kiện dưới nhãn related_only, chặn lưu FAQ; không lọc nội dung bằng từ khóa. Social uncertain/error đi luồng thường; social match thuần túy vẫn trả FAQ/refusal theo chính sách.
- Test riêng 4 module sau sửa đạt 39/39 (0.767s), log `audit_20261012_regressions_after_v2.log`. Lượt sửa đầu có 4 failures vì tên enum price_context; đã đối chiếu executor và bỏ kiểm dư, dùng `_lookup` làm chuẩn điều kiện. Log lần đầu giữ nguyên.
- Live preflight trong sandbox: exact social pass, 3 câu khác lỗi URLError; đây là lỗi mạng môi trường, không đánh giá model. Fingerprint Data v4 và SHA256 .env/FAQ/social JSON không đổi. Đang chạy lại ngoài sandbox mạng theo quyền test live đã có.
- Preflight ngoài sandbox: 4/4 turns, 3 Jev calls và 6 writer calls thành công. Full unit sau đợt đầu: 541/541 OK (32.874s).
- Tự phản biện cache: metadata JSON null/list/string gây AttributeError; FAQ schema3 cũ có hash/replay đúng nhưng chọn sai xe vẫn hit. Thêm regression (trước: 1 failure, 3 errors), kiểm kiểu metadata/candidate contract và scope khi save/hit; sau sửa nhóm cache/writer 99/99 OK.
- PII: 4 định dạng số điện thoại cách khoảng/gạch/ngoặc lọt vào FAQ; sửa detector, test hoàn toàn local. Tool compare có entities=[] và không tên xe lạ nay trả needs_info để hỏi xe, không báo no_evidence chỉ vì chưa chọn input. Nhóm kiểm privacy/tool/storage/legacy đạt 74/74.
- Live round1: 32 cases/40 turns, 1 turn failed vì URLError, 2 provider calls thất bại; 38 Jev calls, 102 writer calls. Data fingerprint và SHA256 .env/FAQ/social JSON không đổi. Đây là lượt code trước các sửa tiếp theo; không coi là final pass. Log JSONL giữ nguyên.
- Rà thủ công giá nearest phát hiện giữ anchor/tên Evo Grand ngoài 5 xe được công cụ chọn. Thêm regression nearest/minimum (2 failures trước sửa); chỉ giữ fact của xe thuộc tập kết quả số, bỏ anchor trùng tên. Nhóm sau sửa 38/38 OK.
- Tự phản biện guard: câu giá không chỉ định loại pin được phép hiển thị nhiều giá có nhãn rõ; chỉ chặn điều kiện người dùng thực sự nêu. Regression giữ giá 2 pin vẫn chặn giá 1 pin. Rà natural writer tái hiện đổi dấu âm lọt guard số; bổ sung guard dấu độc lập. Kiểm kê legacy schema3 thiếu alias_matches của snapshot và đọc sai câu gốc; sửa dùng original_question/scope, metadata hỏng trả blocked_schema3. Nhóm 105/105 OK (5.651s), log review_after_v2.
- Rà thêm nhánh dedup canonical: metadata cũ null/list/string gây 3 AttributeError; rewrite_proof bool/list/string gây 3 AttributeError khi hit. Thêm 2 regression, log `audit_20261012_dedup_before.log` và `audit_20261012_proof_before.log`; sửa kiểu metadata/proof trước dùng. Nhóm cache cuối 124/124 OK (10.201s), `audit_20261012_cache_final.log`. Full v2 551/551 và acceptance 62/62 đều OK trước sửa tiếp theo.
- Rà live phát hiện câu public “Các xe giá mua gồm pin tối đa 30tr?” bị chặn FAQ vì fold “tối” thành “toi” và nhầm đại từ “tôi”. Regression mới tái hiện 1 failure (`audit_20261012_price_scope_before.log`); bỏ nhận “tối đa/tối thiểu” làm đại từ, vẫn chặn câu “Tôi muốn mua xe tối đa 30tr”. Nhóm budget/source/FAQ/regression 84/84 OK (3.283s), `audit_20261012_price_scope_after.log`. Tổng regression cuối 19 methods, có subtests.

## Đối chiếu từng phần và kiểm cuối cục bộ

Đã đối chiếu code hiện tại với spec/task tương ứng. Những mô tả QueryFrame, literal writer và admission schema2 giữ vai trò offline/fixtures lịch sử; production dùng source selection, natural writer và cache schema3. Không sửa golden/assertion cũ để ép đạt.

Kiểm từng module sau code cuối chạy thực tế riêng 39 module, tổng **552 tests**, không failure/error/skip: [JSON theo module cuối](audit_20261012_by_module_v2.json), log `audit_20261012_by_module_v2.log`. Lượt 549 trước sửa thêm vẫn giữ ở artifact không hậu tố v2. Bảng sau ghép nhóm để tra phạm vi; một số module kiểm nhiều phần nên không cộng các hàng.

| Phần | Đối chiếu và module kiểm cuối | Phát hiện/xử lý trong audit |
| --- | --- | --- |
| 01 Data contract | contract 8, context_data 21 | Nguồn/điều kiện/fingerprint giữ nguyên; không sửa Data |
| 02 Baseline | baseline 5 | Giữ labels baseline; không dùng pass fixture thay chứng minh model |
| 03 FAQ candidates | faq_candidates 5 | Shortlist hữu hạn; alias/equivalence kiểm riêng ở phần05/17 |
| 04 Jev decision | jev_decision 7, audit_regressions 19 (dùng chung) | Confidence relevance phải hợp lệ độc lập; JSON sai kiểu thành ProviderError |
| 05 FAQ hit | faq_hit 10, exact_faq_routing 5, faq_equivalence 24, faq_gate_trace 17 | Metadata hỏng bị loại; FAQ schema3 cũ sai xe/điều kiện không được hit |
| 06 Routing | routing 8, social_faq 9 | Social uncertain/lỗi không thành từ chối; low-scope confidence không chọn social answer |
| 07 QueryFrame | queryframe_planner 15 | Giữ validator offline/fixtures; không đưa lexical gate trở lại production |
| 08 Clarification/session | clarification_session 14, session_turns 6, vehicle_context 15 | Missing input, follow-up và unknown model được kiểm; không thay xe lạ bằng xe cũ |
| 09 Evidence | evidence_executor 20, evidence_relevance 23, source_answers 15, source_context 17, source_recovery 10 | Guard explicit xe/loại pin/giá/vùng/sạc trước direct; sai điều kiện giữ cảnh báo related_only |
| 10 Budget/price/catalog | budget_recommendation 16, price_extrema 10, catalog_presentation 12 | Nearest/filter giữ đúng tập xe tính số; giá chưa nêu pin cho phép nhiều offer có nhãn |
| 11 Installment | installment_policy 14 | Thiếu hợp đồng thật vẫn báo thiếu; không bật Tool18 live trong audit |
| 12 Grounded writer | grounded_writer 11, composition 10 | Fallback giữ chứng cứ khi rewrite bị loại/provider lỗi |
| 13 Validation | answer_validation 14, natural_writer 31 | Tái hiện đổi dấu âm lọt numeric guard; thêm kiểm dấu độc lập |
| 14 FAQ storage | faq_storage 13, faq_reuse 34, feedback_faq 24 | Scope kiểm cả save/hit; chặn PII số điện thoại có định dạng; metadata/proof hỏng bị loại; không nhầm “tối đa” thành đại từ |
| 15 Legacy inventory | legacy_faq 9 | Snapshot thiếu alias_matches và câu gốc schema3 được sửa; metadata hỏng báo blocked_schema3 |
| 16 Evaluation/JSON | evaluation16 5, flow 25, storage_view 1, config 2 | JSON phiên giữ source_scope_validation; acceptance giữ fixture boundary |
| 17 Cleanup/current runtime | cleanup 8 và các nhóm source/FAQ/writer phía trên | Đối chiếu production path; cập nhật README/LOGIC/log hiện hành |
| 18 Tool answers | tool_answers 40 | Compare không input hỏi chọn xe; known + unknown vẫn giữ phần có nguồn; Tool18 live tiếp tục tắt |

Sau code runtime cuối, chạy nguyên bộ tests một lượt: **552/552 OK, 31.946s**, log `audit_20261012_final_full_v3.log`. Acceptance **62/62 OK, 0.365s**, log `audit_20261012_final_acceptance_v3.log`. Compile 110 file lab/tests/acceptance đạt; `git diff --check` đạt (cảnh báo LF/CRLF không phải test failure). Các lượt full/acceptance trước giữ nguyên artifact, không dùng số lịch sử thay kết quả cuối.

Lệnh tái hiện ở repo root, dùng Python bundled 3.12.14 vì PATH không có Python:

```powershell
$taskPython = 'C:\Users\DELL\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$env:PYTHONUTF8 = '1'
$taskTmp = Join-Path (Get-Location) 'chat_cli_lab\state\audit_tmp'
New-Item -ItemType Directory -Path $taskTmp -Force | Out-Null
$env:TEMP = $taskTmp
$env:TMP = $taskTmp
& $taskPython -m unittest discover -s chat_cli_lab\tests -p 'test_*.py' -v
& $taskPython -m unittest discover -s chat_cli_lab\acceptance -p 'test_*.py' -v
```

CLI subprocess smoke đạt **3/3**, [artifact](audit_20261012_cli_smoke.json): giá offline, exact social qua main live không model, interactive `/reset`–`/quit`; JSON phiên có đúng start/turn/reset/close. FAQ/session smoke ở TemporaryDirectory riêng trong workspace, tự dọn sau kiểm, không chạm dữ liệu thật.

## Live trên code cuối và tình trạng kết nối

Lượt `logic_audit_live_final_20261012T071006Z.jsonl` dự kiến 33 cases/42 turns nhưng ngắt sau 6 turns vì 5 turns lỗi kết nối. Không có summary hoàn tất, không coi là pass. TCP Vilao timeout 8s trong chẩn đoán; sau đó HTTPS hồi phục (OpenRouter models HTTP200, Vilao models HTTP401 không gửi credentials), xem [chẩn đoán](audit_20261012_connectivity.json).

Lượt `logic_audit_live_final_retry_20261012T071817Z.jsonl` đã hoàn tất 33 cases/42 turns: 2 turns có ProviderError/URLError khi writer, còn 40 turns không lỗi automated; 40 Jev calls, 106 writer calls, 2 provider failures. Cả 2 lượt lỗi vẫn có source fallback, không coi là pass API. Data/.env/FAQ/social JSON không đổi. Rà thủ công nhận diện thêm lỗi “tối đa” nêu trên; hardening metadata được thêm trong khi batch này chạy nên batch này không đại diện toàn bộ code cuối.

Batch `--tag final_clean` trên code sau tất cả sửa đã hoàn tất **33 cases/43 turns**: 41 turns không lỗi automated; `fast_missing` lỗi source planner URLError và `fast_typo` lỗi Jev ProviderError. 39 Jev calls, 105 writer calls, 2 provider failures. Xem [summary batch cuối](logic_audit_live_final_clean_20261012T072923Z.summary.json) và [từng lượt](logic_audit_live_final_clean_20261012T072923Z.jsonl). Tên tag không có nghĩa là batch sạch lỗi; bộ này trả exit1 vì hai provider failures.

Chạy lại đúng hai ca bằng `--tag network_recheck --case fast_missing --case fast_typo`: **2/2 đạt**, 2 Jev calls + 6 writer calls thành công, 0 provider failure. Cả hai trả related_only, giữ rõ 4.5 giờ là sạc tiêu chuẩn và thiếu dữ liệu kết luận sạc nhanh; không lưu FAQ sai điều kiện. [Summary kiểm lại](logic_audit_live_network_recheck_20261012T073732Z.summary.json), [câu trả lời](logic_audit_live_network_recheck_20261012T073732Z.jsonl). Không cộng lượt kiểm lại thành một batch 43/43 không lỗi hoặc xóa lỗi cũ.

Data v4 fingerprint cuối `1d0c4a1b7f220d94085ce689654858aae48a24da614c42f9daa61e6c88ca75f2`; hash .env/FAQ/social JSON không đổi trong cả batch cuối và recheck. Live dùng RAM FAQ riêng cho mỗi scenario. Log chứa câu tổng hợp, route/answer/nguồn được chọn/FAQ/usage/lỗi, không raw response/key/session cá nhân.

## Rà câu trả lời và kết luận trong phạm vi kiểm

- Giá chưa pin, giá Hà Nội, 2 pin và sạc nhanh được phân biệt với fact mặc định. Khác điều kiện giữ related_only/cảnh báo, không nhận thành direct hay lưu FAQ. Câu không chỉ định loại pin có thể trả một hoặc cả hai giá với nhãn rõ.
- Nearest đúng 5 xe theo độ chênh lệch, minimum giữ cả 2 xe đồng giá thấp nhất; không còn model/name anchor ngoài tập tính. Câu trần giá công khai được cache sau sửa “tối đa”. Catalog đầy đủ trả 19 xe active theo Data hiện tại.
- Câu an toàn không khẳng định sạc qua đêm/an toàn 100%; giữ điều kiện và giới hạn trong nguồn. Không lấy sạc tiêu chuẩn làm số sạc nhanh.
- FAQ repeat lưu ở lượt1; lượt2 và3 đều faq_hit, **0 Jev/0 writer calls**. Accept được ghi nhận, reject đi kiểm nguồn lại; unknown model không thừa hưởng xe trước. Sau xã giao, follow-up vẫn giữ xe trong ngữ cảnh.
- Tool18 không được thực thi trong live; yêu cầu chi phí/trả góp giữ thông tin liên quan và nêu thiếu kết quả tính. 40 tests tool kiểm executor thật/controlled; không tuyên bố live tool pass.
- Câu chỉ nêu muốn hỏi về Evo có thể trả none/related_only tùy source planner, nhưng xe vẫn giữ cho lượt giá/sạc kế tiếp. Bộ live không phải gold set đánh giá mức hữu ích của mọi lời làm rõ. Câu chính sách dữ liệu cá nhân trả thiếu nguồn, không tự bịa chính sách.
- Một số rewrite bị local/semantic validator loại; code trả source fallback có nguồn và không cache rewrite bị loại. Đây là hành vi đã thiết kế; không mặc định writer rejected là provider failure hoặc đáp án không có nguồn.

Đã hoàn tất audit/fix/log và kiểm cuối trong phạm vi bộ đã chạy. **Không còn failure/error cục bộ hoặc lỗi logic mới tìm thấy trong các câu live đã rà; lượt recheck API cuối đạt 2/2.** Batch live đầy đủ vẫn ghi 2 provider failures như thực tế. Kết quả không bảo đảm mọi câu, mọi lần model gọi hoặc mạng tương lai; verifier là model, không phải chứng minh hình thức. Không đổi golden case để che lỗi.

## File thay đổi và bàn giao

Runtime: `providers.py`, `logic.py`, `source_answers.py`, `verified_cache.py`, `faq_hit.py`, `faq_equivalence.py`, `parse.py`, `natural_writer.py`, `legacy_faq.py`, `tool_answers.py`, `json_data.py`. Test/harness: `tests/test_audit_regressions.py` (19 methods), `tests/run_live_logic_audit.py`. Tài liệu: README, LOGIC_AND_JEV, nhật ký audit này, 12 description theo phần và WORK_STATUS root. Artifacts test thật nằm cùng description; `.log` bị gitignore theo cấu hình sẵn nhưng vẫn có trên đĩa.

Giữ branch `NguyenMinhHien`, HEAD `98c6a9f46f999f8de39b37c00efd324e5e2aef22`; không branch/stash/commit/push. `state/audit_tmp` rỗng sau kiểm. Mở process CLI mới để dùng code đã sửa; không cần sửa Data/.env/FAQ thật.
