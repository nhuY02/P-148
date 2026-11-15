# 06 — Định tuyến hit, ngoài chủ đề và FAQ miss

**Thời điểm:** 2026-10-11 (Asia/Bangkok). **Trạng thái:** hoàn thành riêng phần 06; dừng trước phần 07.

## Nhật ký theo thứ tự

1. Đọc `../WORK_STATUS.md` trước; đối chiếu `AGENT.md`, spec/task/description phần 06, Task 4 trong `PLAN_FAQ_GATE_AI.md`, `report_faq.md`, code `logic.py`/`providers.py`/`main.py`, fixture và test. Trước sửa, FAQ hit đã được xác thực ở phần 05 nhưng mọi miss đều gọi `writer.interpret`; nhãn `unrelated` chưa điều khiển route.
2. Thêm `route_after_faq` vào `logic.py`, chạy sau `validate_hit`. Trace `routing` ghi đúng một `branch` (`faq_hit`, `out_of_scope`, `ai`), `reason`, relevance, confidence và ngưỡng từ cấu hình. FAQ hit dùng cache, ngoài chủ đề rõ trả lời phạm vi hỗ trợ không gọi writer, related/uncertain và lỗi Jev tiếp tục vào backend AI cũ. `main.py --trace` in nhánh/lý do riêng.
3. Để tránh từ chối nhầm, unrelated chỉ chặn khi confidence đạt ngưỡng mặc định 0,8 và câu không có dấu hiệu xe, mua xe, thông số, tài chính hoặc hồ sơ mua xe do parser xác định. Danh sách FAQ rỗng không tham gia quyết định chặn. Quyết định Jev sai schema/mâu thuẫn hoặc timeout đã được phần 04 chuyển thành uncertain; router chuyển AI với reason `jev_fallback_uncertain`.
4. **Test lần đầu:** `PYTHONUTF8=1`, `TEMP`/`TMP` trỏ `chat_cli_lab/tests`, Python bundled tại `C:\Users\DELL\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe`: `-m unittest discover -s chat_cli_lab/tests -p test_routing.py -v` → **8/8 OK**; test CLI chung `-p 'test_*.py' -q` → **80/80 OK**; acceptance `-s chat_cli_lab/acceptance -p 'test_*.py' -q` → **62/62 OK**. Các test dùng Jev/writer giả lập và FAQ `:memory:`; chưa phải kiểm API thật.
5. **Đo live trong phạm vi đã cho phép:** chỉ gọi Jev, không gọi writer, trên đúng 8 câu đầu của các ca tổng hợp development đã dùng ở phần 04, shortlist rỗng và không mở FAQ SQLite thật. Lần gọi sandbox đầu lỗi DNS `URLError` trước khi có kết quả; chạy lại với quyền mạng thành công. Kết quả sau router: `faq_same_condition=related 0,61 → ai`; `faq_changed_condition=related 0,56 → ai`; `out_of_scope=unrelated 0,98 → out_of_scope`; `missing_fast_charge=related 0,58 → ai`; `want_to_buy=related 0,69 → ai`; `income_8_month=uncertain 0,40 → ai`; `multi_question=related 0,62 → ai`; `evo_variants=related 0,14 → ai`. Từ chối nhầm **0/7** câu liên quan, bằng mẫu live phần 04 trước khi bật router (**0/7**); câu ngoài phạm vi **1/1**. Đây là mẫu rất nhỏ, không phải ước lượng lỗi tổng quát.
6. **Tự phản biện:** ban đầu guard unrelated chưa nhận `student`/`university_student`/`delivery_rider`/`age_years`; câu hồ sơ ngắn có thể bị Jev gắn unrelated và chặn dù liên quan phiên mua xe. Đã thêm các slot này làm tín hiệu để chuyển AI và thêm subcase “Tôi là sinh viên”. Kiểm lại logic: quyết định FAQ mâu thuẫn không chạm cache; hit bỏ qua `interpret` và `compose`; thời tiết rõ ngoài chủ đề bỏ qua writer; salary không bị coi là ngân sách; nhánh AI giữ backend cũ.
7. **Test cuối sau sửa code cuối:** cùng Python và env như bước 4, `-m unittest discover -s chat_cli_lab/tests -p test_routing.py -v` → **8/8 OK**; `-m unittest discover -s chat_cli_lab/tests -p 'test_*.py' -q` → **80/80 OK**; `-m unittest discover -s chat_cli_lab/acceptance -p 'test_*.py' -q` → **62/62 OK**. `git diff --check` exit 0, chỉ có cảnh báo LF/CRLF của `WORK_STATUS.md`.

## Đối chiếu spec/task

- FAQ hit hợp lệ ưu tiên trả cache, writer 0 call: **đạt theo fake test**; phần 05 đã có kiểm live hit riêng.
- FAQ miss + unrelated rõ trả lời ngắn, trace giải thích: **đạt theo fake test và quan sát Jev live trên câu thời tiết**.
- Related/uncertain hoặc candidate rỗng chuyển AI; Jev timeout/mâu thuẫn cũng chuyển AI: **đạt theo fake test**. Live 7 câu liên quan đều vào nhánh AI; không gọi writer trong phép đo Jev riêng này.
- Giữ backend cũ sau router: **đạt theo code và test chung lần đầu**; QueryFrame để phần 07.
- So từ chối nhầm với baseline: **0/7 trước và 0/7 sau** trên cùng 7 câu liên quan tổng hợp, các lần gọi Jev riêng biệt.

## Giới hạn và bước tiếp theo

Ngưỡng 0,8 và guard tín hiệu miền chưa được hiệu chuẩn trên tập nhãn lớn. Một câu hoàn toàn không có dấu hiệu từ parser/lexicon vẫn phụ thuộc vào nhận định Jev; khi Jev sai nhưng confidence cao, router có thể từ chối nhầm. Đường trả lời AI ở phần này vẫn là `WriterClient.interpret` và backend cũ; chưa triển khai `QueryFrame`. Các guard số có dấu/phủ định mua chạy trước router và giữ nguyên hành vi phần 02. Dừng trước phần 07.

**File sửa/tạo:** `logic.py`, `main.py`, `tests/test_routing.py`, `spec/06_routing.md`, `task/06_routing.md`, `description/06_routing.md`, `AGENT.md`, `../WORK_STATUS.md`. Data v4 và `.env` chỉ đọc, không mở FAQ SQLite thật cho test; không tạo nhánh, stash, commit hoặc push.

## Audit toàn lab 2026-10-12

Social uncertain hoặc ProviderError đi tiếp luồng source thay vì social_refusal. Social match rõ vẫn trả FAQ/refusal theo chính sách. Test routing 8/8, social_faq 9/9 và regression audit; không đổi social_faq.json.

Đối chiếu từng phần, lệnh, log red/fix/retest, full cuối 549/549 và acceptance 62/62: [nhật ký audit](audit_logic_20261012.md). Kết quả fixture/offline và API thật được ghi riêng; giới hạn/phần live còn mở xem nhật ký tổng. Yêu cầu kiểm toàn bộ hiện tại thay giới hạn dừng sau một phần của phiên cũ.

Kiểm cuối sau hardening metadata dedup/rewrite_proof và sửa “tối đa” bị nhầm đại từ: 19 regression methods, 39 module 552/552, full v3 552/552 (31.946s), acceptance v3 62/62 (0.365s). Các số 16 regression/549 ở đoạn trước là lượt trước sửa thêm. Log cuối và trạng thái API thật nằm trong nhật ký tổng.
