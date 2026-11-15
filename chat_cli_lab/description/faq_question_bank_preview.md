# Bộ câu hỏi FAQ để xem trước

## Phạm vi đã chốt

- Tạo bộ câu hỏi thôi, không viết đáp án và không tạo các mục FAQ có thể nạp vào runtime.
- Lưu thành JSON riêng để xem trước; không đụng `state/faq.json`.
- Bao gồm câu có thể tra catalog/policy/tool và câu chung cần đánh dấu thiếu nguồn.

## Nội dung

File `faq_question_bank_preview.json` chứa 300 câu, 25 chủ đề. Có 10 câu trên mỗi 19 mẫu trong Data v4, gồm giá, dữ liệu pin/tầm hoạt động/sạc/tốc độ/tính năng, bảo hành/thuê pin, và so sánh với mẫu khác. 110 câu còn lại phủ lọc/gợi ý, so sánh xe điện với xe xăng, công cụ chi phí/trả góp, quy trình mua, sạc/an toàn, đại lý/tồn kho/khuyến mãi, xã giao, ngữ cảnh hội thoại, quyền riêng tư và câu ngoài phạm vi.

Mỗi dòng có `id`, `topic`, `canonical_question`, `source_status`, `expected_route`. Các trạng thái `source_gap`, `source_gap_required`, `context`, `privacy`, `handoff`, `gasoline_data_gap` báo trường hợp cần kiểm nguồn, hỏi thêm, bàn giao hoặc nói rõ thiếu dữ liệu; chúng không khẳng định dự án hiện có chứng cứ.

## Kiểm tra

- Đọc `data_v4/structured/vehicles.json` chỉ để lấy danh sách model: 19 xe.
- Kiểm JSON parse được, đủ 300 mục, 300 câu không trùng chính xác, 25 chủ đề.
- Không gửi API live. Không sửa `state/faq.json`; đây là danh sách câu hỏi đánh giá, không phải FAQ runtime.

## Giới hạn

Các câu hỏi theo từng mẫu được sinh theo cấu trúc fact chung. Điều đó không có nghĩa mỗi model đều có đủ fact cho từng trường; khi chạy live, phải chấp nhận `no_evidence`/thiếu nguồn nếu Data v4 không có chứng cứ. Các câu tồn kho/đại lý/ưu đãi/thủ tục hiện hành đặc biệt cần nguồn bổ sung.
