# CAPTCHA đăng nhập — tích hợp sẵn, chờ cấu hình thật

Trạng thái ngày 19/10/2026: đã tích hợp và kiểm tra bằng dữ liệu/nhà cung cấp giả
lập. Người dùng xác nhận chưa có cấu hình Cloudflare Turnstile. Vì vậy
`LOGIN_CAPTCHA_ENABLED` mặc định **false**; chưa kích hoạt CAPTCHA cho người dùng
thật, chưa tuyên bố bảo vệ production. Giới hạn IP và khóa tài khoản vẫn hoạt động.

## Hành vi khi bật

- Dùng chung customer/staff/admin. Đăng nhập bình thường không tải widget.
- Khi tài khoản đã sai ba lần trong cửa sổ 15 phút, hoặc IP gửi trên ba yêu cầu
  đăng nhập trong 60 giây, backend yêu cầu CAPTCHA trước khi thử mật khẩu tiếp.
  Đếm IP gồm cả yêu cầu thành công và không thành công; cả email chưa tồn tại
  cũng được bảo vệ theo IP. Bộ đếm IP hiện có nằm trong bộ nhớ từng tiến trình;
  bộ đếm tài khoản vẫn lưu DB dùng chung như cơ chế khóa trước đó.
- HTTP 403 `captcha_required` mang site key công khai, action và cData là HMAC
  ràng buộc email chuẩn hóa/cổng đăng nhập. Email/mật khẩu không gửi cho Cloudflare
  từ backend; Siteverify chỉ nhận secret và proof. Script/widget phía client vẫn
  là dịch vụ bên thứ ba, chịu chính sách xử lý dữ liệu của Cloudflare.
- Backend gọi Siteverify HTTPS cố định với timeout tối đa 5 giây, không đi theo
  redirect; chỉ chấp nhận success=true, đúng hostname/action/cData và timestamp
  có múi giờ, không cũ hơn 300 giây (cho phép lệch tương lai tối đa 60 giây).
- Mỗi yêu cầu cần xác minh gọi Siteverify mới, không cache kết quả thành công.
  Cloudflare kiểm tính một lần của token. Mã thiếu/giả/hết hạn/đã dùng/sai ràng
  buộc không được thử mật khẩu. Lỗi mạng/dịch vụ/cấu hình trả 503, không bỏ qua.
- Khi đang khóa tài khoản, trả khóa trước CAPTCHA. Giữ sai năm lần → khóa mười
  phút, đúng mật khẩu cũng phải chờ; CAPTCHA không bỏ qua khóa hoặc giới hạn IP.
- UI chỉ cho gửi khi đã có proof; không tự gửi mật khẩu sau xác minh. Proof chỉ
  ở bộ nhớ và bị làm mới mỗi lần thử. Đổi email xóa proof; hết hạn/lỗi khóa nút.
  Khóa tài khoản ẩn widget và hiện đếm ngược. Giữ các luồng đăng ký/returnTo/phân quyền.

## Kích hoạt thật (cần tài khoản Cloudflare của chủ website)

1. Trong Cloudflare Dashboard → Turnstile, tạo widget cho website, chọn Managed.
   Thêm đúng hostname frontend thực tế; không nhập giao thức/đường dẫn/port.
2. Đặt các biến sau trong cấu hình **backend**; secret không đặt ở frontend,
   repository, ảnh chụp hoặc chat:

```dotenv
TURNSTILE_SITE_KEY=<site key công khai>
TURNSTILE_SECRET_KEY=<secret key riêng>
TURNSTILE_ALLOWED_HOSTNAMES=["ten-mien-website-thuc-te"]
LOGIN_CAPTCHA_ENABLED=true
```

3. Nếu cần kiểm localhost, tạo widget/cấu hình phát triển riêng; tránh thêm localhost
   vào widget production. APP_ENV=production từ chối các khóa thử phổ biến của
   Cloudflare. Không bật cờ trước khi có đủ khóa và hostname: lượt có rủi ro sẽ
   bị chặn an toàn vì cấu hình thiếu.
4. Khi dùng Docker Compose `env_file`, thay đổi `.env` cần **tạo lại container
   backend** để nạp biến mới (`docker compose up -d --no-deps --force-recreate backend`),
   không chỉ restart. Khóa site được trả qua metadata công khai khi cần nên không
   phải đóng gói khóa vào frontend.
5. Kiểm thực tế với một tài khoản thử riêng: ba lần sai → yêu cầu CAPTCHA; thiếu
   proof không được thử mật khẩu; proof hợp lệ + đúng mật khẩu đăng nhập; proof
   hợp lệ + sai lần thứ năm vẫn khóa; đổi tài khoản/cổng cần xác minh mới.
   Không dùng tài khoản đang làm việc để thử khóa.

## Kiểm chứng đã thực hiện

- 26 CAPTCHA tests đạt: ba vai trò, ngưỡng, mã giả/hết hạn/đã dùng, hostname/action/
  email/cổng, dịch vụ lỗi, thiếu cấu hình và khóa thử production; HTTP dùng mock,
  DB SQLite riêng. 29 kiểm tra auth/lockout/cổng đăng nhập liên quan đạt trước đó.
- 81 Node tests đạt; typecheck và production build 24 routes đạt.
- Chromium, context mới cho customer/staff/admin × desktop/mobile: widget chỉ tải
  khi cần, không tự submit, hết hạn khóa nút, mỗi lần thử cần proof mới, account
  lock thắng CAPTCHA và đổi email xóa proof. Tất cả API/script Cloudflare bị
  intercept, không thử tài khoản thật hoặc xác minh CAPTCHA thật.
- Ảnh fixture ghi rõ “kiểm thử”: `frontend/reports/login-captcha-*.png`.

Tài liệu đối chiếu:
- https://developers.cloudflare.com/turnstile/get-started/server-side-validation/
- https://developers.cloudflare.com/turnstile/get-started/client-side-rendering/widget-configurations/
- https://developers.cloudflare.com/turnstile/troubleshooting/testing/
- https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html

CAPTCHA bổ sung một lớp làm chậm tự động hóa; không bảo đảm chặn mọi bot và không
thay thế mật khẩu mạnh, khóa tài khoản hoặc các cơ chế xác thực khác.
