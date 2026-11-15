# 20 — Câu hỏi về xe phải tra dữ liệu trước khi kết luận thiếu nguồn

## Hợp đồng

1. `out_of_scope` chỉ từ chối khi câu hỏi thật sự không có dấu hiệu hỏi xe. Nhãn Jev là gợi ý; tên mẫu, thuộc tính/tính năng xe hoặc từ “xe” trong câu hỏi chặn từ chối sớm.
2. Với tính năng có tên chuẩn trong Data v4, code đọc structured feature và tài liệu RAG còn hiệu lực trước khi gửi catalog cho AI. Fact structured có nguồn được chọn trực tiếp và đưa cho AI viết; nếu không tìm được fact hoặc đoạn nhắc tính năng theo các cách nói đã biết, trả lời đúng chủ đề rằng dữ liệu đã tra chưa xác nhận; không suy ra tính năng không tồn tại.
3. `read_ids` sai của AI không được biến câu hỏi về xe thành kết luận `none` ngay. Chỉ mở ID có thật và ghi ID bị loại trong trace; không biến preview hay ID đoán thành chứng cứ.
4. AI planner chỉ nhận catalog/tài liệu phù hợp phạm vi xe/thuộc tính ở lượt đầu và mục lục những nguồn còn có thể mở trong phạm vi câu hỏi. Tư vấn chung chỉ mở tên/giá/tốc độ, range ở mục lục nếu chưa cần. Code giữ toàn pool cục bộ để kiểm ID. ID variant cũ phải giữ ổn định cho FAQ đã lưu. Chỉ số record/ký tự/usage ở trace cho phép đo thay đổi; không hứa một mức chi phí chưa đo.
5. Nếu AI chọn sai nguồn, đó là lỗi truy xuất nguồn. Không dùng `irrelevant` của nguồn để từ chối câu hỏi về xe; tiếp tục xử lý bằng dữ liệu có kiểm chứng hoặc trả thiếu chứng cứ đúng chủ đề.

## Giới hạn

Chỉ tự trả thiếu chứng cứ cho tính năng đã nhận ra và đã rà structured/RAG theo alias hiện biết. Cách diễn đạt ngoài alias có thể cần AI tìm thêm. Không sửa Data v4 hoặc tự thêm fact. Câu ghép với giá không được liệt kê xe như đáp án có tính năng khi tính năng chưa xác nhận.
