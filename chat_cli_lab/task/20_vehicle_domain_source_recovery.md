# Task 20 — Tra dữ liệu cho câu hỏi về xe

1. `logic.py`: bảo vệ câu có dấu hiệu xe khỏi Jev `out_of_scope` sai; thêm nhánh code rà tính năng trước AI khi không có fact; trả thiếu dữ liệu đúng câu hỏi.
2. `source_context.py`: thu gọn nguồn đầu tiên theo xe/field/intent, giữ index mở có mục tiêu; lọc read ID sai thay vì vứt toàn kế hoạch.
3. `source_answers.py`: thêm fact tính năng đã xác minh vào pool sau các variant để giữ ID cũ, rà coverage, và hỗ trợ code lấy đúng fact một mẫu khi AI chọn sai nguồn. Nguồn đã chọn sai là chẩn đoán truy xuất, không phải chứng cứ câu hỏi ngoài phạm vi.
4. `jev_faq_lab_server.py`: giữ trace số record, ký tự, stop reason để người dùng xem.
5. Ghi kết quả kiểm thực tế trong `description/20_vehicle_domain_source_recovery.md` và `WORK_STATUS.md`.

## Kiểm

- Câu hoàn toàn ngoài xe → từ chối, không gửi catalog cho Writer.
- Câu “Xe nào có ABS?” và câu ABS kèm giá → rà Data v4 và nói chưa xác nhận ABS, không liệt kê xe đáp ứng.
- Câu có fact đúng xe/field vẫn có đường AI chọn nguồn và Writer.
- Read ID lạ không mở; ID hợp lệ vẫn mở. Preview không thành chứng cứ.
- So số record/ký tự và lượt gọi trên cùng câu trước/sau; tách lỗi provider khỏi logic.
