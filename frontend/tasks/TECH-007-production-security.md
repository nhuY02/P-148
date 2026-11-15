# TECH-007 — Bảo vệ kết nối thông báo và HTTP production

Ngày: 2026-10-17. Yêu cầu: khắc phục QA A-05/A-06, giữ hoạt động thông báo và bản đồ.

## Hợp đồng

- WebSocket `/api/v1/notifications/ws` không nhận query string. Browser gửi JSON `{type: "authenticate", token: "..."}` ở frame đầu qua WSS production; chờ `connected` mới heartbeat. Server timeout xác thực 5 giây, không gửi dữ liệu trước xác thực, kiểm Origin theo CORS_ORIGINS và tiếp tục kiểm idle/logout.
- HTTP `/docs`, `/docs/oauth2-redirect`, `/redoc`, `/openapi.json` trả 404 khi APP_ENV=production. Development vẫn có docs.
- FE và BE có nosniff, chống nhúng, referrer policy, permissions policy giữ geolocation cùng origin, CSP giới hạn base/object/frame/form. HSTS production không includeSubDomains/preload. CSP chưa phải strict script CSP.
- Không ghi token vào URL/log. Key và dữ liệu DB hiện có không thay đổi.

## Kiểm chứng

Backend: xác thực thành công, thiếu/sai/hết hạn/thu hồi token, Origin sai, query cũ, timeout; push thông báo và kiểm idle/logout; docs production/development; header trên response thành công/lỗi.
Frontend: URL sạch, auth frame đầu tiên, heartbeat sau connected, dừng reconnect khi 1008; typecheck/build và kiểm header HTTP thực tế.
Hướng dẫn deploy/kiểm tra trong docs/production-security-checks.md.
