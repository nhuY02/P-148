# Thẻ xe khớp câu trả lời tư vấn

Ngày 19/10/2026: kết quả công cụ là danh sách ứng viên dùng để tư vấn, không
đồng nghĩa mọi ứng viên phải xuất hiện thành thẻ. Runtime native và FAQ chỉ
giữ thẻ của những mẫu có tên trong câu trả lời cuối cùng, đồng thời vẫn yêu
cầu mẫu đó có dữ liệu tra cứu thành công và công cụ cho phép hiển thị thẻ.

Tên được đối chiếu với toàn bộ danh mục hiện có, hỗ trợ tên đầy đủ hoặc bỏ
tiền tố VinFast; ưu tiên khớp tên dài để không nhầm Amio S2 với Amio S/Amio.
Không cố định hai mẫu rẻ nhất trong logic. Nêu xe ngoài kết quả tra cứu không
tạo được thẻ mới. Câu hỏi làm rõ không nêu mẫu sẽ không đổ toàn bộ ứng viên.
Đây là đối chiếu tên được nêu, không suy luận thái độ khen/chê của từng câu.

Danh sách mẫu ghi nhớ cho các kết quả gợi ý được lọc cùng thẻ, để hỏi tiếp
không tự tham chiếu các ứng viên bị loại. Chứng cứ tra cứu vẫn được giữ;
đặc biệt kết luận giá thấp nhất cần đối chiếu với nhiều ứng viên. Các lượt
chỉ hỏi thông số, chi phí hoặc chuẩn bị hồ sơ vẫn giữ quy tắc ẩn thẻ hiện có.
Lịch sử cũ không được viết lại; áp dụng khi gửi câu hỏi mới.

Kiểm tra: 178/178 tests trong `test_advisor_vehicle_cards`,
`test_native_tool_calling`, `test_native_faq`, `test_vehicle_fact_answers`,
`test_native_finance_flow` đạt, không gọi nhà cung cấp AI trong tests offline.
Gồm trường hợp hai mẫu đồng hạng, chủ động yêu cầu năm mẫu, tìm kiếm tổng quát,
tên gần nhau, không tạo thẻ ngoài chứng cứ và giữ lượt hỏi thông số chỉ có chữ.

Một lượt AI thật với hội thoại tổng hợp trong bộ nhớ trả lời Amio và Amio S,
đúng hai thẻ, không ghi hội thoại/hồ sơ vào DB. Kết quả thật này được phát lại
vào UI bằng Chromium với context mới cho desktop và mobile, đều xác nhận đúng
hai thẻ. Ảnh tại `reports/advisor-card-alignment/desktop.png` và `mobile.png`.

Backend local đã khởi động lại; `/health` trả `ok`. Chưa triển khai lên EC2.
