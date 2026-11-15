# Kiểm tra CSP script và lời nhắc Console (TECH-008)

## Hành vi

- Khi ứng dụng hydrate, Console hiện một lời nhắc tiếng Việt không dán/chạy mã lạ. Điều hướng nội bộ không in lặp. Đây là lời nhắc, không chặn thao tác Console và không điều khiển cảnh báo Self-XSS của trình duyệt.
- CSP HTML production: `script-src 'self' 'nonce-<ngẫu nhiên>' 'strict-dynamic'; script-src-attr 'none'`, giữ base/object/frame/form. Không cho unsafe-inline/unsafe-eval. Mỗi response có nonce mới, Next.js gắn cùng nonce lên script framework/hydration.
- Với trình duyệt CSP3, strict-dynamic cho phép script được cấp nonce nạp các chunk phụ thuộc; không phải allowlist tên miền đơn thuần. Script được chèn trực tiếp mà không có nonce, kể cả nguồn cùng origin, bị chặn. Cần bảo vệ code được cấp nonce.
- Dev chỉ cho thêm unsafe-eval cho Next.js; không dùng kết quả dev để kết luận production chặn eval.
- HTML render động/no-store thay cho tối ưu HTML tĩnh; tăng công việc SSR. Không cấu hình Nginx/CDN cache dùng chung HTML; giữ header CSP của Next.js. API backend vẫn có CSP TECH-007 riêng, không phải chính sách script của trang frontend.
- Không thêm default-src/style-src/connect-src nên quyền API/WebSocket/font/style/map không thay đổi; Permissions-Policy vẫn geolocation=(self).

## Kiểm tra thủ công

1. Restart frontend sau khi đổi next.config.ts. Dev: `npm run dev`; production: `npm run build` rồi `npm run start` (tránh chạy trùng server/cổng).
2. `curl.exe -s -D - -o NUL http://localhost:3000/`: CSP phải có nonce, strict-dynamic, script-src-attr. Dev có unsafe-eval; production không có. Tải hai lần nonce phải khác nhau.
3. F12 Console: thấy một cảnh báo CẢNH BÁO BẢO MẬT. Điều hướng trang nội bộ không in lại; reload tạo phiên document mới thì hiện lại.
4. HTML response: nonce trên các script khớp nonce CSP. Trình duyệt có thể ẩn giá trị nonce khi xem attribute trong DOM; xem HTML response hoặc thuộc tính DOM `.nonce`.
5. Kiểm tra menu, điều hướng, đăng nhập, chat UI, catalog, bản đồ và quyền vị trí trên origin được backend cho phép. Không nhập dữ liệu/tạo đơn thật chỉ để thử CSP.
6. Sau deploy kiểm tra qua tên miền HTTPS: proxy không ghi đè CSP hoặc cache HTML; không cần đổi CSP của API để giới hạn script trên trang.

## Kết quả đã kiểm chứng 2026-10-17

- 52 frontend tests đạt, typecheck và production build đạt (24 routes, HTML dynamic).
- HTTP production ở cổng tạm 3107: / (hai lần), /stores, /advisor, /admin/login — nonce mới từng response, mọi script executable trong HTML khớp nonce, no-store, không unsafe-inline/unsafe-eval; client không giả mạo được CSP/nonce.
- Browser production: cảnh báo Console hiện; điều hướng nội bộ sang /terms thành công, không có cảnh báo CSP cho script ứng dụng.
- Proxy QA tạm 3108 chèn ba script vô hại vào bản HTML trong bộ nhớ: script có nonce chạy, script inline không nonce và script từ 127.0.0.1 không nonce bị chặn; ghi nhận hai securitypolicyviolation `script-src-elem`. Proxy không nằm trong source hoặc cấu hình deploy.
- Cổng QA riêng không nằm trong CORS allowlist backend: dữ liệu catalog không tải ở origin QA. Không thay CORS hoặc cấp quyền vị trí thật chỉ để kiểm tra. Cần thử luồng dữ liệu/quyền vị trí ở origin local 3000 và sau deploy.

Tham khảo thiết kế nonce: https://nextjs.org/docs/15/app/guides/content-security-policy
