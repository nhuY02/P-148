# 02 — Bộ ca đánh giá và baseline

**Trạng thái:** Đã thực hiện và kiểm lại live trên câu tổng hợp được cho phép; lệnh, kết quả trước/sau, nguyên nhân và cách xử lý nằm trong [description](../description/02_baseline_cases.md). Nội dung dưới đây là yêu cầu task, không phải log chạy.
**Nguồn:** [PLAN_FAQ_GATE_AI.md](../PLAN_FAQ_GATE_AI.md) (Task 1), [report_faq.md](../report_faq.md).
**Phụ thuộc:** 01_data_contract.

**Nút flowchart:** Toàn luồng; đo các nhánh trước thay đổi.
**File dự kiến khi triển khai:** Acceptance/evaluation fixture và báo cáo baseline; SQLite mặc định chỉ đọc. Đối chiếu code thực tế trước khi sửa.

## Quy trình thực hiện và ghi log

- Trước khi làm: đọc WORK_STATUS.md, kiểm code hiện tại và xác định test liên quan; chỉ thực hiện phần này trong lượt.
- Giữ Data v4 chỉ đọc; không tạo nhánh/backup hoặc thay dữ liệu nguồn khi không có yêu cầu. Chỉ gửi câu có thông tin cá nhân tới API live khi có phép tương ứng.
- Trong file description cùng tên, ghi theo thời gian: bước đã làm, cách làm, file đã sửa, lệnh test, kết quả thực tế, lỗi còn lại và bước tiếp theo. Cập nhật WORK_STATUS.md ngay sau phần quan trọng.
- Hoàn thành phần này thì báo kết quả và dừng để người dùng xem trước khi chuyển phần tiếp theo.

## Nội dung cần làm

- Lập ca FAQ trùng/khác điều kiện, ngoài chủ đề, Jev chưa chắc, Data v4 thiếu chứng cứ, câu nhiều ý và câu nối tiếp.
- Ghi ca người dùng đã nêu: muốn/không muốn mua, giá âm, −20 km/h, ngân sách 8/15/20 triệu, lương 8 triệu/tháng, trả góp và xe Evo.
- Kiểm kê FAQ hiện có ở chế độ chỉ đọc để nhận biết câu chuẩn chứa hồ sơ; không sửa hoặc xóa SQLite.
- Chạy CLI/test hiện có để ghi kết quả, nguồn, số API call, độ trễ và chi phí khi có thể; đánh dấu rõ ca chưa kiểm live.

## Luồng của phần này

Ca có nhãn → chạy runtime hiện tại → ghi đầu ra thực tế → so với hành vi mục tiêu → giữ tập holdout chưa dùng để viết quy tắc.

## Ví dụ mục tiêu (chưa phải kết quả chạy)

- “Tôi không muốn mua xe” có nhãn không kích hoạt gợi ý; nếu runtime gợi ý thì ghi lỗi thật, không sửa kết quả.
- “Lương tôi 8 triệu/tháng” có nhãn monthly_income, không phải purchase_budget.

## Kiểm chứng khi triển khai

- Không điền số đo dự kiến như kết quả thật; mỗi ca có input, kỳ vọng, output quan sát và trạng thái offline/live.
- Câu có dữ liệu cá nhân chỉ dùng live khi đã có phép tương ứng; tập holdout không dùng để chỉnh prompt.

**Hoàn thành khi:** Có baseline đủ để so sánh từng phần sau này mà không dựa vào vài trace thuận lợi.
