# 06 — Định tuyến hit, ngoài chủ đề và FAQ miss

**Trạng thái:** Đã thực hiện và kiểm chứng ngày 2026-10-11; kết quả thực tế ở [nhật ký phần 06](../description/06_routing.md). Các ví dụ dưới đây vẫn là tiêu chí thiết kế.
**Nguồn:** [PLAN_FAQ_GATE_AI.md](../PLAN_FAQ_GATE_AI.md) (Task 4), [report_faq.md](../report_faq.md).
**Phụ thuộc:** 04_jev_decision, 05_faq_hit_validation.

**Nút flowchart:** D → E → O/F.
**File dự kiến khi triển khai:** logic.py, main.py trace và test định tuyến. Đối chiếu code thực tế trước khi sửa.

## Quy trình thực hiện và ghi log

- Trước khi làm: đọc WORK_STATUS.md, kiểm code hiện tại và xác định test liên quan; chỉ thực hiện phần này trong lượt.
- Giữ Data v4 chỉ đọc; không tạo nhánh/backup hoặc thay dữ liệu nguồn khi không có yêu cầu. Chỉ gửi câu có thông tin cá nhân tới API live khi có phép tương ứng.
- Trong file description cùng tên, ghi theo thời gian: bước đã làm, cách làm, file đã sửa, lệnh test, kết quả thực tế, lỗi còn lại và bước tiếp theo. Cập nhật WORK_STATUS.md ngay sau phần quan trọng.
- Hoàn thành phần này thì báo kết quả và dừng để người dùng xem trước khi chuyển phần tiếp theo.

## Nội dung cần làm

- Ưu tiên FAQ hit hợp lệ; nếu miss và unrelated rõ, trả lời ngắn về phạm vi hỗ trợ.
- Nếu related hoặc uncertain, chuyển AI; candidate list rỗng không tự dẫn tới từ chối.
- Nếu Jev lỗi hoặc quyết định mâu thuẫn, đi nhánh AI/clarify an toàn và ghi trace.
- Tạm giữ backend trả lời cũ sau router để so riêng tác động định tuyến trước khi thay AI planner.

## Luồng của phần này

validated FAQ hit → trả cache; miss + unrelated rõ → phạm vi hỗ trợ; miss + related/uncertain → AI.

## Ví dụ mục tiêu (chưa phải kết quả chạy)

- “Thời tiết hôm nay?” đi nhánh ngoài chủ đề.
- “Tôi lương 8 triệu/tháng” trong phiên mua xe đi nhánh AI dù không có FAQ.

## Kiểm chứng khi triển khai

- Test ba nhánh, candidate list rỗng và Jev timeout; kiểm không gọi writer ở FAQ hit.
- So tỷ lệ từ chối nhầm với baseline trước khi chuyển sang phần 07.

**Hoàn thành khi:** Mỗi lượt có đúng một nhánh và trace giải thích lý do.
