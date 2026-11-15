# 22 — FAQ đã xác minh sau Jev

## Mục tiêu

Trang thử có đường Jev → FAQ → chọn nguồn/viết đáp án. Jev phân loại intent trước. FAQ chỉ trả đáp án đã xác minh, có thể dùng lại cho câu hỏi độc lập và cùng phạm vi; nếu không trúng thì đi tiếp đường dữ liệu hiện có.

## Điều kiện

- Jev không sẵn sàng, không đạt ngưỡng, intent `complaint` hoặc `out_of_scope`: không phát FAQ.
- Câu phụ thuộc phiên, đang chờ làm rõ hoặc có thông số cá nhân: không phát FAQ.
- FAQ schema 3 phải còn hợp lệ theo fingerprint, nguồn, điều kiện và nội dung đã lưu. `related_only` không được lưu hay phát lại như câu trả lời trực tiếp.
- Giữ nút bỏ FAQ và FAQ → Jev để so sánh; dữ liệu FAQ thật và Data v4 không đổi vì thử nghiệm.
- Trace cho biết Jev đã gọi, FAQ trúng/trượt hay bị bỏ qua; FAQ trượt vẫn đi tiếp tìm nguồn.

## Ngoài phạm vi

Không đổi 14 nhãn intent, cách Jev phân loại, nội dung Data v4, hoặc cố định câu hỏi/đáp án mẫu.
