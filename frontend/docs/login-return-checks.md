# Kiểm tra quay lại trang sau đăng nhập

TECH-009, ngày 2026-10-17. Thay đổi frontend, không cần migration DB.

## Hành vi

- Khách mở thẳng `/login`: thành công về `/`.
- Link đăng nhập/đăng ký từ trang công khai mang `returnTo` nội bộ; giữ query của trang xe, trả góp, lịch sử. Guard các trang cần đăng nhập cũng mang đích quay lại.
- Đăng ký thành công chuyển về login với cùng đích, không tự đăng nhập.
- Đích ngoài website, đường dẫn API/auth, đích khác quyền hoặc tham số lặp không hợp lệ đều về trang mặc định đúng role.
- Nhân viên/admin vẫn vào khu vực làm việc; tài khoản bắt buộc đổi mật khẩu ưu tiên trang account.
- Form liên hệ/đặt cọc/trả góp lưu bản nháp khi chọn đăng nhập/đăng ký trong form hoặc header. Bản nháp ở sessionStorage của tab, tối đa 30 phút khi đọc, được nhận cho tài khoản đăng nhập và dùng một lần. Không lưu password/consent, không đưa PII vào URL, không tự gửi lead. Trả góp tính lại kết quả từ API đọc với đầu vào đã lưu.
- Guest transcript được nhận cho khách đăng nhập trong cùng tab; guest proof giữ để backend kiểm quyền. Không chuyển transcript từ tài khoản khác. Ngoài bản nháp nói trên, đổi tài khoản vẫn bỏ dữ liệu UI theo role guard.

## Kiểm tra local

Tại frontend:

```powershell
node --test tests/*.test.cjs
node node_modules/typescript/bin/tsc --noEmit
node node_modules/next/dist/bin/next build
```

Đã kiểm: 61 tests, typecheck và build 24 routes đạt. Browser production chạy riêng cổng 3021, toàn bộ API được fixture, không ghi DB hay gọi AI thật: 8 tình huống đạt (home, header return, protected history query, register return, external redirect, deposit draft, installment header draft/recalculation, staff password gate).

## Thử trên giao diện sau cập nhật frontend

1. Đăng xuất khách, mở thẳng `/login`, đăng nhập: về trang chủ.
2. Đăng xuất, mở `/vehicles` hoặc `/terms`, bấm Đăng nhập ở header: đăng nhập xong quay lại đúng trang.
3. Chưa đăng nhập, mở `/history?tab=feedback`: được yêu cầu đăng nhập, sau đó quay lại URL lịch sử có query.
4. Điền form `/deposit?kind=deposit`, bấm đăng nhập; quay lại kiểm tra mẫu xe/điểm bán/họ tên/điện thoại/số tiền được giữ, ô consent chưa được chọn. Không có hồ sơ mới nếu chưa tự gửi.
5. Nhập và tính thử trả góp, bấm đăng nhập ở header: quay lại có dữ liệu đã điền và kết quả tính lại; không tự gửi hồ sơ.
6. Từ trang bất kỳ chọn đăng ký rồi chuyển sang đăng nhập: đích returnTo vẫn giữ. Nếu tạo tài khoản QA mới, dùng dữ liệu QA riêng.
7. Thử `/login?returnTo=https%3A%2F%2Fexample.com`: đăng nhập chỉ về trang chủ, không ra website khác.
8. Với nhân viên/admin kiểm tài khoản thông thường vào khu vực tương ứng, tài khoản phải đổi mật khẩu vào trang account trước.

Nếu trình duyệt chặn sessionStorage, form sẽ dừng điều hướng và báo không lưu được bản nháp; có thể cho phép bộ nhớ hoặc mở đăng nhập ở tab khác để không rời form hiện tại. Không dùng thông tin khách thật để thử tạo/gửi hồ sơ.

Chưa push hoặc triển khai EC2. Sau khi đưa code lên server cần build/restart frontend theo cấu hình đang vận hành; backend không cần đổi cho TECH-009. Giữ nguyên cấu hình/runtime AI và các thay đổi bảo mật hiện có.
