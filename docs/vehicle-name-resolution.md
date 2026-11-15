# Nhận diện tên xe thống nhất — BUG-02

Từ 19/10/2026, `app/vehicle_names.py` cung cấp bộ nhận diện chung cho cả
`app/tools/catalog.py` và `app/repositories/catalog.py`. Luồng tra giá/thông số,
xem xe, so sánh, chuẩn bị hồ sơ và các công cụ tính toán dùng hai nhánh này
đều nhận cùng quy tắc. Bỏ xử lý tiền tố riêng ở tra thông số và chuẩn bị hồ sơ;
bỏ cơ chế gợi ý gần đúng trùng lặp ở công cụ read-only.

## Quy tắc

- Chuẩn hóa Unicode, chữ hoa/thường, dấu tiếng Việt và khoảng trắng.
- Tên mẫu có thể có hoặc không có tiền tố `VinFast`; không xóa phần tên phiên bản.
- Thứ tự ưu tiên: mã xe chính xác → tên chính thức chính xác → alias chính xác
  → tên chính thức chứa chuỗi truy vấn duy nhất → gợi ý gần đúng để khách xác nhận.
- Khi nhiều mẫu cùng khớp, trả danh sách để hỏi lại. Không tự chọn kết quả đầu.
- Gần đúng, kể cả chỉ có một gợi ý, vẫn yêu cầu xác nhận. Không dùng gợi ý làm xe
  đã chọn, tính tiền hoặc chuẩn bị hồ sơ. Trạng thái công cụ là `ambiguous`, không
  phủ nhận xe tồn tại. Không có ứng viên mới trả `not_found`.
- Tên chính thức và mã xe thắng alias trùng với chúng. Alias trùng ở nhiều mẫu
  yêu cầu khách xác nhận. Truy vấn rỗng/chỉ có thương hiệu không chọn xe.

Tên và mã lấy từ danh mục; không có bảng ngoại lệ theo Amio/Kyo/Evo.
Alias tùy chọn là mảng chuỗi `aliases` trong từng bản ghi xe. Chưa thêm tên gọi
khác giả định vào dữ liệu thật. Khi có tên gọi khác đã được xác nhận, cập nhật
dữ liệu thay vì thêm nhánh xử lý. Typed repository đọc alias từ các trường giữ
nguồn gốc dữ liệu, không thay đổi hợp đồng VehicleRecord.

Thay đổi này không tự quyết định loại sản phẩm được phép tư vấn và không bảo đảm
mô hình hiểu mọi câu tự nhiên/typo. Phạm vi vẫn được kiểm tra riêng. Giá và nguồn
giữ cách lấy dữ liệu hiện có; không lấy giá từ alias hoặc phép so gần đúng.

## Kiểm tra

`python -m pytest tests/test_vehicle_name_resolution.py tests/test_catalog_repository.py tests/test_read_only_tools.py tests/test_native_tool_calling.py tests/test_native_faq.py tests/test_native_scope.py tests/test_vehicle_fact_answers.py tests/test_native_finance_flow.py tests/test_web_finance_recovery.py tests/test_advisor_vehicle_cards.py tests/test_calculation_tools.py tests/test_finance_completion.py -q`

Kết quả: 263/263 đạt, không gọi AI bên ngoài. Có một cảnh báo sẵn về tên hằng HTTP
422 của Starlette. Kiểm tra gồm 19 mẫu thật, thêm xe/alias từ dữ liệu mẫu, trùng
alias, tên chính thức trùng alias, typo chỉ có một gợi ý, so sánh và giữ các kiểm
tra giá, cấu hình, tính toán, quy trình xác nhận hồ sơ, thẻ xe hiện có.

Bốn lượt gọi AI thật với hội thoại tổng hợp trong bộ nhớ đều nhận đúng mẫu:
giá VinFast Amio, giá Amio, giá VINFAST Amio S2 có dư khoảng trắng và giá VinFast
Kyo. FAQ tắt trong tiến trình kiểm tra; không ghi hội thoại hoặc hồ sơ vào DB.
Kết quả tại `reports/vehicle-name-resolution-2026-10-19.json`.
Backend local đã khởi động lại; `/health` trả `ok`. Chưa triển khai lên EC2.
