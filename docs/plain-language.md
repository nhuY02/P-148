# Câu chữ dễ hiểu — UX-018

Đã áp dụng local ngày 2026-10-19 theo yêu cầu người dùng. Đây là thay đổi cách trình bày, không đổi tên hàm, trường dữ liệu, mã vai trò/trạng thái, điều kiện đăng nhập hay công thức tính.

Ví dụ:
- catalog → danh mục xe hoặc thông tin xe đã xác minh.
- giá catalog → giá tham khảo trong danh mục xe, giữ lời nhắc cần cửa hàng xác nhận giá thực tế.
- snapshot → thông tin đã xác minh vào ngày…
- token/Bearer → hướng dẫn đăng nhập lại hoặc tải lại cuộc trò chuyện theo tình huống.
- LLM/Jev/rule/template… trong tiến trình → đang tìm hiểu yêu cầu, tra cứu thông tin, kiểm tra hoặc soạn câu trả lời.
- SCHOOL_URBAN, one_battery/two_batteries → nhãn nhóm xe bằng tiếng Việt, 1 pin/2 pin.
- electricity_price_vnd_per_kwh và các tên trường giả định → Giá điện/sạc, Giá xăng, Tiêu hao xăng, Điện tiêu thụ ước tính; nguồn nhập tay/giả định được diễn giải rõ.
- Mã nguồn trích dẫn không dùng làm tiêu đề dự phòng. Tên nguồn đọc được, đường dẫn tới tài liệu và ngày xác minh vẫn giữ.

Đã rà câu trả lời có sẵn (thông số, câu hỏi thường gặp, chi phí, cọc/trả góp), thông báo API/phiên, các bước tư vấn cũ và mới; thêm quy tắc tiếng Việt thông dụng vào hướng dẫn sinh câu trả lời. Giữ các thông số xe có ích như km, kWh, km/h và khả năng hỏi giải thích thêm. Câu trả lời do AI sinh vẫn cần tiếp tục theo dõi trong sử dụng thực tế.

Frontend không hiện chẩn đoán kỹ thuật từ lỗi máy chủ; lỗi đăng nhập/đầu vào có nội dung hướng dẫn nghiệp vụ rõ vẫn được giữ, bao gồm thời gian chờ khóa tài khoản. Mã HTTP và metadata khóa tài khoản vẫn xử lý như trước. Nhật ký quản trị hiển thị nhãn thao tác/vai trò/trạng thái tiếng Việt, mã đối tượng giữ để đối chiếu hồ sơ.

Kiểm chứng:
- 72 Node tests đạt; typecheck và production build 24 routes đạt.
- Bộ kiểm tra 276 backend tests về sự thật xe/FAQ/thời gian/chi phí/yêu cầu tài chính/phiên/bảo vệ HTTP đạt (external_provider_attempts=0).
- Sau vòng chỉnh câu giải thích mức tiêu thụ điện và nhãn số pin: các kiểm tra thông số/chi phí/năng lượng và workflow mở rộng có 80 đạt, 1 chưa đạt: tests/test_rule_workflow.py::test_unknown_money_is_not_passed_to_catalog_filter. Kỳ vọng mask không chứa ngân sách ở câu “Tôi muốn mua xe, tôi có 8 triệu”, thực tế mask=10. Đã nạp app/graph.py từ HEAD vào bộ nhớ và chạy lại cùng test: vẫn lỗi mask=10, không thay file workspace. Đây là vấn đề tồn tại trước thay đổi câu chữ; không sửa luồng hiểu ngân sách trong UX-018.
- Chromium context riêng desktop/mobile: nhãn mẫu xe/số pin, nguồn giả định và lời bot được dựng từ hàm tra cứu thông tin thật đều dễ đọc, không còn mã nội bộ trong các đoạn đã kiểm. Nguồn/giá/thông số giữ nguyên. Dùng GET để lấy danh mục; tính chi phí không ghi dữ liệu; chat bị intercept, không gọi mô hình hay tạo hồ sơ thật.
- Ảnh frontend/reports/plain-language-{cost,advisor}-{desktop,mobile}.png; script tmp/check_plain_language_ui.py.
- Backend local restart, health ok. Chưa cập nhật server EC2. Hội thoại cũ không bị sửa/xóa; kiểm bằng câu hỏi mới sau khi tải lại trang.
