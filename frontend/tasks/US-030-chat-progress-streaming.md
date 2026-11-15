# US-030 — hiển thị tiến trình xử lý chat qua SSE

- **Mục tiêu:** trong lúc chờ câu trả lời, người dùng thấy backend đang kiểm tra rule-based, gọi Jev phân loại, truy vấn công cụ hay gọi LLM; mỗi bước có thời gian hiển thị tối thiểu để đọc được.
- **Phạm vi:** thêm endpoint SSE cho chat, phát sự kiện tiến trình từ đúng các điểm thực thi của pipeline và cập nhật trạng thái trực tiếp trong bong bóng chat. Endpoint JSON hiện tại tiếp tục hoạt động cho client cũ.
- **Nhãn bắt buộc:** chỉ báo Jev/LLM khi bước đó thực sự bắt đầu; đánh dấu bỏ qua khi pipeline không gọi model; báo trạng thái làm rõ nếu intent chưa chắc chắn.
- **Nhịp hiển thị:** giao diện giữ nhãn “đang chạy” tối thiểu theo từng stage; không trì hoãn request/model ở backend.
- **Nghiệm thu:** stream vẫn trả conversation ID/session token và các trường kết quả như API JSON; lỗi xác thực/giới hạn được trả trước khi mở stream; lỗi trong pipeline trở thành event lỗi SSE; UI khóa gửi song song, cập nhật từng bước và thay trạng thái chờ bằng câu trả lời cuối.
- **Phụ thuộc:** chat API và `ChatService`; SSE qua `POST /api/v1/chat/stream`.
