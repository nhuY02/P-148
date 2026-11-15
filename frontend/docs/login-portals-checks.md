# Kiểm tra đăng nhập theo cổng

TECH-010, ngày 2026-10-17. Đã tích hợp local, chưa push/deploy EC2. Cần cập nhật cả BE và FE; không đổi schema DB.

| Trang | API POST | Tài khoản được cấp phiên |
| --- | --- | --- |
| `/login` | `/api/v1/auth/login` | customer |
| `/staff/login` | `/api/v1/auth/staff/login` | staff |
| `/admin/login` | `/api/v1/auth/admin/login` | admin |

Backend đối chiếu role hiện hành trong DB với role cố định của API. Đúng credentials nhưng sai cổng trả 403, không cấp token/ghi access session; sai mật khẩu hoặc tài khoản không tồn tại/khóa trả 401. Gửi thêm role/portal trong body không thay đổi cổng. Các endpoint dùng chung bộ đếm rate limit đăng nhập.

Frontend gọi đúng endpoint và không lưu token có role khác cổng, kể cả response bất thường. ReturnTo, phiên độc lập và bước đổi mật khẩu bắt buộc được giữ. Phiên hợp lệ đã cấp trước thay đổi không bị thu hồi hàng loạt.

## Kiểm tra bằng giao diện

Dùng các tài khoản QA riêng của ba vai trò:

1. Tại `/login`, thử tài khoản staff/admin với mật khẩu đúng: ở lại trang đăng nhập, hiện thông báo cổng không phù hợp, không chuyển vào khu vực nội bộ. Customer đăng nhập bình thường.
2. Tại `/staff/login`, staff đăng nhập thành công; customer/admin bị từ chối.
3. Tại `/admin/login`, admin đăng nhập thành công; customer/staff bị từ chối.
4. F12 > Network: xác nhận từng trang gửi đến API đúng trong bảng. Phản hồi sai cổng có status 403 và không có access_token.
5. Với tài khoản nội bộ mới bắt buộc đổi mật khẩu, đăng nhập đúng cổng vẫn đi tới trang account; không được bỏ qua bước đổi.
6. Thử lại trường hợp customer có returnTo và ba vai trò cùng đăng nhập trong các portal riêng. Đăng xuất một vai trò không xóa phiên vai trò khác.

Không coi URL nội bộ là bí mật hoặc cơ chế chống truy cập mạng. Người có credentials staff hợp lệ vẫn có thể chủ động vào cổng staff; RBAC backend tiếp tục bảo vệ API nghiệp vụ. Không dựa vào Referer hay role do browser tự khai để cấp quyền.

## Kiểm tra tự động

PowerShell tại E:\P-148:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_login_portals.py tests/test_auth_security.py tests/test_leads_security.py tests/test_api_contract_characterization.py tests/test_role_sessions.py tests/test_internal_profile.py tests/test_admin_create_accounts.py tests/test_idle_timeout.py tests/test_trial_monitoring.py tests/test_production_security.py -q
cd frontend
node --test tests/*.test.cjs
node node_modules/typescript/bin/tsc --noEmit
node node_modules/next/dist/bin/next build
```

Kết quả: 115 backend tests đạt, external_provider_attempts=0; 63 frontend tests, typecheck và production build 24 routes đạt. Browser production cổng 3024 nối BE thật cổng 8019 qua transport QA, DB SQLite tạm riêng: ma trận 9/9 tình huống role/cổng đạt. Không dùng DB người dùng và không gọi AI.

Khi deploy, cập nhật BE và FE cùng đợt rồi hard reload frontend. FE cũ vẫn gửi staff/admin tới API public nên sẽ bị từ chối cho đến khi được cập nhật. Các script tích hợp ngoài repo nếu đang dùng `/auth/login` cho staff/admin cần chuyển sang endpoint chuyên biệt; script acceptance/realtime trong repo đã được cập nhật.

## Lưu ý cổng API local

Nếu Docker dùng BACKEND_HOST_PORT=8001 thì frontend/.env.local phải có NEXT_PUBLIC_API_BASE_URL=http://localhost:8001. Kiểm bằng docker compose ps; không mặc định API luôn ở 8000. Đã sửa mismatch 8000/8001 trong local người dùng và kiểm HTTP/CORS trên localhost:3000 ở cả hai cổng nội bộ bằng credentials giả (401 đúng kỳ vọng). Next dev tự nạp lại env; production cần build/restart FE. Địa chỉ local này không dùng cho EC2.
