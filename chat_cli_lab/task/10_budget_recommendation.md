# 10 — Gợi ý xe theo ngân sách mua

**Trạng thái:** Hoàn thành phần 10 ngày 2026-10-11; test riêng 15/15. Kết quả/giới hạn ở description cùng tên; dừng trước phần 11.
**Nguồn:** [PLAN_FAQ_GATE_AI.md](../PLAN_FAQ_GATE_AI.md) (Task 7), [report_faq.md](../report_faq.md).
**Phụ thuộc:** 07_queryframe_planner, 09_evidence_executor.

**Nút flowchart:** G → I → K/R cho gợi ý theo giá.
**File dự kiến khi triển khai:** logic.py, data_source.py, schema/validation tiền và test chính sách. Đối chiếu code thực tế trước khi sửa.

## Quy trình thực hiện và ghi log

- Trước khi làm: đọc WORK_STATUS.md, kiểm code hiện tại và xác định test liên quan; chỉ thực hiện phần này trong lượt.
- Giữ Data v4 chỉ đọc; không tạo nhánh/backup hoặc thay dữ liệu nguồn khi không có yêu cầu. Chỉ gửi câu có thông tin cá nhân tới API live khi có phép tương ứng.
- Trong file description cùng tên, ghi theo thời gian: bước đã làm, cách làm, file đã sửa, lệnh test, kết quả thực tế, lỗi còn lại và bước tiếp theo. Cập nhật WORK_STATUS.md ngay sau phần quan trọng.
- Hoàn thành phần này thì báo kết quả và dừng để người dùng xem trước khi chuyển phần tiếp theo.

## Nội dung cần làm

- Phân biệt purchase_budget với monthly_income và các khoản trả góp; số âm hoặc không rõ vai trò cần hỏi lại.
- Nếu người dùng muốn gợi ý nhưng chưa có ngân sách mua xe tối đa, hỏi ngân sách trước khi liệt kê xe. Khi người dùng nói rõ muốn trả góp, chuyển phần 11.
- Dùng giá mua gồm pin trong Data v4 để lọc xe có giá không vượt số tiền; không đề xuất xe quá ngân sách.
- Khi chỉ có ngân sách, mô tả là lựa chọn theo giá, chưa khẳng định phù hợp quãng đường hoặc nhu cầu khác. Không lưu từng kết quả vào FAQ.

## Luồng của phần này

Ý định gợi ý xe + ngân sách mua xe tối đa hợp lệ → lọc Data v4 → EvidenceBundle → trả lựa chọn theo giá; thiếu ngân sách → hỏi. Không cần người dùng nói rõ “trả thẳng” nếu họ đã cho ngân sách mua xe.

## Ví dụ mục tiêu (chưa phải kết quả chạy)

- “Gợi ý xe” → hỏi mức ngân sách, không tự liệt kê ba xe rẻ nhất.
- “Ngân sách 15 triệu” và “ngân sách 20 triệu” dùng cùng phép lọc với hai tham số khác nhau; không tạo hai FAQ.

## Kiểm chứng khi triển khai

- Test không ngân sách, ngân sách 0/âm/mơ hồ, không có xe trong mức và xe có giá đúng/vượt mức.
- Kiểm lương 8 triệu/tháng không kích hoạt bộ lọc ngân sách 8 triệu.

**Hoàn thành khi:** Không có gợi ý vượt ngân sách, và không có câu trả lời FAQ cố định cho bài toán tham số.
