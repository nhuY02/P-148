# 07 — AI hiểu câu mới thành QueryFrame

**Trạng thái:** Đã triển khai và kiểm chứng phạm vi phần 07 ngày 2026-10-11; xem [log thực tế](../description/07_queryframe_planner.md). Pending clarification thuộc phần 08, executor QueryFrame/EvidenceBundle thuộc phần sau.
**Nguồn:** [PLAN_FAQ_GATE_AI.md](../PLAN_FAQ_GATE_AI.md) (Task 5), [report_faq.md](../report_faq.md).
**Phụ thuộc:** 01_data_contract, 06_routing.

**Nút flowchart:** F → Q.
**File dự kiến khi triển khai:** providers.py, logic.py, module schema/validation và test planner. Đối chiếu code thực tế trước khi sửa.

## Quy trình thực hiện và ghi log

- Trước khi làm: đọc WORK_STATUS.md, kiểm code hiện tại và xác định test liên quan; chỉ thực hiện phần này trong lượt.
- Giữ Data v4 chỉ đọc; không tạo nhánh/backup hoặc thay dữ liệu nguồn khi không có yêu cầu. Chỉ gửi câu có thông tin cá nhân tới API live khi có phép tương ứng.
- Trong file description cùng tên, ghi theo thời gian: bước đã làm, cách làm, file đã sửa, lệnh test, kết quả thực tế, lỗi còn lại và bước tiếp theo. Cập nhật WORK_STATUS.md ngay sau phần quan trọng.
- Hoàn thành phần này thì báo kết quả và dừng để người dùng xem trước khi chuyển phần tiếp theo.

## Nội dung cần làm

- Thay fallback chọn intent hữu hạn bằng planner tạo operation rộng như lookup, list, compare, recommend, explain, clarify hoặc out_of_scope.
- Cho AI tách nhiều ý, giữ ngữ cảnh phiên và gán role cho tiền: purchase_budget, monthly_income, down_payment, monthly_payment_limit.
- Code kiểm JSON/schema, số, dấu, đơn vị, entity ID từ catalog, phủ định và điều kiện so sánh với lời người dùng; từ chối dữ kiện không đối chiếu được.
- Không cho planner tự cấp giá, thông số, fact ID hoặc source ID; câu chưa rõ chuyển phần 08.

## Luồng của phần này

FAQ miss → AI lập QueryFrame → code xác minh → executor hoặc hỏi làm rõ/ngoài chủ đề.

## Ví dụ mục tiêu (chưa phải kết quả chạy)

- “Tôi muốn mua xe” và “Tôi không muốn mua xe” phải khác ý định; câu thứ hai không tự kích hoạt gợi ý.
- “Lương 8 triệu/tháng” là monthly_income; “ngân sách 8 triệu” là purchase_budget; “giá âm” không bị đổi dấu.
- “Evo giá bao nhiêu và sạc bao lâu?” thành hai question_units, giữ riêng điều kiện giá và loại sạc.

## Kiểm chứng khi triển khai

- Test planner giả lập cho JSON sai, entity không tồn tại, số sai dấu/đơn vị, multi-intent và câu ngoài chủ đề.
- Các ví dụ “gợi ý”, “các loại xe Evo”, “Amio khác Amio S như nào” đi qua operation chung, không thêm nhãn riêng theo mẫu câu.

**Hoàn thành khi:** AI hiểu câu có cấu trúc, còn code vẫn sở hữu việc xác minh dữ kiện.
