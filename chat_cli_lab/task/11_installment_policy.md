# 11 — Tư vấn trả góp theo dữ liệu đã xác minh

**Trạng thái:** Hoàn thành phần 11 ngày 2026-10-11; test riêng 14/14 OK. Dữ liệu thật thiếu điều khoản vay; phép tính chỉ kiểm bằng fixture tổng hợp. Xem log và giới hạn.
**Nguồn:** [PLAN_FAQ_GATE_AI.md](../PLAN_FAQ_GATE_AI.md) (Task 7), [report_faq.md](../report_faq.md).
**Phụ thuộc:** 07_queryframe_planner, 09_evidence_executor, 10_budget_recommendation.

**Nút flowchart:** G → I → J/K cho câu trả góp.
**File dự kiến khi triển khai:** logic.py, data_source.py, schema/validation tiền và test điều khoản. Đối chiếu code thực tế trước khi sửa.

## Quy trình thực hiện và ghi log

- Trước khi làm: đọc WORK_STATUS.md, kiểm code hiện tại và xác định test liên quan; chỉ thực hiện phần này trong lượt.
- Giữ Data v4 chỉ đọc; không tạo nhánh/backup hoặc thay dữ liệu nguồn khi không có yêu cầu. Chỉ gửi câu có thông tin cá nhân tới API live khi có phép tương ứng.
- Trong file description cùng tên, ghi theo thời gian: bước đã làm, cách làm, file đã sửa, lệnh test, kết quả thực tế, lỗi còn lại và bước tiếp theo. Cập nhật WORK_STATUS.md ngay sau phần quan trọng.
- Hoàn thành phần này thì báo kết quả và dừng để người dùng xem trước khi chuyển phần tiếp theo.

## Nội dung cần làm

- Kiểm kê Data v4 về trả trước, lãi suất, kỳ hạn, phí, ngày hiệu lực và phạm vi áp dụng; phân biệt chương trình ưu đãi với hợp đồng vay đầy đủ.
- Giữ monthly_income là thu nhập; hỏi cách mua khi chưa rõ. Với trả góp, hỏi tiền trả trước, mức góp tối đa/tháng và kỳ hạn nếu chúng cần cho phép tính.
- Chỉ đưa con số góp khi công thức và tất cả điều khoản cần thiết có nguồn còn hiệu lực; nếu thiếu, nêu rõ chưa tính chính xác được.
- Không suy người dùng đủ điều kiện duyệt vay và không áp tỷ lệ lương cố định. Kết quả cá nhân không lưu FAQ chung.

## Luồng của phần này

Người dùng nói lương/trả góp → xác định vai trò tiền + thiếu thông tin → kiểm điều khoản Data v4 → tính có nguồn hoặc báo thiếu.

## Ví dụ mục tiêu (chưa phải kết quả chạy)

- “Lương tôi 8 triệu/tháng” → hỏi trả thẳng hay trả góp; không coi 8 triệu là giá xe tối đa.
- “Trả trước 5 triệu, góp tối đa 1 triệu/tháng” → chỉ tính khi có kỳ hạn, lãi/phí và chính sách áp dụng đã xác minh.

## Kiểm chứng khi triển khai

- Test thiếu từng điều khoản, chính sách hết hiệu lực, số âm và khác vai trò tiền.
- Kiểm câu trả lời không khẳng định được duyệt vay, không làm mất nguồn và không lưu thông tin thu nhập vào FAQ.

**Hoàn thành khi:** Tư vấn trả góp có giới hạn rõ ràng theo dữ liệu thực có, không suy từ lương.
