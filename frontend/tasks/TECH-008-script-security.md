# TECH-008 — Giới hạn script và cảnh báo Console

Ngày: 2026-10-17. Yêu cầu trực tiếp: thêm lời nhắc không dán mã lạ vào Console và giới hạn nguồn script.

## Hợp đồng

- Middleware tạo nonce ngẫu nhiên mới cho mỗi request trang, ghi CSP vào cả request render và response. Không tin CSP/nonce do client gửi.
- Production: script-src 'self' + nonce + strict-dynamic; script-src-attr 'none'; không unsafe-inline/unsafe-eval. Dev cho phép unsafe-eval để Next.js hoạt động.
- Giữ base/object/frame/form và geolocation hiện hữu. Không thêm default-src làm thay đổi API/WebSocket/ảnh/style/bản đồ ngoài yêu cầu.
- Root layout render theo request để nonce của HTML và header khớp; không cache HTML dùng chung. Đây là chi phí SSR được chấp nhận để tránh unsafe-inline.
- Console hiển thị lời nhắc tiếng Việt một lần khi ứng dụng khởi tạo; không phải cơ chế chặn DevTools hay yêu cầu gõ allow pasting.
- Chỉ sửa frontend, không đổi backend, DB, bí mật hoặc triển khai EC2.

## Kiểm chứng

- Unit: policy dev/production, request giả mạo không điều khiển nonce, nonce mới từng request, cache private/no-store, lời nhắc một lần.
- Typecheck, bộ frontend tests, production build.
- HTTP production: nonce khác giữa hai response và khớp mọi inline script executable trong HTML; CSP đúng.
- Browser production: hydration/điều hướng/bản đồ; script inline không nonce và script nguồn ngoài không tin cậy bị CSP chặn. Không gọi LLM hoặc tạo dữ liệu nghiệp vụ khi QA.
