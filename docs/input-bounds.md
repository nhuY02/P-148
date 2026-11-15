# Giới hạn đầu vào của công cụ và hồ sơ

Áp dụng local ngày 2026-10-19. Nguồn dùng chung: `app/input_limits.json`; backend đọc qua `app/input_validation.py`, frontend import qua `frontend/src/lib/input-bounds.ts`. Các mức trần là phạm vi công cụ hỗ trợ, không phải giá bán, mức tiêu hao chuẩn, chính sách VinFast hay điều kiện cho vay. Không lấy tầm hoạt động một lần sạc làm trần km/ngày.

| Trường | Giới hạn bắt buộc | Cảnh báo kiểm tra lại |
|---|---|---|
| Km/ngày | >0 đến 1.000 | >300: kiểm tra km/ngày hay km/tháng |
| Km/tháng trong công cụ AI | >0 đến 31.000 | Công cụ hội thoại còn đối chiếu số ngày khi quy đổi |
| Giá điện tự nhập | >0 đến 100.000 VND/kWh | >10.000 |
| Giá xăng tự nhập | >0 đến 1.000.000 VND/lít | >100.000 |
| Tiêu hao xăng tự nhập | >0 đến 100 lít/100km | >10 |
| Giá xe mô phỏng / ngân sách gợi ý | >0 đến 1 tỷ VND | Giá mô phỏng do khách cung cấp; gửi hồ sơ đối chiếu lại catalog |
| Thu nhập tháng tự khai | >0 đến 1.000 tỷ VND (trần kỹ thuật) | >100 triệu VND/tháng; không tự từ chối tín dụng |
| Tiền cọc | >0 và <= giá catalog | Chưa có giá thì yêu cầu nhân viên tư vấn |
| Trả trước khi gửi hồ sơ | >=0 và < giá catalog | Không dựa riêng vào giá xe tự sửa trên form |
| Kỳ hạn trả góp | Số nguyên 6–60 tháng | Thống nhất API lưu hồ sơ, máy tính và công cụ AI |
| Lãi suất mô phỏng | 0–40%/năm | APR dạng tỷ lệ trong công cụ cũ: 0–0,4 |
| So sánh qua API/tool | 2–10 mã/tên khác nhau | UI hiện giữ lựa chọn 2–3 xe theo bố cục có sẵn |

Các trường số từ API tính toán/gợi ý/hồ sơ từ chối số không hữu hạn; kiểu boolean/chuỗi số không thay cho số JSON trên các API này. Lỗi validation chỉ trả loc/msg/type, không echo Infinity/NaN khiến JSONResponse lỗi 500. Hàm tính độc lập vẫn có kiểm tra đầu vào để tránh bỏ qua schema. Tiền VND nhập dạng âm hoặc số mũ không bị đổi ngầm thành số dương; form sẽ yêu cầu nhập lại. Các giới hạn còn áp dụng cho liên kết điền sẵn form.

API hồ sơ chỉ nhận ba loại purchase_advice/deposit/installment. Với installment, phải có kỳ hạn hợp lệ; khoản góp tháng ước tính nếu gửi phải dương và không vượt giá catalog. Đây vẫn là đề xuất để nhân viên xem xét, không phải phê duyệt hay thu tiền. Trường monthly_income_vnd được kiểm tra riêng khi cung cấp; nội dung hội thoại tự do vẫn là thông tin khách tự khai.

Kiểm chứng:
- 139 tests về biên, API bypass, tính toán, hội thoại năng lượng, gửi hồ sơ và phân quyền trên database SQLite riêng đạt; 32 tests catalog/read-only/native runtime đạt. external_provider_attempts=0.
- 69 frontend Node tests đạt; typecheck và Next production build 24 routes đạt.
- Chromium context riêng desktop 1366px/mobile 390px: chặn km âm/0/99.999/vượt trần, ngày lẻ, giá điện quá lớn, tiền cọc vượt giá xe, giá mô phỏng vượt trần; cảnh báo km/giá điện/thu nhập cao, chấp nhận km thập phân hợp lệ; không gửi hồ sơ thật. Dữ liệu xe/profile lấy bằng GET, mọi API trong trình duyệt được intercept.
- Backend local đã restart, GET health ok. POST tính toán/gợi ý/so sánh với đầu vào sai trả 422; không gọi API ghi hồ sơ trên DB thật.
- Ảnh `frontend/reports/input-bounds-*.png`; script `tmp/check_input_bounds_ui.py`. Chưa deploy EC2.
