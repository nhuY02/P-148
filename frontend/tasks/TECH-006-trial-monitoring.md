# TECH-006 — Theo dõi dùng thử trong admin

## Phạm vi chốt từ yêu cầu 2026-10-16

**Điều chỉnh theo xác nhận của người dùng:** tài khoản khách mới đăng ký được tự động đưa vào Theo dõi dùng thử, đồng thời ghi nhật ký đăng ký cho admin, trong cùng transaction với tài khoản. Bỏ form nhập email thủ công; admin chỉ xem và tạm dừng/tiếp tục ghi nhận. Tài khoản nhân viên/admin không tự tham gia. Tài khoản cũ không tự được ghi danh hồi tố, các trạng thái tạm dừng hiện có được giữ.

## Hợp đồng

- Backend giữ danh sách thành viên, sự kiện cho phép và góp ý; chỉ admin xem tổng hợp, chi tiết và cập nhật trạng thái.
- Khách đăng nhập được thông báo đang tham gia, gửi đánh giá 1–5 tùy chọn/góp ý/báo lỗi. Không lưu nội dung chat, URL query, vị trí hoặc fingerprint vào sự kiện.
- Lượt mở trang khác kết quả thao tác; chuỗi sự kiện không được gọi là funnel bắt buộc. Quay lại được định nghĩa có hoạt động trên >=2 ngày UTC. Yêu cầu đã gửi đếm từ DB theo ngày ghi danh, không từ lượt bấm.
- Thời gian lọc 7/30/90 ngày gần nhất; danh sách phân trang, chi tiết hoạt động gần nhất có giới hạn rõ.
- Client tự báo sự kiện; không dùng để chứng minh kết quả nghiệp vụ. Chống ghi trùng theo user + event ID. Lỗi tracking không chặn chức năng chính.
- Kiểm RBAC, người không tham gia, dừng tham gia, schema, dedup, khoảng thời gian, dữ liệu tổng hợp, trạng thái phản hồi; typecheck/build và browser QA.

## Trạng thái

Đã tích hợp và kiểm chứng local. 68 backend tests và 44 frontend tests đạt; typecheck/build 24 routes đạt. Browser QA DB riêng kiểm ghi danh → góp ý 4/5 → mở catalog/tính chi phí → admin xem và xử lý; viewport thực tế 1051/369px không tràn ngang. Migration PostgreSQL local 0010, ba bảng trial tồn tại. Chưa triển khai EC2. Đã kiểm chứng điều chỉnh tự động ghi nhận khi đăng ký: 71 backend tests, 44 frontend tests, typecheck/build đạt; browser QA thấy khách mới và nhật ký đăng ký mà không gọi enroll.

Khi bắt đầu thử: UE đăng ký tài khoản khách thành công → tự xuất hiện trong Theo dõi dùng thử và Nhật ký admin → đăng nhập, sử dụng các chức năng và gửi góp ý qua thanh dùng thử. Ảnh QA reports/trial-monitor-preview.png đã cập nhật, không còn form email.


**2026-10-20 / TECH-006 — form góp ý rộng theo khung trang:** bỏ giới hạn 720px; form và ô nội dung dùng toàn bộ chiều rộng container, hai ô lựa chọn chia đều desktop và xếp dọc dưới 700px. Giữ hành vi gửi phản hồi.


**2026-10-20 / TECH-006 — căn đều điều khiển:** trạng thái phản hồi có cột rộng cố định trên desktop, nội dung dài tự xuống dòng; mobile xếp trạng thái dưới nội dung. Nút Xem hoạt động/Tạm dừng/Tiếp tục ghi nhận cùng chiều rộng, chiều cao và bố cục giữa các hàng; bảng nhỏ cuộn trong khung. Không đổi API hay xử lý trạng thái.
