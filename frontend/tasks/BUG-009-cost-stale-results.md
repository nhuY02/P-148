# BUG-009 — Kết quả chi phí đã cũ

- Trạng thái: hoàn tất và kiểm chứng local.
- Nguồn: A2/BUG-09 của report_team148.pdf, trang 9; người dùng yêu cầu sửa.
- Phạm vi: CostCalculator. Giữ công thức và ràng buộc hiện có.
- Nghiệm thu: tính hợp lệ rồi nhập -5 không còn kết quả cũ; mọi đầu vào thay đổi đều xóa kết quả và lỗi cũ; dữ liệu sai không gọi tính toán; kết quả/lỗi đến muộn của yêu cầu trước bị bỏ qua. Người dùng có thể tính lại theo thông tin mới khi yêu cầu cũ còn chờ; chỉ yêu cầu mới nhất được thay đổi trạng thái chờ/kết quả/lỗi. Rời trang không nhận kết quả chờ.
- Kiểm tra: kiểm thử component có phản hồi bất đồng bộ, typecheck; Chromium desktop/mobile bằng phản hồi API giả lập, không gọi AI/ghi dữ liệu thật.

## Hoàn tất local — 2026-10-19
- CostCalculator thêm phiên bản lần tính; mỗi thao tác đổi đầu vào và mỗi lần bấm tính đều làm kết quả trước hết hiệu lực. Tất cả 5 nhóm đầu vào xóa kết quả/lỗi cũ và mở lại nút để tính theo dữ liệu mới.
- Chỉ lần tính mới nhất được cập nhật kết quả, lỗi hoặc trạng thái chờ. Bỏ qua phản hồi đến muộn, kể cả khi đã nhập sai; rời trang làm yêu cầu chờ hết hiệu lực. Không đổi công thức hay giới hạn.
- 6 kiểm thử mới trên component thật với lời gọi giả lập có thể chủ động hoàn tất/từ chối: BUG-09, mọi trường nhập, lỗi kiểm tra mới không bị phản hồi cũ xóa, phản hồi cũ không kết thúc trạng thái chờ mới, lỗi cũ không xóa thành công mới, lỗi hiện tại và rời trang.
- Toàn bộ 78 Node tests và typecheck đạt. Chromium desktop 1366px/mobile 390px qua phản hồi API giả lập đạt: tính 30 km/ngày rồi -5, đổi mẫu/số pin/điều kiện sạc/số ngày/giá điện, chặn gọi khi sai; gửi hai lần và đảo thứ tự phản hồi để kiểm tra không hiển thị nhầm. Không tràn ngang.
- Ảnh reports/bug009-cost-{invalid,latest}-{desktop,mobile}.png; script tests/check-cost-stale-ui.py. Lấy danh sách cấu hình bằng GET, mọi yêu cầu tính trong browser bị intercept; không gọi AI/ghi DB thật.
- Frontend dev local tự nạp lại; chưa cập nhật EC2.

