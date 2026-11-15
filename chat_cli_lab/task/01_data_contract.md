# 01 — Hợp đồng dữ liệu của luồng

**Trạng thái:** Đã thực hiện phần hợp đồng; lệnh và kết quả thật được ghi trong [description](../description/01_data_contract.md). Nội dung dưới đây là yêu cầu của task, không phải log chạy.
**Nguồn:** [PLAN_FAQ_GATE_AI.md](../PLAN_FAQ_GATE_AI.md) (Task 1), [report_faq.md](../report_faq.md).
**Phụ thuộc:** Không.

**Nút flowchart:** Toàn luồng; định nghĩa dữ liệu trao đổi giữa C, F, G và L.
**File dự kiến khi triển khai:** Tài liệu hợp đồng mới, fixture/schema test; chưa sửa runtime. Đối chiếu code thực tế trước khi sửa.

## Quy trình thực hiện và ghi log

- Trước khi làm: đọc WORK_STATUS.md, kiểm code hiện tại và xác định test liên quan; chỉ thực hiện phần này trong lượt.
- Giữ Data v4 chỉ đọc; không tạo nhánh/backup hoặc thay dữ liệu nguồn khi không có yêu cầu. Chỉ gửi câu có thông tin cá nhân tới API live khi có phép tương ứng.
- Trong file description cùng tên, ghi theo thời gian: bước đã làm, cách làm, file đã sửa, lệnh test, kết quả thực tế, lỗi còn lại và bước tiếp theo. Cập nhật WORK_STATUS.md ngay sau phần quan trọng.
- Hoàn thành phần này thì báo kết quả và dừng để người dùng xem trước khi chuyển phần tiếp theo.

## Nội dung cần làm

- Định nghĩa FAQDecision: selected_key hoặc none, related/unrelated/uncertain, confidence và lý do; không chứa fact do Jev tự tạo.
- Định nghĩa QueryFrame: operation rộng, question_units, entity ID từ catalog, điều kiện, phủ định và money role gồm purchase_budget, monthly_income, down_payment, monthly_payment_limit.
- Định nghĩa điều kiện số với field, operator, value, unit; giữ dấu âm và phân biệt km/h với km/ngày. Định nghĩa EvidenceBundle với fact ID, nguồn, điều kiện và trạng thái.
- Ghi rõ câu hỏi chưa rõ ý được giữ trong phiên; FAQ chỉ dành cho Q&A công khai có thể dùng lại. Đưa ví dụ JSON hợp lệ/không hợp lệ vào tài liệu hợp đồng.

## Luồng của phần này

Đầu vào người dùng → Jev có quyết định có kiểu → AI lập QueryFrame khi FAQ miss → code kiểm schema → executor trả EvidenceBundle.

## Ví dụ mục tiêu (chưa phải kết quả chạy)

- “Ngân sách 15 triệu” phải mang role purchase_budget; “lương 8 triệu/tháng” phải mang role monthly_income.
- “−20 km/h” đứng riêng không được tự biến thành max_speed_kmh < 20; QueryFrame phải báo mơ hồ hoặc cần làm rõ.

## Kiểm chứng khi triển khai

- Kiểm schema từ chối selected_key không nằm trong danh sách FAQ ứng viên và entity ID không có trong catalog.
- Kiểm đầu vào sai dấu, đơn vị, role tiền hoặc fact do AI tự đặt bị từ chối; chưa gọi API live trong phần này.

**Hoàn thành khi:** Hợp đồng và ví dụ đủ để các phần 03–14 cùng dùng một nghĩa cho từng trường.
