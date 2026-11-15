# TECH-012 — Ràng buộc đầu vào

- Trạng thái: hoàn tất và kiểm chứng local.
- Phạm vi: Chi phí, mô phỏng/gửi yêu cầu trả góp, đề xuất cọc, API gợi ý/so sánh, công cụ AI tương ứng.
- Nguồn chung: app/input_limits.json (ngưỡng hỗ trợ kỹ thuật, không phải chính sách VinFast/đơn vị cho vay).
- Nghiệm thu: FE/API/tool dùng cùng giới hạn; nhập sai báo lỗi, không đổi ngầm thành giá trị hợp lệ; cọc không vượt giá catalog, kỳ hạn 6–60; danh sách so sánh 2–10 mã duy nhất; dữ liệu cao có cảnh báo. Không ghi dữ liệu kiểm thử vào DB thật.
- Kiểm tra: kiểm thử biên và bỏ qua FE gọi API, kiểm thử xác thực/gửi hồ sơ trên DB tạm, typecheck/build và browser desktop/mobile.

## Hoàn tất local — 2026-10-19
- Nguồn giới hạn dùng chung app/input_limits.json; frontend áp dụng qua lib/input-bounds. Mốc km/ngày tối đa 1.000, cảnh báo >300; chi tiết ngưỡng và lý do tại docs/input-bounds.md ở gốc project.
- Đã tích hợp CostCalculator, DepositView, InstallmentView, finance-prefill, parser VND; BE kiểm API/schema, hàm tính và tool AI, đối chiếu cọc/trả trước với catalog; kỳ hạn 6–60; so sánh API/tool 2–10 mã khác nhau.
- Dữ liệu sai bị chặn, không tự kẹp về trần. Thu nhập cao hiển thị cảnh báo, chỉ dùng trần kỹ thuật để chặn dữ liệu cực lớn, không tự duyệt/từ chối tín dụng.
- 171 BE tests và 69 FE tests đạt; typecheck/build 24 routes đạt. Browser desktop/mobile kiểm lỗi/cảnh báo, km thập phân hợp lệ và không gửi hồ sơ khi sai. Ảnh reports/input-bounds-*.png. Không dùng tài khoản thật hoặc ghi DB thật.
- Backend local restart/health ok; API đầu vào sai trả 422. Chưa deploy EC2.
