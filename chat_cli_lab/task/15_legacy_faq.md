# 15 — Kiểm kê FAQ cũ và chuyển đổi an toàn

**Trạng thái:** Hoàn thành phần15 ngày 2026-10-11; test riêng9/9 OK. Kiểm kê thật10/10 mục legacy bị chặn, DB không đổi; không tự migrate.
**Nguồn:** [PLAN_FAQ_GATE_AI.md](../PLAN_FAQ_GATE_AI.md) (Task 9), [report_faq.md](../report_faq.md).
**Phụ thuộc:** 01_data_contract, 14_faq_storage.

**Nút flowchart:** C → D và M → N với FAQ cũ.
**File dự kiến khi triển khai:** storage.py, công cụ chuyển schema nếu cần, test migration và bản xem FAQ. Đối chiếu code thực tế trước khi sửa.

## Quy trình thực hiện và ghi log

- Trước khi làm: đọc WORK_STATUS.md, kiểm code hiện tại và xác định test liên quan; chỉ thực hiện phần này trong lượt.
- Giữ Data v4 chỉ đọc; không tạo nhánh/backup hoặc thay dữ liệu nguồn khi không có yêu cầu. Chỉ gửi câu có thông tin cá nhân tới API live khi có phép tương ứng.
- Trong file description cùng tên, ghi theo thời gian: bước đã làm, cách làm, file đã sửa, lệnh test, kết quả thực tế, lỗi còn lại và bước tiếp theo. Cập nhật WORK_STATUS.md ngay sau phần quan trọng.
- Hoàn thành phần này thì báo kết quả và dừng để người dùng xem trước khi chuyển phần tiếp theo.

## Nội dung cần làm

- Đọc FAQ hiện có ở chế độ chỉ đọc, nhận diện câu chuẩn chứa hồ sơ hoặc thiếu metadata điều kiện/nguồn.
- Mục cũ chưa xác minh an toàn bị loại khỏi FAQ hit; không xóa hay sửa im lặng dữ liệu người dùng.
- Nếu chuyển schema, ghi rõ ánh xạ trường, version và cách kiểm từng mục; giữ khả năng xem bản gốc trên đĩa.
- Kiểm file Markdown xem FAQ không tạo ấn tượng mục cũ chưa hợp lệ là đáp án đang được dùng.

## Luồng của phần này

FAQ cũ → kiểm privacy/điều kiện/nguồn → đủ điều kiện: chuyển có kiểm; không đủ: giữ để xem, không hit.

## Ví dụ mục tiêu (chưa phải kết quả chạy)

- Câu chuẩn có “Tôi là sinh viên” không thành câu hỏi công khai của người dùng khác.
- Mục giá xe thiếu thông tin gồm/chưa gồm pin không được hit cho câu hỏi phân biệt hai điều kiện này.

## Kiểm chứng khi triển khai

- Test DB cũ mở được, mục không an toàn không hit và không mất bản ghi.
- Kiểm số mục trước/sau, trạng thái từng mục và nội dung faq_view.md trên DB thử, không thao tác phá hủy DB mặc định.

**Hoàn thành khi:** FAQ cũ không bị dùng sai và vẫn có thể kiểm toán khi cần.
