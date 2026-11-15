# TECH-014 — Theo dõi AI bằng Langfuse


**2026-10-20 / TECH-014 — Theo dõi AI bằng Langfuse:** BE xuất quan sát lượt chat, gọi mô hình và công cụ; dữ liệu mặc định chỉ gồm thông tin vận hành, không gửi nội dung/định danh khách. Admin xem trạng thái cấu hình và tối đa 50 lượt gần đây trong 24 giờ, số liệu chỉ tính trên danh sách đang hiển thị; loading/empty/error và tải lại. Chưa có project/khóa: tích hợp trước, trạng thái chưa cấu hình; không giả lập số liệu thật.

Nghiệm thu: BE-only credentials; admin RBAC; tắt/mất dịch vụ theo dõi không làm hỏng chat; phân biệt chưa cấu hình, chưa có lượt và lỗi kết nối; token/chi phí thiếu hiển thị chưa có; kiểm tra SDK, API với fixture riêng, UI desktop/mobile. Không deploy production khi chưa có cấu hình.

Hoàn tất tích hợp local; 126 backend tests, 84 Node tests, typecheck/build và UI fixture desktop/mobile đạt. Backend local cổng 8001 health 200; chưa có project/khóa để xác minh dữ liệu thật. Hướng dẫn cấu hình: ../../docs/langfuse.md.


**2026-10-20 / TECH-014:** theo yêu cầu người dùng, không hiện dòng “Đã kết nối Langfuse.” khi kết nối thành công; giữ trạng thái thiếu cấu hình/lỗi và danh sách dữ liệu.


**2026-10-20 / TECH-014:** thu gọn các thẻ thống kê AI; ba ô đếm hẹp hơn ô thời gian/chi phí trên desktop. Nhãn chi phí ngắn, thông tin số lượt có chi phí chuyển xuống chú thích chung để giá trị các ô thẳng hàng; responsive tablet/mobile. Chỉ sửa local, không thao tác EC2.
