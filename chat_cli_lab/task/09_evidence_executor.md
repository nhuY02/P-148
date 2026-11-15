# 09 — Tra Data v4 và tạo EvidenceBundle

**Trạng thái:** Hoàn thành phần 09 ngày 2026-10-11; kết quả/giới hạn trong description cùng tên. Test riêng 20/20, test chung để sau; dừng trước phần 10.
**Nguồn:** [PLAN_FAQ_GATE_AI.md](../PLAN_FAQ_GATE_AI.md) (Task 6), [report_faq.md](../report_faq.md).
**Phụ thuộc:** 07_queryframe_planner, 08_clarification_session.

**Nút flowchart:** Q → G → I.
**File dự kiến khi triển khai:** data_source.py, logic.py, module executor/evidence và test tích hợp. Đối chiếu code thực tế trước khi sửa.

## Quy trình thực hiện và ghi log

- Trước khi làm: đọc WORK_STATUS.md, kiểm code hiện tại và xác định test liên quan; chỉ thực hiện phần này trong lượt.
- Giữ Data v4 chỉ đọc; không tạo nhánh/backup hoặc thay dữ liệu nguồn khi không có yêu cầu. Chỉ gửi câu có thông tin cá nhân tới API live khi có phép tương ứng.
- Trong file description cùng tên, ghi theo thời gian: bước đã làm, cách làm, file đã sửa, lệnh test, kết quả thực tế, lỗi còn lại và bước tiếp theo. Cập nhật WORK_STATUS.md ngay sau phần quan trọng.
- Hoàn thành phần này thì báo kết quả và dừng để người dùng xem trước khi chuyển phần tiếp theo.

## Nội dung cần làm

- Tạo executor nhận operation, entity IDs, field/filter và điều kiện từ QueryFrame hợp lệ.
- Dùng API DataSource hiện có để lookup/list/compare/explain; phần recommend theo ngân sách/trả góp được tách ở 10/11 nhưng dùng cùng hợp đồng EvidenceBundle. Đối chiếu pin, vùng, loại giá, loại sạc, số và nguồn.
- Trả fact ID, text, source ID, xe và điều kiện cùng trạng thái evidence; không nhận fact do AI planner tự cung cấp.
- Nếu nguồn chỉ liên quan một phần, ghi partial/no_evidence và không nâng nó thành khẳng định chắc chắn.

## Luồng của phần này

QueryFrame đã kiểm → Data v4 → EvidenceBundle → AI writer hoặc câu thiếu dữ liệu.

## Ví dụ mục tiêu (chưa phải kết quả chạy)

- Hỏi thời gian sạc AC thì thời gian sạc tiêu chuẩn chưa xác nhận phương pháp AC không đủ để kết luận.
- So sánh hai xe chỉ nêu khác biệt khi cùng thuộc tính và cùng điều kiện đều có nguồn.
- Đoạn chỉ liên quan đến an toàn hoặc đi mưa không đủ để kết luận một khả năng an toàn cụ thể chưa được nguồn xác nhận.

## Kiểm chứng khi triển khai

- Test cùng QueryFrame cho kết quả xác định được; đổi vùng/pin/loại sạc dẫn tới fact khác hoặc no_evidence.
- Kiểm không có fact không nguồn và Data v4 vẫn chỉ đọc.

**Hoàn thành khi:** Mọi khẳng định chuẩn bị đưa cho writer đều có nguồn phù hợp đúng điều kiện.
