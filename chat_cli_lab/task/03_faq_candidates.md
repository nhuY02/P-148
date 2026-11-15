# 03 — Tìm FAQ ứng viên

**Trạng thái:** Đã thực hiện; lệnh, kết quả thật, đối chiếu và giới hạn nằm trong [description](../description/03_faq_candidates.md). Nội dung dưới đây là yêu cầu task, không phải log chạy.
**Nguồn:** [PLAN_FAQ_GATE_AI.md](../PLAN_FAQ_GATE_AI.md) (Task 2), [report_faq.md](../report_faq.md).
**Phụ thuộc:** 01_data_contract, 02_baseline_cases.

**Nút flowchart:** A → B → C.
**File dự kiến khi triển khai:** storage.py và test tìm FAQ; metadata mới nếu hợp đồng phần 01 yêu cầu. Đối chiếu code thực tế trước khi sửa.

## Quy trình thực hiện và ghi log

- Trước khi làm: đọc WORK_STATUS.md, kiểm code hiện tại và xác định test liên quan; chỉ thực hiện phần này trong lượt.
- Giữ Data v4 chỉ đọc; không tạo nhánh/backup hoặc thay dữ liệu nguồn khi không có yêu cầu. Chỉ gửi câu có thông tin cá nhân tới API live khi có phép tương ứng.
- Trong file description cùng tên, ghi theo thời gian: bước đã làm, cách làm, file đã sửa, lệnh test, kết quả thực tế, lỗi còn lại và bước tiếp theo. Cập nhật WORK_STATUS.md ngay sau phần quan trọng.
- Hoàn thành phần này thì báo kết quả và dừng để người dùng xem trước khi chuyển phần tiếp theo.

## Nội dung cần làm

- Đổi FAQStore.candidates để không yêu cầu danh sách intent; đọc câu chuẩn và metadata của FAQ có thể xét.
- Xếp ứng viên theo mức gần nghĩa, giới hạn số mục đưa Jev, lưu trace lý do và không lấy answer làm kết luận.
- Kiểm cặp dễ nhầm: xe khác, gồm/chưa gồm pin, một/hai pin, giá vùng, phủ định, toán tử và đơn vị.
- Khi không có ứng viên, vẫn cho câu qua Jev ở phần 04 để xét liên quan.

## Luồng của phần này

Câu người dùng → retrieval → 0..k FAQ ứng viên → Jev. Danh sách rỗng không đồng nghĩa câu ngoài chủ đề.

## Ví dụ mục tiêu (chưa phải kết quả chạy)

- “Evo giá chưa gồm pin?” có thể đề cử FAQ “giá gồm pin”, nhưng đó chưa phải FAQ hit.
- “Ngân sách 15 triệu” không được lấy đáp án của câu “ngân sách 20 triệu”.

## Kiểm chứng khi triển khai

- Đo recall ứng viên trên tập có nhãn; kiểm DB và faq_view.md vẫn đọc được.
- Nếu chồng lấp từ bỏ sót nhiều, ghi số đo trước khi quyết định có thử embedding/hybrid.

**Hoàn thành khi:** FAQ tương đương lọt vào shortlist và retrieval không tự xuất đáp án.
