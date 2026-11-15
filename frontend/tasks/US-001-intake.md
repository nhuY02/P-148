# US-001 — khai nhu cầu qua chat

- **Mục tiêu:** khách trả lời lần lượt mục đích, km/ngày, ngân sách và chỗ sạc trong một phiên hội thoại.
- **Việc frontend:** hiển thị tin nhắn, gợi ý trả lời và ô nhập; giữ bốn thông tin trong phiên; hỏi lại câu sai; cho bắt đầu lại.
- **Nghiệm thu:** không hỏi lại dữ liệu đã có; chưa đủ bốn thông tin thì chưa đề xuất; giá trị sai được hỏi lại ngay trong chat.
- **Phụ thuộc:** contract chat/state cần chốt trước khi nối backend.

## Cập nhật runtime 2026-10-01

Chat gửi conversation_id và secret phiên ẩn danh do server cấp, kèm Bearer token khi đăng nhập. Server là nguồn ngữ cảnh chính; history chỉ tương thích phiên mới. Xóa hội thoại bỏ cả ID và secret. Không lưu secret trong URL hoặc transcript. Câu hỏi trực tiếp không bị chặn bởi intake; ví dụ sơ bộ phải có nhãn. Kiểm tra: typecheck, build, API mock persistence/isolation.

## Bổ sung 2026-10-16 — tiếp tục cùng hội thoại sau hạn mức

Adapter hiển thị nguyên thông báo hạn mức và thời điểm dùng tiếp do backend cấp; giữ conversation_id, không tự reset/xóa transcript. Nút gợi ý “Nhờ nhân viên hỗ trợ” dùng send_message hiện có; backend yêu cầu xác nhận trước khi tạo yêu cầu. Hạn mức gắn với khách hàng và thời gian, không gắn với nút xóa hội thoại.

- **Điều chỉnh 2026-10-16:** cuộn tới đầu câu trả lời mới, không kéo tới cuối thẻ xe; các cập nhật tiến trình không liên tục kéo vùng đọc của khách.

- **Độ bền SSE 2026-10-16:** nhận terminal complete thì áp dụng ngay, không để lỗi EOF/phần luồng sau cùng làm mất câu trả lời. Đọc cả LF/CRLF qua chunk; mất kết nối trước complete có thông báo cụ thể và log loại lỗi không kèm nội dung riêng tư.
