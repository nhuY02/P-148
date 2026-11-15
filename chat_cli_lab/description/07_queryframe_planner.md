# 07 — AI hiểu câu mới thành QueryFrame

**Thời điểm:** 2026-10-11 (Asia/Bangkok). **Trạng thái:** hoàn thành riêng phần 07; dừng trước phần 08.

## Nhật ký theo thứ tự

1. Đọc `../WORK_STATUS.md` trước, rồi kiểm code/test hiện tại, `AGENT.md`, spec/task/description phần 07, Task 5 trong `PLAN_FAQ_GATE_AI.md`, `report_faq.md` và hợp đồng QueryFrame. Trước sửa, production FAQ miss còn gọi `WriterClient.interpret()` trả intent hữu hạn; `validate_query_frame()` của phần 01 chưa nối runtime. Phần 08 trong bộ tài liệu tách riêng việc giữ câu chờ làm rõ, nên phần 07 chỉ phát hiện `clarify` và trả câu hỏi ngắn. Executor QueryFrame/EvidenceBundle để phần sau; tạm dùng backend cũ sau khi kiểm frame để không làm mất hành vi đã có.
2. Thêm `planner.py` để lập tập condition từ câu gốc và slot parser, kiểm schema/độ dài/số ý/entity đã xuất hiện trong câu hoặc phiên/field được hỏi/số, dấu, đơn vị, vai trò tiền, phủ định, điều kiện dạng chữ. QueryFrame chứa fact/source hoặc xe/số/điều kiện không đối chiếu được bị từ chối trước tra cứu. `legacy_interpretation()` chỉ chuyển frame **đã kiểm** sang intent backend cũ; điều kiện backend chưa thi hành chắc chắn thì trả `needs_info`, không im lặng bỏ điều kiện.
3. Thay đường production trong `providers.py` bằng `WriterClient.plan()` trả JSON QueryFrame và usage. Prompt nêu operation chung, nhiều ý, vai trò tiền, các tuple condition do code xác nhận, ID catalog/ngữ cảnh và cấm fact/source. `logic.py` nối planner sau FAQ miss, giữ trace `query_frame`/usage, xử lý clarify/out_of_scope, giữ hồ sơ tiền trong phiên và ngăn kết quả cá nhân thành FAQ. Parser bổ sung `down_payment_vnd`, `monthly_payment_limit_vnd`, tách thu nhập khỏi ngân sách kể cả câu có cả hai. Giữ đường `interpret` chỉ cho fixture writer cũ của test hồi quy; `WriterClient` thật không còn phương thức này.
4. **Test lần đầu:** với `PYTHONUTF8=1`, `TEMP`/`TMP` trỏ `chat_cli_lab/tests`, Python bundled tại `C:\Users\DELL\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe`: `-m unittest discover -s chat_cli_lab/tests -p test_queryframe_planner.py -v` → **10/10 OK**; `-p 'test_*.py' -q` trong tests CLI → **90/90 OK**; acceptance `-s chat_cli_lab/acceptance -p 'test_*.py' -q` → **62/62 OK**. Đây là test fixture, không phải API thật.
5. **Live có kiểm soát:** chỉ dùng 5 câu tổng hợp trong baseline. Lần xin quyền mạng đầu bị bộ kiểm duyệt tự động chặn vì request planner gửi thêm danh sách ID/tên xe Data v4 và slot đã phân tích tới API ngoài; quyền ban đầu chỉ bao phủ câu baseline. Đã hỏi rõ và người dùng cho phép đúng payload đó. Sau khi có quyền, gửi planner live; không gửi dữ liệu cá nhân thật, không sửa `.env`, không mở FAQ SQLite thật.
6. Lượt planner live đầu **3/5 frame hợp lệ**: câu liệt kê Evo thiếu `question_unit.operation`; ca ba mức ngân sách đặt vai trò tiền vào `field` thay vì `conditions`. Sửa prompt bằng mẫu đủ khóa và ranh giới field/condition. Lượt sau **4/5**, ca nhiều ý sinh `charge_type=standard` có `unit=null` nhưng validator khi ấy chỉ nhận số. Đối chiếu slot code, thêm kiểm condition phân loại `charge_type`/`price_type`: chỉ chuỗi, `operator="="`, `unit=null`, tuple phải khớp câu gốc. Chạy lại riêng ca này: frame hợp lệ.
7. **Tự phản biện và sửa:** (a) parser cũ có thể hiểu `trả trước 5 triệu` hoặc `góp tối đa 2 triệu/tháng` là ngân sách mua; tách 4 vai trò tiền, bổ sung test và không cho frame bỏ vai trò đã parse. (b) condition thứ hai có thể mượn nhầm vai trò tiền từ mệnh đề trước; chặn qua ranh giới câu/mệnh đề, test `lương 8 triệu/tháng, thêm 15 triệu`. (c) bridge cũ có thể bỏ điều kiện chưa hỗ trợ, hoặc gộp hai ngân sách khác nhau thành một; chặn `needs_info` trước executor. (d) AI có thể bỏ điều kiện sạc/giá loại pin; bắt buộc condition đã parse khi hỏi đúng field. (e) câu âm và phủ định mua vẫn đi qua guard có sẵn trước planner; test không biến số âm thành dương hoặc kích hoạt gợi ý. Các sửa này giữ Data v4 chỉ đọc và FAQ `:memory:` trong test.
8. Sau các sửa trung gian, planner fixture **14/14**, CLI **94/94**, acceptance **62/62**. Thêm một test parser vai trò tiền và một test hợp đồng condition phân loại; prompt bổ sung `down_payment_vnd`/`monthly_payment_limit_vnd` cùng yêu cầu không bỏ condition đã xác nhận.
9. **Live end-to-end sau sửa:** với đúng 5 câu tổng hợp baseline (mỗi ca dùng lượt đầu; ca ngân sách dùng câu 8 triệu), API thật chỉ chạy `WriterClient.plan`; Jev và compose là fixture, FAQ `:memory:`. Cả **5/5 QueryFrame hợp lệ và route đúng kỳ vọng**:

   | Ca baseline | Operation | Route | Intent backend cũ | FAQ ghi |
   | --- | --- | --- | --- | ---: |
   | `want_to_buy` | recommend | needs_info | recommendation | 0 |
   | `evo_variants` | list | source_lookup | variants | 1 |
   | `income_8_month` | recommend | session_only | không có | 0 |
   | `multi_question` | multi | multi | price, charging | 2 |
   | `budget_8_15_20` (lượt 8 triệu) | recommend | computed | recommendation | 0 |

   Hai ca FAQ tĩnh ghi vào SQLite **trong RAM** đúng luồng hiện hành; ca lương/ngân sách không thành FAQ. Compose fixture chỉ lặp lại chứng cứ được code cấp. Kết quả này chứng minh planner/routing trên mẫu nhỏ, chưa chứng minh chất lượng câu viết của compose thật hoặc Jev thật trong cùng lượt.
10. **Test cuối sau thay đổi code cuối:** cùng môi trường Python ở bước 4, `-m unittest discover -s chat_cli_lab/tests -p test_queryframe_planner.py -v` → **15/15 OK**; `-m unittest discover -s chat_cli_lab/tests -p 'test_*.py' -q` → **96/96 OK**; `-m unittest discover -s chat_cli_lab/acceptance -p 'test_*.py' -q` → **62/62 OK**. Test hợp đồng điều kiện phân loại gồm đúng tuple hợp lệ và ba biến thể sai value/unit/operator. Sau đó cập nhật tài liệu trạng thái, không đổi logic runtime.
11. Sau chỉnh prompt cuối để gửi rõ hai slot trả góp và yêu cầu giữ đủ condition, **chạy live lại cùng 5 câu**: `want_to_buy → needs_info`, `evo_variants → source_lookup`, `income_8_month → session_only`, `multi_question → multi`, `budget_8_15_20` lượt 8 triệu `→ computed`; cả **5/5** có `source=query_frame`, đúng operation, không có `planner_error`. Chạy lại test sau thay đổi cuối: planner **15/15**, CLI **96/96**, acceptance **62/62**, đều OK. Chưa chạy live hai lượt 15/20 triệu của ca ngân sách trong phần này.

## Đối chiếu spec/task

- FAQ miss gọi AI planner và nhận operation chung, nhiều question_units, ngữ cảnh phiên: **đạt** theo code, fixture test và 5 ca planner live; không thêm intent riêng cho từng câu/mức tiền.
- Code kiểm JSON/schema, entity catalog xuất hiện trong câu/phiên, field, số/đơn vị/vai trò tiền, dấu/phủ định, raw span và condition: **đạt** theo validator và test sai/biên; dữ kiện không xác nhận không được tra cứu.
- `recommend` chưa đủ dữ liệu hỏi thêm; `clarify`/`out_of_scope` không truy vấn; planner không cấp fact/source: **đạt** theo test và đường runtime. Câu phủ định mua/số âm vẫn được guard cũ xử lý an toàn trước planner.
- Các ví dụ `gợi ý`, `các loại xe Evo`, `Amio khác Amio S như nào`, lương/ngân sách, câu hai ý: **đạt** qua fixture test; 5 câu baseline được phép kiểm thêm bằng planner API thật.
- Task 5 trong kế hoạch gốc có giữ pending clarification trong phiên, nhưng bộ `spec/task` tách trách nhiệm đó thành phần 08. **Chưa làm trong phần 07** để tuân thủ ranh giới một phần mỗi lượt.

## Giới hạn, file và bước tiếp theo

Planner có thể trả frame sai cho câu ngoài mẫu; validator sẽ dừng an toàn, không bảo đảm tỷ lệ hiểu đúng tổng quát từ 5 ca live. Bridge hiện vẫn dùng backend intent cũ sau kiểm frame; condition mà backend chưa thực thi đúng sẽ trả `needs_info`. Chưa có executor QueryFrame/EvidenceBundle, pending clarification nhiều lượt, hay phép đo live Jev + planner + compose cùng lúc. Không đổi Data v4, `.env`, FAQ SQLite thật; không tạo nhánh, stash, commit hoặc push. Dừng trước phần 08.

**File sửa/tạo:** `planner.py`, `providers.py`, `contract.py`, `parse.py`, `logic.py`, `tests/test_queryframe_planner.py`, `tests/test_contract.py`, `tests/test_composition.py`, `DATA_CONTRACT.md`, `spec/07_queryframe_planner.md`, `task/07_queryframe_planner.md`, `description/07_queryframe_planner.md`, `AGENT.md`, `../WORK_STATUS.md`.
