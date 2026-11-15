# 14 — Lưu FAQ mới an toàn

## Nhật ký 2026-10-11

### 1. Đọc trạng thái và thiết kế

Đọc WORK_STATUS, AGENT, spec/task/description14 và kiểm storage/faq_hit/logic/composition thực tế. Flow L → M → N/R: chỉ lưu sau bộ kiểm13. Giữ yêu cầu chỉ test riêng từ phần08, không test chung/acceptance/live. SQLite cũ có validation_version và conditions_json, TTL30 ngày và view nguyên tử; tận dụng các cột hiện có, không migrate FAQ thật trước15.

### 2. Triển khai

public_faq.py thêm admission/key/schema2, revalidate trước save và check_public khi hit. Key gồm frame public, bundle với điều kiện/nguồn, answerparts đã kiểm và fingerprint; không chứa raw câu/hồ sơ/raw spans. Chỉ grounded lookup có canonical public; mọi money/profile/daily distance/pending/rejected/no_evidence bị loại. Metadata giữ signature slot public, semantic key cho gate trước planner và frame/bundle cho replay executor. Unit draft canonical được xóa null.

storage.py giữ API TTL30 ngày/view save-touch-prune, ghi validation_version2 khi metadata schema2; hash payload đáp án/nguồn và giữ schema1 cũ để phần15 rà. faq_hit.py tiếp nhận version2, so slot và semantic trước replay fact/source/metadata/wording/canonical/public key. Nguồn thay đổi hay fact không còn đủ nguồn phải miss.

logic.py chỉ đường frame+writer đã qua13 mới ghi FAQ mới, trace faq_save nêu lý do lưu/không lưu. Bỏ đường _one ghi schema1 trước writer và abstention thiếu nguồn; offline/legacy vẫn trả lời, không tạo FAQ mới. Không đổi/migrate các hàng cũ trên đĩa. composition.py thêm canonical USB public từ điều kiện feature=usb_charging trong bundle để đáp ứng ví dụ task.

### 3. Test đầu và sửa fixture

```powershell
$env:PYTHONUTF8='1'
$env:TEMP=(Resolve-Path chat_cli_lab/tests).Path
$env:TMP=$env:TEMP
& 'C:\Users\DELL\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' -m unittest discover -s chat_cli_lab/tests -p test_faq_storage.py -v
```

Test đầu **7/9 đạt**, 1 fail + 1 error: fixture sửa price_vnd nhưng offer thật dùng amount_vnd; fixture planner chỉ có một frame giá, lượt thu nhập cần frame khác nên Unexpected planner call. Sửa tên trường fixture và dùng offline cho chuỗi nhiều ngân sách/thu nhập (không gửi API); chạy lại **9/9 OK**, 0.232s. Đây là lỗi harness, không ghi thành lỗi production.

### 4. Đối chiếu và tự phản biện

- Admission không chỉ tin applied: replay chứng cứ, kiểm content/canonical và source mapping trước ghi; thêm test gọi save với fact/source giả bị từ chối.
- Registry vẫn có cùng source_id nhưng title đổi: test mở rộng **12/13**, thất bại vì hit recite từ registry mới mà chưa so metadata cache. Thêm so nguồn cached với data.cite hiện tại; không tự coi nguồn đổi là tương đương.
- Kiểm cache answer bị sửa, nguồn mất/fact đổi kể cả fixture chưa đổi fingerprint, điều kiện vùng/gồm pin và phủ định USB khác phải miss.
- no_evidence dù writer được áp dụng đúng câu báo thiếu vẫn không lưu; legacy/offline mới không ghi hàng chưa qua13.
- Canonical/raw privacy: view chỉ canonical public, metadata không raw_message; pending và mọi vai trò tiền/tuổi/quãng đường/kỳ hạn bị chặn. Hash không được coi là đủ xác minh fact, replay là gate thêm.
- TTL và view: save30 ngày, expires_at bằng now thì miss; touch kéo30 ngày, prune xóa và view về0. View và SQLite cùng số mục/lượt.

### 5. Test cuối và bàn giao

Sau sửa metadata chạy **13/13 OK**, 0.213s. Sau thêm so source trước save và test source giả, chạy lại lệnh trên: **13/13 OK**, 0.195s. Static price save rồi hit runtime không gọi lại planner/writer; USB FAQ save/hit; các ca tiền cá nhân không tạo hàng. Data v4 fingerprint trước/sau không đổi; chỉ SQLite :memory: và file SQLite/view thư mục tạm. Không sửa .env/Data v4/FAQ thật, không branch/backup/commit/push.

Đối chiếu task: schema/key công khai có điều kiện/nguồn/fingerprint → đạt; chỉ grounded đã kiểm không theo hồ sơ → đạt; không raw/pending/rejected → đạt; TTL30/view save-touch-prune → đạt; save/hit/static và đổi điều kiện/nguồn/TTL miss → test đạt. `git diff --check` chỉ tracked changes; lab vẫn untracked như trước.

Giới hạn: admission bảo thủ một lookup không condition và canonical reference hữu hạn (giá gồm pin/tốc độ/USB); multi/condition khác trả lời nhưng không lưu. API thật và toàn suite chưa kiểm. Fixtures phần12/13 kỳ vọng FAQ=0 hoặc old save legacy cần cập nhật khi test chung; không tuyên bố toàn suite đạt. FAQ cũ chưa audit/migrate; làm khi được yêu cầu phần15.

File sửa/tạo: public_faq.py, storage.py, faq_hit.py, logic.py, composition.py, tests/test_faq_storage.py, DATA_CONTRACT.md, AGENT.md, spec/task/description14 và WORK_STATUS.md root. Hoàn thành phần14, dừng trước15.

## Audit toàn lab 2026-10-12

Scope kiểm cả save/hit schema3; metadata hỏng bị loại; số điện thoại có dấu cách/chấm/gạch/ngoặc không vào FAQ chung. Test faq_storage 13/13, faq_reuse 34/34, feedback_faq 24/24 và regression privacy/cache. Không chỉnh FAQ persistent.

Đối chiếu từng phần, lệnh, log red/fix/retest, full cuối 549/549 và acceptance 62/62: [nhật ký audit](audit_logic_20261012.md). Kết quả fixture/offline và API thật được ghi riêng; giới hạn/phần live còn mở xem nhật ký tổng. Yêu cầu kiểm toàn bộ hiện tại thay giới hạn dừng sau một phần của phiên cũ.

Kiểm cuối sau hardening metadata dedup/rewrite_proof và sửa “tối đa” bị nhầm đại từ: 19 regression methods, 39 module 552/552, full v3 552/552 (31.946s), acceptance v3 62/62 (0.365s). Các số 16 regression/549 ở đoạn trước là lượt trước sửa thêm. Log cuối và trạng thái API thật nằm trong nhật ký tổng.
