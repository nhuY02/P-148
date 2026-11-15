# 09 — Tra Data v4 và tạo EvidenceBundle

**Ngày:** 2026-10-11, Asia/Bangkok. **Trạng thái:** hoàn thành phạm vi phần 09; dừng trước phần 10. Chỉ test riêng, test chung để lượt sau theo yêu cầu người dùng.

## Nhật ký thực hiện

1. Đọc WORK_STATUS trước, kiểm AGENT/spec/task/description phần 09, Task 6 trong kế hoạch, flowchart và API DataSource. File thực tế là `09_evidence_executor.md`. Phần 07/08 vẫn chuyển frame qua adapter intent; DataSource đã có API fact đủ để tái sử dụng, không cần sửa nguồn dữ liệu hoặc API này.
2. Thêm `executor.py`: xác minh lại QueryFrame qua validator phần 07; lookup/list/compare/explain lấy dữ liệu bằng DataSource; mỗi unit trả EvidenceBundle `grounded/partial/no_evidence/needs_info`. Executor cấp fact ID bằng hash fingerprint + fact/text/field/điều kiện/source; map trusted do code cấp kiểm bundle bằng hợp đồng phần 01. Không nhận fact/source từ model. Mỗi nguồn trong fact phải có trong registry.
3. Ghi điều kiện thực của fact: loại giá/vùng/context/số pin, cấu hình pin của range, phương pháp/loại sạc, điều kiện policy. So sánh chỉ phát ra cặp có đủ fact và cùng điều kiện. AC không được suy từ sạc thường; không có fact nhanh thì không lấy thời gian sạc thường. Explain chính sách dùng API nguồn tĩnh; explain an toàn chưa có fact đúng khả năng thì `no_evidence`, không nâng đoạn RAG liên quan thành khẳng định.
4. Nối `logic.py` sau validator, trước bridge cũ, với trace `source=query_frame`, `execution=evidence_executor` và `evidence_bundles`. Code render/gắn nguồn; compose hiện có chỉ nhận text và source ID của fact đã kiểm, đầu ra vẫn qua validate_parts. Không có fact thì không gọi compose. Giữ nhãn intent trong output để tương thích phần hiển thị, nhưng việc tra cứu do executor operation/field thực hiện. Nhánh chỉ recommend giữ backend hiện có; unit recommend trong executor trả needs_info vì spec/task 09 tách chính sách ngân sách/trả góp sang phần 10/11.
5. **Test đầu:** Python bundled `C:\Users\DELL\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe`, `PYTHONUTF8=1`, TEMP/TMP trỏ `chat_cli_lab/tests`; lệnh `-m unittest discover -s chat_cli_lab/tests -p test_evidence_executor.py -v` → **12/12 OK**. Kiểm deterministic, vùng/giá/pin/sạc, cặp so sánh thiếu fact, catalog, an toàn, nguồn thiếu/entity lạ, numeric filter, runtime nhiều ý và recommend deferred.
6. **Tự phản biện và sửa:** (a) slot giới hạn giờ sạc có thể bị planner bỏ khỏi frame; executor kiểm slot giờ do parser xác nhận, không trả fact vượt giới hạn. (b) list ban đầu chưa thi hành numeric filter; thêm lọc theo các field có nguồn, giữ fact chứng minh điều kiện, filter tiền/hồ sơ chưa hỗ trợ thì nêu thiếu. (c) cấu hình pin trong giá hoặc protocol đo range khác nhau có thể tạo so sánh sai; thêm actual conditions và kiểm cặp. Quan sát Data v4 có `test_type`, `test_speed_kmh`, `rider_weight_kg`, `road_condition`; bổ sung đúng các trường này cùng applicability policy. (d) fact ID cần thay đổi khi nguồn dữ liệu/nội dung đổi; hash thêm fingerprint/text. (e) giữ ngữ cảnh danh sách xe sau list và không thực thi unit danh sách/gợi ý bị phủ định.
7. Test trung gian **16/16**, sau bổ sung protocol **17/17**, đều OK. Cập nhật hai fixture cũ phần 07/08 cho numeric speed: executor giờ trả no_evidence khi không có xe đáp ứng, thay cho lỗi bridge chưa hỗ trợ. Không chạy lại toàn bộ các suite đó trong phần 09; để test chung lượt sau như yêu cầu người dùng.
8. **Test riêng cuối sau thay đổi code cuối:** cùng lệnh/env bước 5 → **20/20 OK**. Thêm policy explain có nguồn/điều kiện, no_evidence không gọi writer và writer bịa giá bị bác bỏ, code giữ giá thật. Hash toàn cây Data v4 trước/sau test **bằng nhau**. Test dùng fake Jev/planner/compose và SQLite `:memory:`, không gọi API live hoặc FAQ thật. `git diff --check` kiểm thay đổi tracked; folder lab vẫn untracked từ các phần trước.

## Đối chiếu spec/task

- Executor nhận QueryFrame hợp lệ, thực thi lookup/list/filter/compare/explain bằng API DataSource: đạt qua test trực tiếp và runtime nhiều ý.
- Fact có ID/text/source/xe/điều kiện, chỉ code cấp và kiểm hợp đồng trước writer: đạt; nguồn thiếu hoặc entity bịa bị chặn.
- Pin/vùng/loại giá/loại sạc/method/toán tử được kiểm; so sánh cùng protocol và cấu hình: đạt theo các test thật trên Data v4 và fixture sửa riêng trong RAM.
- Bốn trạng thái bundle: đạt qua test grounded/partial/no_evidence/needs_info. Không nâng text liên quan đến an toàn thành khẳng định: đạt bằng no_evidence.
- Deterministic trên cùng dữ liệu và điều kiện hiệu lực, Data v4 chỉ đọc: đạt qua kết quả lặp và hash toàn cây không đổi.
- Phần recommend nằm trong Task 6 kế hoạch rộng, nhưng spec/task 09 tách sang 10/11: giữ ranh giới đó, chưa triển khai trước.

## Giới hạn và bàn giao

Runtime offline và fixture writer chỉ có interpret vẫn dùng đường cũ; runtime planner thật dùng executor cho các unit khác recommend. Policy/explain chỉ hỗ trợ field/API có nguồn trực tiếp; câu yêu cầu chưa có field/filter/API được xác minh sẽ nhận thiếu chứng cứ. Việc diễn giải điều kiện ngoài parser còn phụ thuộc validator phần 07. Compose mới nhận toàn bundle/câu chuẩn và cơ chế lưu FAQ mới thuộc phần sau; đường executor hiện không ghi FAQ mới để tránh lưu trước bộ kiểm tương ứng. Chưa chạy test chung/acceptance/live trong phần này, nên không kết luận toàn bộ hành vi cũ không hồi quy.

**File sửa/tạo:** `executor.py`, `logic.py`, `tests/test_evidence_executor.py`, `tests/test_queryframe_planner.py`, `tests/test_clarification_session.py`, `DATA_CONTRACT.md`, `spec/09_evidence_executor.md`, `task/09_evidence_executor.md`, `description/09_evidence_executor.md`, `AGENT.md`, `../WORK_STATUS.md`. Dừng trước phần 10.

## Audit toàn lab 2026-10-12

Source selection dùng validate_scope kiểm xe và điều kiện người dùng nêu trước direct; sai điều kiện hạ related_only, giữ cảnh báo và chặn FAQ. Điều kiện chưa nêu cho phép nhiều fact có nhãn. Nearest/filter giá bỏ catalog name anchors và xe ngoài tập tính số. Test evidence_executor 20/20, source_answers 15/15 và regression scope/price; Data chỉ đọc.

Đối chiếu từng phần, lệnh, log red/fix/retest, full cuối 549/549 và acceptance 62/62: [nhật ký audit](audit_logic_20261012.md). Kết quả fixture/offline và API thật được ghi riêng; giới hạn/phần live còn mở xem nhật ký tổng. Yêu cầu kiểm toàn bộ hiện tại thay giới hạn dừng sau một phần của phiên cũ.

Kiểm cuối sau hardening metadata dedup/rewrite_proof và sửa “tối đa” bị nhầm đại từ: 19 regression methods, 39 module 552/552, full v3 552/552 (31.946s), acceptance v3 62/62 (0.365s). Các số 16 regression/549 ở đoạn trước là lượt trước sửa thêm. Log cuối và trạng thái API thật nằm trong nhật ký tổng.
