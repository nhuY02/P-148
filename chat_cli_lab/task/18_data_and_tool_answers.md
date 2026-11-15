# 18 — AI trả lời từ Data và kết quả tool

**Trạng thái:** Đã triển khai runtime; kiểm offline32test riêng,315tests chung và62acceptance đạt. Providers giả lập; chưa live18.
**Spec:** [18_data_and_tool_answers.md](../spec/18_data_and_tool_answers.md).
**Log:** [18_data_and_tool_answers.md](../description/18_data_and_tool_answers.md).
**Phạm vi chốt:** so sánh xe + chi phí điện–xăng + trả góp. Lượt tạo task chỉ đọc code và viết tài liệu.

## File dự kiến khi triển khai

- Lab: tool_registry.py/tool_adapter.py/tool_contract.py (tên đề xuất), data_source.py, planner.py, executor.py, providers.py, grounded_writer.py/composition.py, evidence_review.py, logic.py, json_data.py, main.py và tests/test_tool_answers.py cùng fixtures phù hợp.
- Shared tools: chỉ refactor nhỏ `src/tools/catalog.py`, vehicle_compare.py, cost_calculator.py/installment_calculator.py nếu cần injection/shared deterministic core. Ưu tiên tái dùng công thức tool, không viết lại công thức độc lập trong AI hoặc CLI.
- Tài liệu: spec/task/description18, DATA_CONTRACT, README, AGENT, kế hoạch luồng và WORK_STATUS.
- Không tái tạo toàn bộ src.services/backend hay sửa frontend trong18. Nếu adapter thực sự cần thay đổi lớn ngoài phạm vi, ghi rõ dependency và tách công việc, không giả vờ tool đã chạy.

## Các bước thực hiện

### 18.1 — Kiểm kê và tái hiện dependency/schema

1. Đọc WORK_STATUS, AGENT và bộ tài liệu18; kiểm code hiện tại, không dùng số test lịch sử làm kết quả mới.
2. Kiểm signature/validation/output của ba tool, imports và test_tools. Import/chạy kiểm có kiểm soát, không khởi động app/database seed để gọi calculator.
3. Xác định dữ liệu repository cũ kỳ vọng và schema Data v4 hiện có. Kiểm coverage energy profiles theo vehicle_id/configuration_id; kiểm nguồn giá điện/xăng và assumptions có thật. Không tạo dữ liệu để ép tool chạy.
4. Ghi red/failure thực tế. Missing src.services phải được giải quyết bằng nối dependency/adapter có contract; không thêm module giả che import.

### 18.2 — Chốt contract và adapter dùng Data v4

1. Thiết kế ToolRequest/ToolResult/bundle theo spec, giới hạn tool allowlist và số lần gọi/repair trong một lượt.
2. Mapping catalogue, price/configuration và energy profile phải có provenance. Kiểm đủ source_ids, thời hạn, cờ usable_for_estimate, miền giá trị và đơn vị.
3. Fingerprint/version phải bao gồm energy_profiles và nguồn/assumptions thêm vào cho phép tính; khi giá/profile/tool version đổi không dùng cache cũ.
4. Tách input user, nguồn công bố, snapshot và giả định dự án. Không biến input của người dùng thành source công bố.
5. Cho tool nhận data/context đã kiểm bằng injection hoặc shared core hẹp; giữ tương thích callers cũ nếu refactor src/tools. Không dùng HTTP/frontend bắt buộc cho CLI nếu cùng core có thể gọi trực tiếp.

### 18.3 — AI lập kế hoạch và gọi tool

1. AI đọc câu gốc, ngữ cảnh và capability/schema tool, đề xuất yêu cầu có kiểu; code validate rồi thực thi.
2. Không dùng keyword router để tự quyết đáp án nghiệp vụ. Parser/guards vẫn kiểm số/đơn vị/nguồn; không bỏ entity đã biết khi entity khác thiếu.
3. So sánh đủ xe: gọi compare với hồ sơ đã chuẩn hóa, giữ cấu hình/pin khi diễn giải chênh lệch. Thiếu một xe: trả phần có dữ liệu và missing, không tạo entity giả cho đủ2.
4. Chi phí: lấy energy profile đúng xe/cấu hình, distance/days/charging/prices từ nguồn hoặc user/session. Tham chiếu xe xăng chỉ là scenario rõ ràng. Không tự dùng mức tiêu hao dự án cho hãng Honda mà không disclosure.
5. Trả góp: lấy giá có nguồn, các vai trò tiền/kỳ hạn/lãi rõ; gọi công thức có thật. Phân biệt mô phỏng với chính sách tài chính/hợp đồng thực và kết quả xét duyệt.
6. Multi-question có thể trả catalog evidence + một/nhiều tool result. Đầu vào đổi như “30km/ngày”, “sạc tại nhà”, “trả trước5triệu” phải cập nhật đúng trường và gọi lại tool; không tái sử dụng số cũ.

### 18.4 — Review, writer và FAQ/session

1. AI review mức đáp ứng từng question_unit từ Data + result, không coi một tool thành nguồn gốc thay cho input provenance.
2. Writer nhận parts catalog/derived/missing/warnings; code kiểm giữ số, dấu, đơn vị, cấu hình, assumptions và scope. Không bỏ cảnh báo cho đáp án ngắn hơn.
3. Review/provider/tool lỗi giữ phần catalog đã kiểm khi còn có; log lỗi/repair riêng. Không khẳng định không có dữ liệu chỉ vì API lỗi. Không tự chọn các đoạn RAG chung thay cho fact của xe đã biết.
4. Session JSON lưu tool_requests/results, input_changes, source/version, assumptions và kết quả validator. Trace CLI đọc được nguyên nhân gọi/không gọi/lỗi tool. Không ghi secrets.
5. Kết quả tính riêng phiên không vào FAQ công khai; giữ chính sách accept/chuyển câu/thoát và dispute/revision đã chốt cho FAQ đủ điều kiện. Không phá gate bằng việc gắn nhãn grounded cho output mô phỏng.

### 18.5 — Test đầu, phản biện, sửa và test cuối

Thiết kế fixtures có nhãn trước chạy, gồm:

| Nhóm | Ca kiểm bắt buộc |
| --- | --- |
| So sánh | Hai xe đủ nguồn; Evo + Honda chưa có mẫu; một/tất cả bên thiếu; không lấy xe cũ thế chỗ; giữ cấu hình/pin; null không thành0/không hỗ trợ |
| Năng lượng | Đủ input; thiếu profile/giá; profile sai pin; quãng đường0/âm/NaN/bool; số ngày ngoài miền; snapshot cũ; đổi input trong phiên; saving âm; không gọi TCO |
| Trả góp | Đủ input; lãi0; thiếu lãi/kỳ hạn; nhầm thu nhập thành down/budget; down>=price; tháng/lãi ngoài miền; không hứa xét duyệt; không bỏ phí chưa tính |
| AI/adapter | Đề xuất tool không allowlist; thêm số không có nguồn; review status/ID sai; tool exception; writer đổi số/nguồn; dependency thiếu; kiểm adapter với tool thực, không chỉ mock |
| FAQ/phiên | Không lưu personalized tool result; tính lại sau đổi tham số; fingerprint đổi; JSON history/latest đúng; feedback other không hỏi mẫu; FAQ bị chê vẫn bị ngừng dùng |

- Chạy test riêng18 trước, ghi codepath/provider thực hay giả lập.
- Đối chiếu spec từng mục; tự phản biện false equivalence giữa nguồn/tham chiếu/estimate, mất known entity, missing dependencies, preset giá cũ và rò tham số phiên.
- Sửa đúng nguyên nhân và chạy lại sau code cuối. Kiểm chung nhóm chịu ảnh hưởng; không đổi nhãn baseline để che regression.
- Live chỉ dùng ca/payload đã được phép cho chức năng18. Quyền baseline trước không được tự suy thành quyền gửi dữ liệu phiên/cá nhân mới hoặc truy cập nguồn ngoài.

**Bàn giao khi:** luồng thực thi đáp ứng spec, test cuối đạt và log nêu rõ coverage/giới hạn. Nếu chỉ có adapter mock, không đánh dấu18 hoàn thành. Dừng sau18, không tự làm17 hay phần tiếp theo.
