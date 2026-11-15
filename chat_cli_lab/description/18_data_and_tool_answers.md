# 18 — AI trả lời từ Data và kết quả tool

## 2026-10-11 — Tạo tài liệu theo yêu cầu

**Trạng thái:** Đã tạo spec/task/log; chưa triển khai runtime18.

### Mục tiêu và phạm vi đã xác nhận

Người dùng muốn AI dựa vào nguồn Data và kết quả các tool ở src để trả lời. Ví dụ thiếu dữ liệu Honda vẫn giữ thông tin Evo, có thể so chi phí với kịch bản xe xăng tham chiếu khi đủ đầu vào, nhưng không bịa dữ liệu Honda. Người dùng chọn tạo tài liệu trước và thêm cả trả góp.

### Đã làm

1. Đọc root WORK_STATUS và lab AGENT; kiểm cấu trúc spec/task/description01–17. Phần17 còn chưa triển khai; không thay bằng làm18.
2. Đọc src/tools/vehicle_compare.py, catalog.py, cost_calculator.py, installment_calculator.py, endpoints/catalog.py, endpoints/calculators.py; kiểm references frontend và các test_tools hiện có.
3. Đọc DataSource lab và energy_profiles Data v4; đối chiếu signature/schema tĩnh.
4. Tạo ba file18 cùng tên; cập nhật chỉ mục README, AGENT và WORK_STATUS. Không thay mã chạy, Data, FAQ hoặc .env.

### Phát hiện có bằng chứng code

- So sánh tool thực nằm catalog.py, vehicle_compare.py chỉ re-export. Catalog import src.services.evidence; thư mục src/services không có trong checkout hiện tại.
- Cost calculator import src.services.data_repository và kỳ vọng ev_energy_profiles/electricity/gasoline/assumptions. Energy Data v4 hiện có key profiles và source_ids, không cùng contract mặc định đó. Checkout không có data hoặc data_v4/operational, nên chưa kiểm được bộ giá tool mặc định.
- Installment tool có công thức niên kim và validation tường minh; kết quả is_estimate/not_a_credit_offer/approval_status=not_assessed.
- API /vehicles/compare trả item records, không gọi compare_vehicles tạo differences. Frontend có route và proposed-api; chưa kiểm API/UI runtime, không tuyên bố đã nối.
- DataSource lab hiện fingerprint5file, chưa bao gồm energy_profiles;18 phải mở rộng dependency fingerprint/version.
- Log Evo–Honda trước đó cho thấy parser bỏ cả known Evo khi bên khác unresolved, và review status/ID mismatch.18 phải giữ entity theo từng bên, partial answer và recovery có giới hạn, không chỉ thêm calculator.

### Quyết định thiết kế

AI hiểu/nghiệm thu mức đáp ứng và viết từ chứng cứ; deterministic tools tính toán. Registry chỉ ba tool. Input nguồn/user/snapshot/assumption giữ provenance riêng. Không mặc định xe xăng tham chiếu là một mẫu Honda. Giá/quãng đường/lãi chưa có không được tự bịa. Kết quả tính theo phiên không thành FAQ tĩnh. Nối adapter/source schema trước khi gọi tool; không tái tạo toàn backend để che dependency thiếu.

### Kiểm tài liệu

Đã chạy kiểm bằng Python/pathlib: đủ spec/task/description cùng tên18, header18, tất cả liên kết nội bộ trong bộ18 tồn tại; README/AGENT/WORK_STATUS đều có chỉ mục18. Kết quả:3/3file và chỉ mục/status đạt. `git diff --check` đạt. Đối chiếu nội dung bao phủ cả ba tool/các giới hạn. Không chạy test runtime, API live hoặc công cụ tính ở lượt tạo tài liệu.

### Vấn đề còn mở và bước tiếp theo

- Dependency src.services và bộ giá điện/xăng chưa có trong checkout phải giải quyết khi triển khai adapter; chưa có phép tính/model thật được kiểm.
- Chưa chốt phiên bản contract/injection code; tên module trong task là đề xuất.
- Khi người dùng yêu cầu triển khai18: đọc bộ tài liệu18, thực hiện kiểm dependencies/import/data trước, test đầu → đối chiếu → phản biện → sửa → test cuối → ghi log → bàn giao và dừng.


## Triển khai runtime18 — 2026-10-11

**Trạng thái hiện hành:** đã triển khai và kiểm offline bằng tool thật/Data v4; providers giả lập, chưa gọi API live mới. Phần17 chưa thực hiện.

### 18.1 — Tái hiện và nguyên nhân

- Import `src.tools.vehicle_compare` thực sự lỗi `ModuleNotFoundError: No module named 'src.services'` ở catalog.py. Cost cũng import repository từ cùng thư mục thiếu. Không tạo module giả: đổi sang lazy import cho callers cũ và injection hẹp cho lab; công thức shared tool được giữ.
- Energy Data v4 có profiles/source_ids, không có bộ giá mặc định xác minh. Adapter chỉ dùng giá điện/xăng và mức tiêu hao xăng được người dùng cung cấp rõ; không tạo giá snapshot. Thiếu input trả needs_info, không biến thiếu thành0.

### 18.2–18.4 — Code và contract thực tế

- `tool_answers.py`: allowlist ba hàm thật, protocol version18.1/schema1. ToolRequest có request_id (liên kết một question unit), tool_name, arguments map field→referenceID, unresolved_mentions chép nguyên từ câu. Tối đa4requests. Input refs được code xác minh đơn vị/vai trò/raw span hoặc giữ từ phiên; model không truyền số trực tiếp. Envelope planner là `{frame: QueryFrame|null, tool_requests: [...]}`; giữ QueryFrame cũ cho câu không cần tool và hỗ trợ câu ghép.
- ToolResult: inputs_used, input_provenance, outputs, catalog_facts, source_refs, assumptions, warnings, missing, status, tool_version, data_fingerprint, calculation_scope. Derived energy profile giữ profile_id, số pin, hiệu suất giả định và nguồn; không phải số đo tiêu thụ thực tế. DataSource fingerprint thêm energy_profiles, không sửa Data.
- Compare dùng projection DataSource đã kiểm nguồn/hiệu lực, gọi compare_vehicles thật, giữ null và cấu hình/pin. Known Evo được lấy từ explicit mentions dù parser legacy unresolved; known_entities lưu riêng. Unknown Honda không được thay bằng xe cũ.
- Cost dùng profile đúng xe/pin, energy_inputs injection; không có nguồn giá mặc định nên cần đầy đủ đầu vào. Xe xăng là scenario tham chiếu, không phải Honda. Savings âm được giữ; chỉ phạm vi năng lượng mỗi tháng, không gọi TCO.
- Installment dùng giá có nguồn hoặc giá mô phỏng được nhập rõ; giữ vai trò trả trước/kỳ hạn/lãi suất. Gọi niên kim thật, có lãi0; giữ not_assessed/not_a_credit_offer và giới hạn phí/bảo hiểm/xét duyệt.
- AI review tool result qua assess_tools: validator giữ ID/status đã thực thi, repair tối đa1lần (2attempts), provider lỗi vẫn trả catalog/tool đã kiểm. Planner đề xuất tool sai bị chặn, vẫn giữ catalog của xe đã biết.
- Writer chỉ nhận parts có số/giới hạn kiểm từ tool/Data. Tool parts phải giữ nguyên nội dung và thứ tự; thay số/bỏ disclosure/đổi canonical bị từ chối, dùng code evidence. Không nới gate fact của đường QueryFrame cũ.
- Runtime lưu tool_inputs vào session, tool requests/results/input_changes vào JSON và trace; câu đổi km/cách sạc tính lại. Giá/cấu hình của xe trước không tự áp sang xe mới. Tool scenario không có ứng viên FAQ; feedback lifecycle và nguồn FAQ cũ được giữ. Không có câu hỏi feedback mẫu.

### Test đầu → sửa → test mở rộng

1. Test riêng đầu20tests:3failures. Hai lỗi fixture: Feliz không chỉ rõ phiên bản catalog và replace chuỗi3000đ vô tình thay cả23000đ/lít. Sửa fixture dùng Feliz2025 và thay đúng chuỗi đơn vị giá điện, không đổi kỳ vọng tính toán để che lỗi.
2. Lỗi runtime: guard installment cũ chạy trước planner của provider hỗ trợ tools. Thêm capability supports_tool_plans; production đi tool planner, compatibility cũ giữ hành vi.20/20 đạt lại.
3. Mở rộng29tests:1failure ở đổi sang sạc công cộng. Parser noun phrase coi “đổi sang” là xe lạ trước từ “sạc”, loại xe phiên. Sửa loại trừ cụm hành động ngữ pháp; không dùng rule để quyết câu trả lời.29/29 đạt lại.
4. Thêm kiểm FAQ sẵn có không thay calculation cá nhân, đổi xe bỏ giá nhập cũ, nguồn profile hết hạn.32test đạt.

### Đối chiếu và tự phản biện

| Mục | Kết quả/giới hạn |
| --- | --- |
| Ba tool thật / dependency | Đạt trong lab qua injection; không phục hồi src.services/endpoint/frontend cũ |
| Known/unknown/null/config | Hai xe, Evo–Honda, tất cả thiếu, không thế xe cũ, hai pin, null không0 đều được kiểm |
| Numeric/roles/changes | Giá điện/xăng/quãng đường/ngày/tiêu hao/tháng/lãi/trả trước có refs; số sai/NaN/bool/miền ngoài/thiếu bị chặn; cập nhật phiên tính lại |
| Nguồn/version | Fingerprint profile thay đổi, thiếu/hết hạn source bị chặn; snapshot cũ kiểm bằng fixture injection ở shared core; lab không tự có giá snapshot |
| Provider/tool/writer lỗi | Unknown tool/ref sai, exception, review mismatch2attempts và writer thêm số được kiểm; giữ fact có nguồn |
| FAQ/JSON | Không lưu tool scenario; JSON latest/history/provenance có thật; test chung feedback/disputed/revalidation đạt |
| Diễn giải | Đã loại JSON bản ghi xe khỏi phần trả lời chính, hiển thị chênh lệch có chiều và đơn vị. Số tiền dùng định dạng không làm tròn mất chữ số; trace vẫn giữ output đầy đủ |
| Model live | Chưa đo độ đúng/latency/cost của planner/review18 với model thật; không suy quyền payload mới từ live baseline cũ |

Các input refs dùng grammar hữu hạn cho đơn vị: `20km/ngày`, `30ngày/tháng`, `3000đ/kWh`, `23000đ/lít`, `2l/100km`, `1 pin`/`2 pin`, `sạc tại nhà`/`sạc công cộng`, `trả trước5triệu`, `12 tháng`, `10%/năm`. Cách nói ngoài grammar, số có phân cách hàng nghìn hoặc lãi theo tháng chưa được chứng minh; thiếu refs được báo thiếu, không cho model tự chuyển đổi. Không tuyên bố hiểu mọi cách diễn đạt. Tên Feliz cần phiên bản đúng catalog. Registry không gọi HTTP/frontend, không scrape giá.

### Test cuối sau code cuối

Python bundled, PYTHONUTF8=1; TEMP/TMP đặt tại tests để tránh quyền sandbox. Runner unittest chạy riêng test_tool_answers.py, discover toàn tests và discover acceptance. Artifacts18_*_final.json/txt sinh trực tiếp từ runner, không sửa kết quả thủ công.

- Riêng18:32/32tests,0failure/error.
- Toàn tests:315/315,0failure/error.
- Acceptance:62/62,0failure/error.
- Providers controlled/mock; Data v4 và ba deterministic tools thực. Không gọi network/DB FAQ thật cho tests; không sửa .env/Data v4. Bộ pytest tools backend cũ phụ thuộc repository vắng mặt chưa được phục hồi/chứng minh hoạt động mặc định.

### File và bàn giao

Code: tool_answers.py (mới), logic.py, providers.py, parse.py, data_source.py, json_data.py, main.py; src/tools/catalog.py, cost_calculator.py; tests/test_tool_answers.py (mới). Tài liệu: spec/task/description18, README, DATA_CONTRACT, AGENT và root WORK_STATUS; artifacts18_*_final.json/txt.

Thoát CLI cũ và chạy lại `.\run.ps1 -Mode live --trace` để nạp code18. Dừng sau18; chưa làm17. Người dùng chạy CLI live sẽ gửi câu hỏi/refs/catalog/tool results tới provider đã cấu hình; lượt kiểm này không gửi payload mới ra ngoài.


## Kiểm lại toàn bộ theo yêu cầu — 2026-10-11

27/27file riêng,316/316unit và62/62acceptance đạt sau sửa runner evaluation16 feedback/session_close. Riêng18 vẫn32/32.8/8hội thoại controlled và4/4holdout02 đạt; frozenbaseline14/15, FAQoffline-repeat vẫn là giới hạn cũ. Không API live. Không sửa checks/case labels hoặc runtime sản phẩm. Chi tiết nguyên nhân, cách sửa và artifacts: [log lượt kiểm](recheck_all_2026_10_11/README.md).

## Bổ sung — sửa planner bỏ qua yêu cầu gọi tool (2026-10-12)

### Tái hiện và thay đổi

- Benchmark live trước đó: 25/25 câu so sánh/tính toán không tạo tool result. Sau lần bổ sung hướng dẫn tool, 17/25 đã tạo tool result. Rà 8 ca còn lỗi: 5 ca ID chứng cứ sai làm hủy cả request, 2 ca reference đầu vào sai, một câu tính chi phí chưa nêu xe bị bỏ qua.
- `logic.py`: tách validate ToolRequest khỏi chọn chứng cứ. ID chứng cứ lỗi được ghi trace nhưng không hủy request đã hợp lệ. Ref sai chỉ được sửa nếu có đúng một ref cùng field; nếu mơ hồ, validator vẫn từ chối.
- `tool_answers.py`: planner contract nói rõ vẫn gọi tool khi thiếu đầu vào; tool chi phí chấp nhận arguments rỗng để executor trả `needs_info`. Trả góp không bắt buộc vehicle_id nếu người dùng cung cấp giá.
- `providers.py`: đưa chỉ dẫn gọi tool lên đầu system prompt, bao gồm khi thiếu tham số/chứng cứ; thêm ví dụ Viper chưa nhận diện và chi phí nhiều tháng. Không cho AI tự điền số.
- `tests/test_tool_answers.py`: thêm regression cho chứng cứ sai ID, ref duy nhất/mơ hồ, câu chi phí không có input và ưu tiên prompt.

### Kiểm chứng

- Baseline test riêng18 trước thay đổi: 32/32 đạt.
- Sau thay đổi cuối: test riêng18 38/38; toàn `tests` 462/462; `acceptance` 62/62.
- Live dùng câu hỏi tổng hợp và dữ liệu catalog công khai tới Jev/Vilao theo quyền đã cấp; FAQ thật không đổi, không nạp lịch sử phiên, không lưu raw provider responses. Lượt sandbox đầu lỗi mạng (URLError), không dùng làm bằng chứng model.
- Trong 8 ca lỗi, 6 ca tạo tool result ở lượt recovery đầu. Lượt thêm ví dụ cụ thể giúp TOOL-015 tạo `calculate_operating_cost`; TOOL-025 vẫn bị bỏ qua. Tổng cộng 7/8 ca riêng biệt tạo tool result. Sáu kết quả đều `needs_info` do thiếu giá/profile/đầu vào; đây là xử lý thiếu dữ liệu an toàn, chưa phải tính xong. TOOL-013 writer từ chối cách diễn đạt nhưng fallback giữ kết quả tool.
- Logs: [25 ca retest](live_tool_miss_25_retest.md), [recovery 8 ca](live_tool_call_recovery_live.md), [2 ca cuối](live_tool_call_recovery_priority.md). Mỗi lượt có JSONL và summary JSON cùng tên.

### Giới hạn còn lại

- TOOL-025 hỏi “20 km/ngày, sạc nhà, chi phí năng lượng trong 6 tháng” vẫn trả `none` ở lượt cuối. Tool hiện chỉ tính chi phí mỗi tháng, không có trường tổng kỳ hạn; không được tự nhân 6 tháng. Cần xử lý tiếp việc planner bỏ sót câu hỏi multi-period, rồi có thể cần mở rộng contract nếu triển khai phép tính tổng kỳ hạn.
- Kết quả live thay đổi giữa các lượt model. Recovery 8 ca: Jev 8, Vilao 21; lượt hai ca: Jev 2, Vilao 4; lượt ưu tiên cuối: Jev 2, Vilao 5. Các lượt lặp không phải mẫu độc lập.

## Audit toàn lab 2026-10-12

Compare với danh sách xe rỗng và không unknown mention trả needs_info hỏi xe cần so sánh. Nếu có tên xe lạ vẫn no_evidence/partial theo dữ liệu thật. Test tool_answers 40/40 và regression rỗng có red trước sửa. CLI live vẫn tắt Tool18 tại main.py; không suy kiểm API source thành live tool pass.

Đối chiếu từng phần, lệnh, log red/fix/retest, full cuối 549/549 và acceptance 62/62: [nhật ký audit](audit_logic_20261012.md). Kết quả fixture/offline và API thật được ghi riêng; giới hạn/phần live còn mở xem nhật ký tổng. Yêu cầu kiểm toàn bộ hiện tại thay giới hạn dừng sau một phần của phiên cũ.

Kiểm cuối sau hardening metadata dedup/rewrite_proof và sửa “tối đa” bị nhầm đại từ: 19 regression methods, 39 module 552/552, full v3 552/552 (31.946s), acceptance v3 62/62 (0.365s). Các số 16 regression/549 ở đoạn trước là lượt trước sửa thêm. Log cuối và trạng thái API thật nằm trong nhật ký tổng.
