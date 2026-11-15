# Liệt kê đầy đủ mẫu trong một nhóm xe

Ngày 19/10/2026: câu hỏi “Evo có những dòng nào” từng đi qua tư vấn nhiều bước,
có thể sử dụng danh sách đại diện của tổng quan và chỉ đọc chi tiết vài mẫu.
Dữ liệu thật có Evo Lite Neo với giá 14.400.000 đồng và tầm chạy công bố 78 km;
không thể giải thích việc chưa tra mẫu này như thiếu dữ liệu.

## Thay đổi

- Bộ hiểu câu hỏi trích `group_request` cho yêu cầu liệt kê mẫu/phiên bản của một
  nhóm; các câu hỏi giá một mẫu vẫn dùng nhánh thông tin một mẫu.
- Công cụ read-only `list_vehicle_models` lấy mọi mẫu active có tên bằng hoặc bắt
  đầu bằng tên nhóm và dấu cách. Nhận tiền tố VinFast/hoa thường/khoảng trắng theo
  bộ chuẩn hóa chung. `group=null` lấy toàn bộ mẫu; tên nhóm chưa rõ yêu cầu hỏi lại.
- Không có danh sách Evo cố định; nhóm và các mẫu lấy từ danh mục. Tên nhóm là
  cách nhóm theo tiền tố tên, không khẳng định quan hệ dòng xe chính thức của hãng.
- Một lần thực thi công cụ đọc thông tin của tất cả mẫu, dùng bộ tra thông số và
  cấu hình hiện có. Server dựng lời đáp, kiểm tra nguồn/số liệu và hiển thị các thẻ
  khớp danh sách; không cần AI viết lại hoặc gọi tra từng xe qua nhiều vòng.
- Thiếu thông số ở cấu hình đang xét thì nêu rõ theo từng mẫu, không lấy thông số
  cấu hình khác. Ví dụ Evo Lite/Evo Grand Premia chưa có tầm chạy xác minh cho
  cấu hình một pin trong nhánh tra thông số, dù dữ liệu có tầm chạy cấu hình khác.
- Lỗi đọc cả lượt có thể thử lại một lần trong giới hạn hiện có; vẫn lỗi thì báo
  kỹ thuật, không trả danh sách một phần như kết quả hoàn chỉnh. Giữ giới hạn
  thời gian, bước công cụ và kích thước đầu ra; không cắt âm thầm danh sách.
- Sau khi liệt kê nhóm, ghi nhớ các mẫu đã hiển thị và xóa ngữ cảnh cấu hình của
  mẫu đơn cũ. Giữ bản nháp hồ sơ; thao tác này không tạo yêu cầu tài chính.
- Tổng quan cũ được đánh dấu là phân khúc đại diện; thêm danh sách mẫu và nhóm đầy
  đủ lấy từ dữ liệu. Prompt chỉ dẫn không dùng phân khúc đại diện làm toàn bộ nhóm.

## Kiểm tra

348/348 kiểm tra offline liên quan đạt, không gọi nhà cung cấp AI. Bao gồm tất cả
nhóm hiện có, tiền tố nhóm con, toàn bộ 19 mẫu trong một lượt, mẫu/nhóm mới từ dữ
liệu thử, loại trừ mẫu inactive và tên chỉ trùng đầu chữ, thiếu thông số, lỗi đọc,
nguồn/thẻ, giữ bản nháp, phạm vi sản phẩm và các kiểm tra hồi quy hiện có.
Một cảnh báo sẵn về tên hằng HTTP 422 của Starlette, không làm kiểm tra thất bại.

Sáu lượt AI thật bằng hội thoại tổng hợp trong bộ nhớ đạt: hai lần nguyên câu
“evo có những dòng nào”, một biến thể hỏi nhóm Evo, nhóm Feliz, Amio và nhóm con
Evo Grand. Cả ba lượt Evo trả đủ bảy mẫu, có giá/tầm chạy Evo Lite Neo; mỗi lượt
chỉ một lần gọi mô hình và một bước đọc. Báo cáo:
`reports/vehicle-groups-2026-10-19.json`. Không ghi hội thoại/hồ sơ vào DB.

Kết quả AI thật được phát lại vào giao diện Chromium với context mới ở kích thước
desktop và mobile; cả hai xác nhận bảy thẻ và thông tin Neo. Ảnh tại
`reports/advisor-groups/desktop.png`, `reports/advisor-groups/mobile.png`.

Backend local đã khởi động lại; `/health` trả `ok`. Chưa triển khai lên EC2.
