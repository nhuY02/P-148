# Ổn định câu trả lời giá và thông số xe

Áp dụng cho runtime native. Cùng bước kiểm tra phạm vi, mô hình trích yêu cầu có
cấu trúc: mẫu xe, cấu hình, giá kèm/chưa kèm pin và nhóm thông tin cần hỏi.
Server gọi `get_vehicle_facts` và dựng câu trả lời từ catalog hiện tại, không gọi
mô hình thêm để viết lại dữ liệu. Không có bảng ánh xạ các câu hỏi nguyên văn.
FAQ đã được duyệt tiếp tục xử lý các câu khớp chính xác với chi phí mô hình bằng 0.

Các trường hỗ trợ: giá, tầm chạy, dung lượng/loại pin, thời gian sạc tiêu chuẩn,
tốc độ tối đa và màu. Pin/sạc trả chung bộ dung lượng, hóa học pin và thời gian
sạc tiêu chuẩn để không bỏ sót thông tin đã có giữa các lần hỏi nối tiếp.
Thứ tự các trường được chuẩn hóa tại server.

- Tên/cấu hình chưa rõ: hỏi lại. Không chọn kết quả fuzzy đầu tiên.
- Cấu hình pin phải tồn tại trong catalog. Không tự nhân dung lượng/tầm chạy.
- Giá mua kèm pin phải khớp số pin của offer; không tự cộng giá pin phụ.
- Thiếu dữ liệu một trường: nêu rõ giới hạn của trường đó, giữ các trường đã biết.
- Thời gian sạc được ghi là tiêu chuẩn theo catalog; không tự suy ra thời gian
  sạc của một cấu hình bằng phép nhân.
- Lỗi đọc hoặc timeout: thử lại tối đa một lần, trong cùng deadline/số bước tool.
  Lỗi vẫn còn được báo là lỗi kỹ thuật, không đổi thành thiếu dữ liệu sản phẩm.
- Ghi nhớ mẫu/cấu hình sau tra cứu; xóa cấu hình cũ khi kết quả mới đổi mẫu xe.
- Giữ quy trình xác nhận và bản nháp hồ sơ; tra cứu không tự tạo yêu cầu.

Các luồng tư vấn lựa chọn, chính sách, so sánh nhiều mẫu và nghiệp vụ tài chính
vẫn dùng quy trình công cụ hiện có. Thay đổi này không bảo đảm mọi câu hỏi AI
đều có kết quả tuyệt đối giống nhau.

## Kiểm tra

`python -m pytest tests/test_vehicle_fact_answers.py -q`

`python scripts/check_vehicle_fact_stability.py --live --repeat 10`

Lệnh live sử dụng thông tin kết nối mô hình đã cấu hình, phát sinh chi phí API;
dùng hội thoại tổng hợp trong bộ nhớ, không ghi DB, tạo tài khoản hoặc tạo hồ sơ.
Hiện có 12 tình huống gồm hỏi giá/tầm chạy Evo, cách hỏi khẩu ngữ, giá Amio,
hỏi tiếp pin/sạc Evo, cấu hình hai pin Kyo, viết thiếu dấu, tham chiếu ngắn,
đổi mẫu xe, đổi cấu hình và phục hồi lỗi kết nối/timeout chèn giả lập trước lần
gọi AI thật. Kiểm tra đúng số liệu, nguồn, số lượt mô hình và fingerprint câu
trả lời giữa các lần chạy, không chỉ kiểm tra phạm vi.

Kết quả local ngày 19/10/2026: 50/50 lượt live đạt (mỗi tình huống 10 lần), mỗi
tình huống có một câu trả lời nhất quán; 244 kiểm thử liên quan đạt. Đây là kết
quả trên bộ tình huống đã thử, không thay thế kiểm tra mọi khả năng hội thoại.

Sau khi bổ sung phục hồi lỗi tạm thời ngày 19/10/2026: 60/60 lượt live đạt
(12 tình huống, mỗi tình huống 5 lần), mỗi tình huống có đúng một fingerprint
câu trả lời. Kết quả lưu tại `reports/advisor-stability-2026-10-19.json`.
Bộ kiểm tra runtime/phạm vi/hạn mức/thông số/hồ sơ liên quan đạt 109/109,
không gọi nhà cung cấp AI trong kiểm tra offline. Chi tiết chính sách thử lại
và nhật ký chẩn đoán tại `docs/advisor-resilience.md`.
