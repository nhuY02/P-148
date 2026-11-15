# 13 — Kiểm lời AI và gắn nguồn

## Nhật ký 2026-10-11

### 1. Đọc trạng thái và xác định phạm vi

Đọc WORK_STATUS trước, kiểm code thực tế, AGENT/spec/task/description, kế hoạch Task8 và flow K → L. Phần12 đang giữ proposal chờ validator13; code cũ validate_parts kiểm số/xe và tập từ, chưa chứng minh được quan hệ khi đảo các từ. Làm riêng phần13, giữ yêu cầu chỉ test riêng từ phần08; không test chung/acceptance/live.

### 2. Triển khai

composition.py thêm validate_grounded và canonical_reference. Giữ nguyên nội dung theo thứ tự, chỉ cho khác case/whitespace hoặc hai lời dẫn đã định. Các ID/số phần/thứ tự phải giữ. Số, dấu, đơn vị, xe, điều kiện, phủ định không được đổi; model không thêm source/citation. Nguồn item khớp text/source_id fact executor và registry, metadata đúng data.cite. Không cho model tự quyết chứng cứ.

Canonical không dùng PII/hồ sơ, phải đúng mẫu code public hoặc null. Mẫu hiện hỗ trợ lookup giá mua gồm pin và tốc độ một xe, grounded, không condition/phủ định. Khác mẫu/thiếu nguồn/multi/khuyến nghị cần null. Bổ sung canonical_reference vào request và prompt provider. Đây là thay đổi contract local; không đổi API/SDK/model, không gọi provider thật.

logic.py giữ proposal/usage, kiểm tất cả trước khi apply atomic. Pass: applied=true, acceptance=validated và canonical đã kiểm; fail/provider lỗi: code evidence/citation nguyên bản, applied=false, acceptance=rejected với reason/error. Chưa ghi FAQ mới; phần14 có quyền quyết định lưu.

### 3. Test đầu

```powershell
$env:PYTHONUTF8='1'
& 'C:\Users\DELL\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' -m unittest discover -s chat_cli_lab/tests -p test_answer_validation.py -v
```

Kết quả thực **9/9 OK**, 0.087s. Có pass áp dụng và nguồn code, fail sửa số/xe/đơn vị/phủ định/pin/thêm source/cam kết vay, partID/count/schema sai, canonical riêng tư/sai xe/điều kiện, trộn registry source, thiếu dữ liệu AC và lỗi provider.

### 4. Tự phản biện và chỉnh sửa

- Tập từ giống nhau không giữ quan hệ: thêm ca đảo nguyên câu và legacy “không có pin” → “có pin không”. Siết validate_parts cũ cùng quy tắc nội dung có thứ tự, tránh legacy là đường bỏ qua guard mới.
- Multi có thể tráo text giữa xe hoặc apply trước khi phát hiện lỗi phần sau: test tráo hai giá, bác toàn bộ và giữ citation code.
- Partial phải giữ missing: test bỏ missing fail, có missing đúng pass. needs_info chỉ được diễn đạt câu hỏi có sẵn; thêm giá tự tạo fail.
- Canonical có condition/phạm vi không được dùng mẫu mất điều kiện: ngoài mẫu phải null; loại giá vùng khác national khi tạo reference.
- Nguồn đúng ID nhưng metadata bị sửa vẫn nguy hiểm: so metadata với data.cite, test sửa title bị chặn.

Test mở rộng trước sửa cuối **13/13 OK**, 0.056s; sau siết legacy/metadata chạy lại đúng lệnh cuối: **14/14 OK**, 0.102s. Không có lỗi test bị bỏ qua.

### 5. Đối chiếu và bàn giao

Xe/số/đơn vị/điều kiện/phủ định/source → kiểm theo content nguyên bản + ownership; canonical public → whitelist/null; provider lỗi/validator fail → code fallback + reason; citation do code gắn → đạt. Writer.called tách applied; pass/fail đều có test runtime. FAQ store test :memory: luôn 0, Data v4 fingerprint trước/sau không đổi.

Giới hạn thực: không chấp nhận paraphrase tự do dù có thể đúng; không dùng token-set làm chứng minh semantic. Canonical mở rộng trường/vùng/điều kiện chưa hỗ trợ và phải null. Chưa chứng minh API thật hoặc toàn suite; test part12 cũ ghi expectation pending là trạng thái trước triển khai13, cần cập nhật khi test chung. Không sửa Data v4/.env/FAQ thật; không branch/backup/commit/push. `git diff --check` chỉ kiểm tracked changes, toàn lab vẫn untracked như trước.

File sửa/tạo: composition.py, logic.py, providers.py, tests/test_answer_validation.py, DATA_CONTRACT.md, AGENT.md, spec/task/description13 và WORK_STATUS.md root. Hoàn thành phần13, dừng trước14.

## Audit toàn lab 2026-10-12

Natural writer trước đây bỏ dấu khi so numeric nên có thể đổi số âm thành dương. Thêm Counter số âm độc lập, giữ phân biệt dấu trong ngày/khoảng. Test answer_validation 14/14, natural_writer 31/31 và regression có red trước sửa. Semantic verifier vẫn hữu hạn, không coi là chứng minh hình thức.

Đối chiếu từng phần, lệnh, log red/fix/retest, full cuối 549/549 và acceptance 62/62: [nhật ký audit](audit_logic_20261012.md). Kết quả fixture/offline và API thật được ghi riêng; giới hạn/phần live còn mở xem nhật ký tổng. Yêu cầu kiểm toàn bộ hiện tại thay giới hạn dừng sau một phần của phiên cũ.

Kiểm cuối sau hardening metadata dedup/rewrite_proof và sửa “tối đa” bị nhầm đại từ: 19 regression methods, 39 module 552/552, full v3 552/552 (31.946s), acceptance v3 62/62 (0.365s). Các số 16 regression/549 ở đoạn trước là lượt trước sửa thêm. Log cuối và trạng thái API thật nằm trong nhật ký tổng.
