# Kiểm tra bảo mật HTTP và thông báo sau triển khai

Ngày: 2026-10-17. Phạm vi QA A-05/A-06. Các thay đổi này không cần đổi schema hoặc nhập lại DB.

## Những gì đã sửa

- WebSocket không còn gửi JWT trong URL. FE gửi frame đầu `{ "type": "authenticate", "token": "..." }`; BE chỉ gửi dữ liệu sau khi kiểm token, tài khoản, quyền và hạn idle. Chờ xác thực tối đa 5 giây. Query string cũ bị từ chối. Origin của browser phải khớp CORS_ORIGINS; client không phải browser vẫn cần token.
- Khi APP_ENV=production, `/docs`, `/docs/`, `/docs/oauth2-redirect`, `/redoc`, `/openapi.json` trả 404; development vẫn dùng docs được.
- Header FE/BE: X-Content-Type-Options, X-Frame-Options, Referrer-Policy, Permissions-Policy, Content-Security-Policy; HSTS cho cấu hình production. FE bỏ X-Powered-By.
- Permissions-Policy giữ geolocation cùng origin để tìm cửa hàng. CSP hiện giới hạn base/object/frame/form; chưa phải strict script CSP chống mọi XSS. HSTS chỉ có hiệu lực với browser khi nhận qua HTTPS; không cấu hình preload/includeSubDomains.

## Kiểm tra tự động local

PowerShell tại E:\P-148, dùng DB kiểm thử in-memory và chặn gọi AI bên ngoài:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_production_security.py tests/test_idle_timeout.py tests/test_role_sessions.py tests/test_internal_profile.py tests/test_session_ownership.py tests/test_admin_create_accounts.py tests/test_trial_monitoring.py -q
cd frontend
node --test tests/*.test.cjs
node node_modules/typescript/bin/tsc --noEmit
node node_modules/next/dist/bin/next build
```

Kết quả đã kiểm: 84 backend tests, 49 frontend tests, typecheck và build 24 routes đạt; external_provider_attempts=0. HTTP smoke trên FE production cổng 3017 và BE production cổng 8017 với DB tạm: 6/6 đạt. Không dùng DB người dùng để kiểm thử.

## Triển khai EC2

Đưa các thay đổi code lên Git bằng quy trình hiện có. Kiểm tra danh sách staged trước commit; không đưa file `.env`, backup DB hoặc dữ liệu cá nhân vào Git. Workspace hiện có `local-db.dump` đã staged từ trước yêu cầu này; cần xử lý riêng trước khi commit toàn bộ. Không tự bỏ stage thay đổi của người dùng.

Trên EC2:

```bash
cd ~/app
git pull
nano .env
```

Giữ cấu hình AI, key và DB hiện tại; kiểm tra hai biến này (CORS_ORIGINS là danh sách origin chính xác, không dấu `/` cuối, không wildcard; nếu có origin hợp lệ khác thì giữ chúng):

```dotenv
APP_ENV=production
CORS_ORIGINS=https://47-131-66-107.sslip.io
```

Cần cập nhật cả BE và FE vì giao thức xác thực WebSocket đã thay đổi:

```bash
sudo docker compose up -d --build --force-recreate backend
```

Nếu frontend EC2 đang được vận hành như phiên trước, với source mới đã hiện ở `/app` trong container `xex-frontend`:

```bash
sudo docker exec xex-frontend sh -c 'cd /app && npm run build'
sudo docker restart xex-frontend
```

Không cần `npm install` cho thay đổi này vì không thêm dependency. Compose trong repo hiện chỉ khai báo BE/Postgres; cấu hình FE EC2 riêng chưa được truy cập để xác minh. Nếu FE được COPY vào image, phải build/recreate frontend bằng Compose/Dockerfile thực tế trên EC2 trước; chỉ chạy npm build trong container cũ sẽ không tự lấy source mới.

Sau đó Ctrl+Shift+R để trình duyệt tải FE mới. Tab cũ còn dùng URL có query sẽ bị BE từ chối.

## Kiểm tra HTTP trên EC2

Script chỉ đọc dữ liệu công khai, không đăng nhập hay tạo hồ sơ:

```bash
cd ~/app
python3 scripts/check_production_security.py --frontend-url https://47-131-66-107.sslip.io --backend-url http://127.0.0.1:8000
```

Nếu BACKEND_HOST_PORT khác 8000, thay bằng cổng thực tế. Mong đợi `0 failed checks`. Script kiểm FE trang chủ, BE health, docs/schema trả 404, API không có token trả 401 và các header bảo mật.

Kiểm riêng đường đi qua HTTPS/reverse proxy:

```bash
curl -sS -D - -o /dev/null https://47-131-66-107.sslip.io/
curl -sS -D - -o /dev/null https://47-131-66-107.sslip.io/api/v1/auth/me
curl -sS -o /dev/null -w '%{http_code}\n' https://47-131-66-107.sslip.io/docs
curl -sS -o /dev/null -w '%{http_code}\n' https://47-131-66-107.sslip.io/openapi.json
```

Trang chủ 200; auth/me không token 401; docs/schema 404. Headers có `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Content-Security-Policy`, `Permissions-Policy`, `Referrer-Policy`, `Strict-Transport-Security`. Tên header không phân biệt hoa/thường.

Nếu direct backend đạt nhưng URL công khai không đạt: kiểm tra nginx/proxy/CDN có chuyển sang đúng container, cache hoặc ẩn/ghi đè header không. Thay đổi local chưa sửa cấu hình nginx nằm ngoài repo.

## Kiểm tra WebSocket bằng trình duyệt

1. Đăng nhập khách trên HTTPS, mở F12 > Network > WS rồi tải lại trang.
2. Chọn request `/api/v1/notifications/ws`. Request URL phải là `wss://.../api/v1/notifications/ws`, không có `?token=`; handshake thành công thường là 101.
3. Trong Messages, frame đầu do client gửi có type `authenticate`; server trả type `connected`, sau đó có ping/pong. Token ở frame xác thực vẫn là bí mật: không chụp/chia sẻ phần giá trị này. WSS mã hóa đường truyền.
4. Kiểm thông báo thực tế với tài khoản/hồ sơ QA riêng: nhân viên cập nhật một yêu cầu của khách, khách nhận thông báo mà không tải lại trang. Không đổi hồ sơ khách thật chỉ để kiểm.
5. Đăng xuất: kết nối cũ phải đóng, không tiếp tục nhận thông báo. Kiểm idle tự động đã bao phủ việc ping không gia hạn phiên.
6. Mở `/stores`, thử cấp quyền vị trí: không bị Permissions-Policy mới chặn. Vị trí vẫn phụ thuộc quyền browser/OS và HTTPS.

Nếu WS nhận 403: kiểm Origin trong Request Headers và CORS_ORIGINS của container, FE có thật sự là bản mới và proxy có bật Upgrade WebSocket không. Nếu đã nhận close code 1008: token/phiên bị từ chối; đăng nhập lại để thử, không quay lại gửi JWT trong URL.

## Phạm vi đã kiểm và giới hạn

Đã kiểm offline quyền truy cập, timeout xác thực, frame sai, token hết hạn, logout/idle, push dữ liệu, docs và header thành công/lỗi; build FE và HTTP production local. Chưa triển khai hay xác minh trực tiếp cấu hình proxy/HTTPS EC2. HTTP không mã hóa không bảo vệ auth frame, nên production phải truy cập bằng HTTPS/WSS. Manager notification và rate limit hiện vẫn có giới hạn mỗi process; thay đổi này không bổ sung cơ chế broadcast nhiều worker.

## Việc còn chờ trên production — xác nhận ngày 2026-10-20

Theo yêu cầu người dùng: hoàn thiện local trước, sau đó triển khai production cùng một đợt. Khi chuẩn bị triển khai, nhắc lại các mục chưa hoàn tất dưới đây; không coi việc sửa local là đã sửa production.

- BUG-07: ẩn phiên bản nginx trên máy chủ production **CHƯA HOÀN TẤT**. GET công khai ngày 2026-10-20 còn trả `Server: nginx/1.28.3 (Ubuntu)`. Cấu hình nginx nằm ngoài repo. Yêu cầu người dùng cập nhật ngày 2026-10-20: **xóa hoàn toàn header `Server` trên phản hồi công khai**, không giữ tên `nginx`, phiên bản hoặc hệ điều hành. `server_tokens off;` riêng lẻ không đủ để đạt yêu cầu này. Khi triển khai cần kiểm tra bản nginx/module hoặc lớp proxy thực tế, chọn cơ chế xóa header phù hợp, kiểm tra cấu hình trước khi reload rồi xác minh qua HTTPS trên phản hồi trang, API, chuyển hướng và lỗi. Đồng thời xác minh không còn `X-Powered-By`. Không đánh dấu hoàn tất khi vẫn còn `Server: nginx`.
- BUG-07: các security header và việc ẩn `X-Powered-By` đã có phần xử lý local nhưng kiểm tra production cùng ngày vẫn chưa đạt; cần xác minh lại sau triển khai.
- BUG-06: local chặn tài liệu API; production cùng ngày vẫn trả 200 cho `/docs`, `/redoc`, `/openapi.json`; cần xác minh trả 404 sau triển khai.
