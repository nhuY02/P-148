# 17 — Dọn luồng cũ và cập nhật tài liệu

**Trạng thái:** Đã thực hiện; các mục dưới đây là yêu cầu, kết quả thực đo nằm trong description17.
**Nguồn:** [PLAN_FAQ_GATE_AI.md](../PLAN_FAQ_GATE_AI.md) (Task 10), [report_faq.md](../report_faq.md).
**Phụ thuộc:** 16_end_to_end_evaluation đạt tiêu chí.

**Nút flowchart:** Toàn flowchart sau khi đường mới đạt.
**File dự kiến khi triển khai:** logic.py, providers.py, offline_rules.py, main.py, README, LOGIC_AND_JEV.md, PLAN_FAQ_GATE_AI.md, report_faq.md và WORK_STATUS.md. Đối chiếu code thực tế trước khi sửa.

## Quy trình thực hiện và ghi log

- Trước khi làm: đọc WORK_STATUS.md, kiểm code hiện tại và xác định test liên quan; chỉ thực hiện phần này trong lượt.
- Giữ Data v4 chỉ đọc; không tạo nhánh/backup hoặc thay dữ liệu nguồn khi không có yêu cầu. Chỉ gửi câu có thông tin cá nhân tới API live khi có phép tương ứng.
- Trong file description cùng tên, ghi theo thời gian: bước đã làm, cách làm, file đã sửa, lệnh test, kết quả thực tế, lỗi còn lại và bước tiếp theo. Cập nhật WORK_STATUS.md ngay sau phần quan trọng.
- Hoàn thành phần này thì báo kết quả và dừng để người dùng xem trước khi chuyển phần tiếp theo.

## Nội dung cần làm

- Xác định nhánh intent/message_type Jev cũ, các quy tắc offline cũ và các vá riêng không còn dùng; chỉ xóa khi test mới chứng minh có đường thay thế, giữ chế độ offline hoạt động.
- Cập nhật trace CLI, README, LOGIC_AND_JEV.md, PLAN_FAQ_GATE_AI.md, report_faq.md và WORK_STATUS.md theo hành vi đã kiểm.
- Đánh dấu rõ các giới hạn còn lại như dữ liệu trả góp thiếu hoặc ca live chưa được phép gửi API.
- Chạy lại test và kiểm tài liệu không còn mô tả hai runtime mâu thuẫn.

## Luồng của phần này

Đánh giá phần 16 đạt → dọn code cũ → chạy lại kiểm thử → cập nhật tài liệu và trạng thái.

## Ví dụ mục tiêu (chưa phải kết quả chạy)

- Khi Jev chỉ còn trả FAQDecision, README không tiếp tục nói Jev chọn intent trả lời.
- Nếu chính sách trả góp chưa đủ dữ liệu, tài liệu ghi chính xác giới hạn thay vì tuyên bố tính được.

## Kiểm chứng khi triển khai

- Chạy test gốc, acceptance và kiểm live phù hợp sau dọn code; đối chiếu trace với tài liệu.
- Kiểm không còn nhánh cũ âm thầm bỏ qua ngân sách hoặc tự trả FAQ khi thiếu điều kiện.

**Hoàn thành khi:** Code, trace và tài liệu mô tả cùng một luồng, với các giới hạn còn lại được ghi rõ.
