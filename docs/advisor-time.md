# Ngày hiện tại, ngày nguồn và hiệu lực dữ liệu

Runtime native lấy thời gian từ đồng hồ server, quy đổi `Asia/Ho_Chi_Minh`.
Mỗi lượt có một snapshot dùng chung ở phân loại, sinh câu trả lời, tra công cụ
và kiểm tra chứng cứ; lượt tiếp theo lấy snapshot mới. Không ghi cứng ngày vào
prompt, không dùng lịch sử hội thoại làm đồng hồ hiện tại.

Câu chỉ hỏi hôm nay/hôm qua/ngày mai/giờ hiện tại được phân loại bằng schema,
sau đó server dựng câu trả lời (ngày, thứ, giờ Việt Nam). Không gọi mô hình thêm
để tính hoặc viết lại ngày. Câu hỏi sự kiện có nhắc ngày không tự được cho phép.
Không có bảng từ khóa câu hỏi; phạm vi tư vấn xe vẫn được giữ.

Tra cứu giá/thông số hỗ trợ thêm `verification_date` và `price_validity`.
Câu hỏi giá hôm nay, ngày xác minh kèm giá vẫn thuộc luồng tra cứu xe.
Nguồn không có ngày xác minh/thu thập thì nói chưa có dữ liệu, không lấy hôm nay
điền thay. `captured_at` được trình bày rõ là ngày thu thập/xác minh ghi trong
nguồn, không phải một lần xác minh trực tiếp vừa thực hiện.

Giá trả từ catalog (kể cả FAQ giá) có ngày nguồn, thời hạn được ghi và ngày đối
chiếu. Server phân biệt hết hạn, chưa đến ngày áp dụng, thời hạn không hợp lệ,
trong khoảng ngày công bố và chưa rõ. Chỉ có ngày bắt đầu, không có ngày kết
thúc không đủ để tự xác nhận giá hiện hành. Giá cửa hàng hôm nay chưa được
xác nhận thì luôn nói rõ; không gọi snapshot cũ là giá bán hiện tại.

Công cụ đọc gắn `temporal_validity` vào chứng cứ có `effective_from/effective_to`
hợp lệ, không thay đổi nguồn gốc. Ngày thu thập đứng riêng không chứng minh hiệu
lực. Tài liệu chỉ ghi thời hạn bằng văn bản hoặc thiếu mốc ngày vẫn cần xác minh;
không tự khẳng định chính sách/ưu đãi còn áp dụng.

Verifier chỉ cho phép những ngày/giờ đầy đủ khớp snapshot server, không miễn trừ
mọi số giống ngày hiện tại. Các ngày sai vẫn phải có chứng cứ khác hoặc bị chặn.
Nếu phản hồi phân loại sai schema, runtime thử lại có giới hạn, vẫn tính đủ số
lượt gọi và dùng chung quota/deadline; thất bại tiếp thì không tự đoán.

Kiểm tra ngoại tuyến: `python -m pytest tests/test_advisor_time.py -q`.
Kiểm tra phân loại với mô hình thật: `python scripts/check_advisor_scope.py --live --repeat 1`.
Lệnh live có chi phí API; không tạo hồ sơ hay tài khoản. Backend cần nạp lại mã.
