# 15 — Kiểm kê FAQ cũ và chuyển đổi an toàn

## Nhật ký 2026-10-11

### 1. Đọc trạng thái và kiểm DB chỉ đọc

Đọc WORK_STATUS trước, kiểm AGENT/spec/task/description15 và storage/faq_hit/logic hiện tại. FAQStore trước đó auto ALTER/prune/write view khi mở, không dùng để audit DB thật. Kết nối trực tiếp SQLite mode=ro, chỉ PRAGMA table_info/SELECT và hash trước/sau: DB thật `state/faq.sqlite3` có10 hàng,11 cột cũ, chưa có validation_version/conditions_json; hash không đổi. Không in canonical/answer riêng ra console.

### 2. Triển khai và quyết định chuyển đổi

legacy_faq.py thêm auditor read-only/query_only và CLI. Mỗi row được phân loại, nêu metadata/nguồn/privacy/TTL/fingerprint còn thiếu; report chỉ hash-ref/version/reasons, không raw key/question/answer/PII. Schema2 kiểm bằng gate hiện tại trong public scope đã lưu. Không chọn migration tự động vì legacy thiếu QueryFrame/condition/answer proof; không thể suy đủ nguồn bằng gán version. Bản gốc giữ trên đĩa.

storage.py: runtime mở DB cũ chỉ thêm hai cột nếu thiếu với defaults0 và {}, không đổi giá trị gốc, không auto prune mở/save. TTL vẫn chặn dùng, prune explicit mới xóa. View mới ghi từng hàng legacy chưa xác minh/không hit, schema2 còn cần TTL/condition/evidence gate. View thật lịch sử không sửa trong audit; README nêu rõ không được suy quyền dùng từ view cũ.

faq_hit.py/candidates chặn tất cả version0/1, kể cả metadata schema1. logic.py bỏ reuse ở legacy bridge để offline/adapter không bỏ qua gate schema2. Không dùng audit eligibility thay cho Jev gate của một lượt hỏi thật.

### 3. Test đầu và sửa

```powershell
$env:PYTHONUTF8='1'
$env:TEMP=(Resolve-Path chat_cli_lab/tests).Path
$env:TMP=$env:TEMP
& 'C:\Users\DELL\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' -m unittest discover -s chat_cli_lab/tests -p test_legacy_faq.py -v
```

Test đầu3/6 đạt,3 error: SQLite context manager commit/rollback nhưng không đóng connection, Windows giữ file DB khiến thư mục tạm không dọn được; trong một test còn assertion schema2 audit bị condition_mismatch. Sửa bằng contextlib.closing ở auditor/fixture, commit fixture rõ; chạy5/6 đạt,1 fail còn condition_mismatch.

Nguyên nhân còn lại: canonical “giá mua gồm pin” có cờ parser khác câu gốc “giá”, dù bản ghi đã lưu public slot_signature. Audit bản ghi phải kiểm scope đã lưu, không giả rằng canonical tái tạo mọi parser flag. Restore đúng whitelist public slots từ metadata cho audit rồi vẫn kiểm key/hash/replay/canonical, không thay runtime gate theo câu người dùng. Chạy lại6/6 OK,0.208s.

### 4. Tự phản biện và test cuối

- Không mất mục hết hạn khi mở/reopen/save: test schema cũ số hàng/giá trị trước/sau bằng nhau, expire vẫn còn; explicit prune mới xóa1 hàng và view khớp2 hàng.
- Không tin version1: test metadata giả đủ cũng không hit/candidate; offline bridge không dùng lại.
- Audit không làm side effect khi DB thiếu: báo FileNotFound và không tạo DB. Schema2 answer bị sửa bị blocked, hash file không đổi.
- Report có thể lộ key là câu riêng: chỉ export SHA256 rút gọn; tests không có raw key/email/profile trong JSON report. View local giữ nội dung gốc để xem kèm nhãn không hit, không tự sửa bản ghi.
- Không nâng schema flags thành proof: migration nội dung chưa thực hiện; muốn re-use phải tạo FAQ2 qua pipeline hiện tại sau xác minh.

Test riêng cuối sau bổ sung: **9/9 OK**,0.332s. Data v4 fingerprint không đổi; chỉ DB/view tạm, kết nối đóng sạch. Dọn đúng3 folder tạm do lượt test lỗi tạo ra sau khi xác minh mỗi path nằm ngay dưới tests; không dọn thư mục khác.

### 5. Kiểm kê thật và bàn giao

Chạy audit_database trên DB mặc định bằng mode=ro, ghi report `15_legacy_faq_inventory.json`. Kết quả thực10/10 blocked_legacy,10 thiếu metadata điều kiện,6 thiếu/nguồn không hợp lệ,1 private_or_parameterized. Các lý do có thể trùng, không cộng thành số hàng. SHA256 trước/sau bằng nhau và report chứa hash thật. DB và view thật không sửa, không chạy runtime/migration/prune trên DB mặc định.

Đối chiếu task: đọc chỉ đọc và privacy/metadata/source → đạt; legacy không hit và không mất hàng → đạt; ánh xạ schema defaults0/{} rõ nhưng không nâng trust → đạt; view không coi legacy là đang dùng → nhãn mới và hướng dẫn lịch sử; test DB cũ/count/reopen/view →9/9 đạt. Test chung/acceptance/live chưa chạy theo yêu cầu test riêng; tests trước tin schema1/autoprune cần nâng khi test chung. Không branch/backup/commit/push.

File sửa/tạo: legacy_faq.py, storage.py, faq_hit.py, logic.py, tests/test_legacy_faq.py, README.md, DATA_CONTRACT.md, AGENT.md, spec/task/description15, description/15_legacy_faq_inventory.json và WORK_STATUS.md root. Hoàn thành phần15, dừng trước16.

## Audit toàn lab 2026-10-12

Inventory Snapshot bổ sung alias_matches=False; schema3 kiểm original_question + scope, metadata sai kiểu trả blocked_schema3 đúng version. Test legacy_faq 9/9 và regression schema3 inventory; không nâng version hoặc chỉnh FAQ thật.

Đối chiếu từng phần, lệnh, log red/fix/retest, full cuối 549/549 và acceptance 62/62: [nhật ký audit](audit_logic_20261012.md). Kết quả fixture/offline và API thật được ghi riêng; giới hạn/phần live còn mở xem nhật ký tổng. Yêu cầu kiểm toàn bộ hiện tại thay giới hạn dừng sau một phần của phiên cũ.

Kiểm cuối sau hardening metadata dedup/rewrite_proof và sửa “tối đa” bị nhầm đại từ: 19 regression methods, 39 module 552/552, full v3 552/552 (31.946s), acceptance v3 62/62 (0.365s). Các số 16 regression/549 ở đoạn trước là lượt trước sửa thêm. Log cuối và trạng thái API thật nằm trong nhật ký tổng.
