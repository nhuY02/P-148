# Khôi phục backend production — 2026-10-20

## Nguyên nhân đã xác minh

Container app-backend-1 lặp khởi động và dừng ở bước startup/Alembic, trong khi Postgres healthy. Database ghi revision `0011_account_login_lockout`, ba cột khóa đăng nhập đã tồn tại. Code trên EC2 chỉ có migration đến `0010_trial_monitoring`; kiểm tra Alembic ScriptDirectory trả head 0010. Đây là thiếu file migration trong code được triển khai, không phải cảnh báo npm gây lỗi backend.

## Đã thực hiện

- Đối chiếu migration 0011 trong workspace với revision/cấu trúc database bằng truy vấn chỉ đọc.
- Bổ sung file `app/migrations/versions/0011_account_login_lockout.py` còn thiếu vào `/home/ubuntu/app/app/migrations/versions/` trên EC2. Thư mục app được bind-mount vào container.
- Restart riêng backend, không drop/create database, không nhập dump và không stamp/downgrade revision.
- GET HTTPS `/health` và `/api/v1/vehicles` trả 200 sau restart.

## Lưu ý triển khai lần sau

- Code backend phải bao gồm đầy đủ chuỗi migration tương ứng database. Đối chiếu nhánh/commit GitHub và migration đã chuyển lên trước khi pull/deploy lần sau; không để bản sửa chỉ nằm ngoài Git trên server.
- Cập nhật code thông thường không cần chép đè database local lên production. Quy trình DROP/CREATE/restore sẽ xóa dữ liệu hiện hữu; chỉ dùng khi có yêu cầu thay dữ liệu rõ ràng và bản sao lưu đã được xác minh.
- GitHub token đã được dán vào chat: cần thu hồi và thay mới; không lưu giá trị token trong hướng dẫn, Git hoặc log.
