# US-003 — nhận đề xuất mẫu/phiên bản

- **Mục tiêu:** khách nhận 1–3 lựa chọn từ nhu cầu đã khai.
- **Việc frontend:** hiển thị xe được chọn và lý do cụ thể theo mục đích, ngân sách, km/ngày, chỗ sạc.
- **Nghiệm thu:** chỉ xuất hiện khi profile đủ; không có mẫu phù hợp thì báo rõ; xe phải hợp mục đích, ngân sách và cự ly công bố; khi khó sạc ưu tiên quãng đường công bố cao hơn và nói rõ giới hạn; lý do không mâu thuẫn với dữ liệu xe.
- **Phụ thuộc:** US-001, US-002 và contract đề xuất.

- **Điều chỉnh 2026-10-19:** các thẻ xe trong cùng phản hồi chat cao bằng nhau, nút Xem chi tiết cùng hàng. Chiều cao tự giãn theo nội dung dài nhất, giữ đầy đủ nguồn và lý do gợi ý; không cố định chiều cao bằng pixel hoặc cắt chữ. Kiểm tra desktop và mobile.

- **Điều chỉnh 2026-10-16:** việc tool tra được một mẫu xe không đồng nghĩa cần hiện thẻ. Chỉ gợi ý/lựa chọn/xem mẫu/so sánh tổng thể mới có thẻ; lượt hỏi tiếp, trả góp và xác nhận hồ sơ ưu tiên văn bản. Backend quyết định hiển thị riêng với evidence; không dùng keyword ở frontend để đoán nhu cầu.
