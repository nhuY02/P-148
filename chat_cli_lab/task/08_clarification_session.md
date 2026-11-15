# 08 — Hỏi làm rõ và nhớ câu đang chờ

**Trạng thái:** Hoàn thành phần 08 ngày 2026-10-11; kết quả và giới hạn tại description cùng tên. Chỉ test riêng theo yêu cầu người dùng; dừng trước phần 09.
**Nguồn:** [PLAN_FAQ_GATE_AI.md](../PLAN_FAQ_GATE_AI.md) (Task 5), [report_faq.md](../report_faq.md).
**Phụ thuộc:** 07_queryframe_planner.

**Nút flowchart:** Q → P → F/G ở lượt tiếp theo.
**File dự kiến khi triển khai:** logic.py, module trạng thái phiên nếu cần và test hội thoại nhiều lượt. Đối chiếu code thực tế trước khi sửa.

## Quy trình thực hiện và ghi log

- Trước khi làm: đọc WORK_STATUS.md, kiểm code hiện tại và xác định test liên quan; chỉ thực hiện phần này trong lượt.
- Giữ Data v4 chỉ đọc; không tạo nhánh/backup hoặc thay dữ liệu nguồn khi không có yêu cầu. Chỉ gửi câu có thông tin cá nhân tới API live khi có phép tương ứng.
- Trong file description cùng tên, ghi theo thời gian: bước đã làm, cách làm, file đã sửa, lệnh test, kết quả thực tế, lỗi còn lại và bước tiếp theo. Cập nhật WORK_STATUS.md ngay sau phần quan trọng.
- Hoàn thành phần này thì báo kết quả và dừng để người dùng xem trước khi chuyển phần tiếp theo.

## Nội dung cần làm

- Khi QueryFrame báo clarify hoặc thiếu điều kiện quan trọng, tạo một câu hỏi làm rõ tập trung vào điểm thiếu.
- Giữ câu gốc, dữ kiện đã xác nhận và điểm còn mơ hồ trong trạng thái phiên; định nghĩa cách reset và tránh dùng nhầm câu chờ cũ.
- Lượt sau ghép lời người dùng với câu đang chờ, cho AI/validator kiểm lại rồi mới tra Data v4.
- Không lưu raw câu hỏi đang chờ hoặc câu hỏi làm rõ như một FAQ đã có đáp án.

## Luồng của phần này

Câu mơ hồ → hỏi làm rõ + pending → người dùng bổ sung → QueryFrame mới → kiểm và tra dữ liệu.

## Ví dụ mục tiêu (chưa phải kết quả chạy)

- “−20 km/h” → “Bạn muốn nói dưới 20 km/h hay đang ghi một số âm?”; câu trả lời “dưới 20” làm rõ operator.
- “Tôi lương 8 triệu/tháng” trong ngữ cảnh mua xe → hỏi mua trả thẳng hay trả góp; chưa gợi ý xe.

## Kiểm chứng khi triển khai

- Test chuỗi hai/ba lượt, reset phiên, câu trả lời không liên quan tới câu chờ và câu chờ hết hiệu lực.
- Kiểm FAQ SQLite và faq_view.md không xuất hiện câu cá nhân/câu làm rõ sau những lượt này.

**Hoàn thành khi:** Người dùng có thể bổ sung một ý ngắn mà hệ thống vẫn hiểu đúng câu đang hỏi.
