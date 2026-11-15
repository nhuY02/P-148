# US-029 — hỏi đáp chính sách và pin có nguồn

- **Mục tiêu:** khách hiểu chính sách pin/bảo hành theo tài liệu chính thức còn hiệu lực.
- **Việc frontend:** hiển thị câu trả lời với tên tài liệu, ngày cập nhật và liên kết nguồn khi backend cung cấp dữ liệu đã xác minh. Không lấy dữ liệu demo Xe X hoặc suy đoán từ thông tin sản phẩm khác.
- **Fallback hiện tại:** thông báo chưa có tài liệu chính sách được xác minh và không kết luận điều kiện áp dụng.
- **Nghiệm thu:** câu hỏi chính sách không bị trả bằng thông tin generic về thông số; khi chưa có nguồn, UI nói rõ giới hạn; khi có nguồn, trích dẫn nằm cạnh câu trả lời và mở đúng tài liệu.
- **Phụ thuộc:** nhóm cần cung cấp nguồn chính thức, thời hạn hiệu lực, schema citation và endpoint/backend retrieval. Chưa thể nghiệm thu trả lời chính sách đầy đủ trước khi có các đầu vào này.
