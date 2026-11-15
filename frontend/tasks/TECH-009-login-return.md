# TECH-009 — Quay lại công việc sau đăng nhập

Ngày 2026-10-17. Người dùng đã yêu cầu triển khai phương án quay lại trang đích, mặc định trang chủ.

## Hợp đồng

- Khách đăng nhập trực tiếp về `/`; đăng nhập từ trang đang dùng hoặc trang cần đăng nhập quay về đúng đường dẫn/query hợp lệ.
- Giữ `returnTo` qua đăng ký rồi đăng nhập. Không dùng history.back hoặc URL ngoài website. Chỉ chấp nhận route nội bộ đã cho phép theo role; chặn login loop, protocol-relative, encoded slash/backslash và control characters.
- Nhân viên/admin về khu vực tương ứng hoặc đích hợp lệ cùng quyền. Tài khoản bắt buộc đổi mật khẩu vẫn vào trang account trước.
- Bản nháp đặt cọc/liên hệ/trả góp lưu trong sessionStorage chỉ khi người dùng chọn đăng nhập, giới hạn 30 phút, nhận về đúng tài khoản đăng nhập trong tab đó và dùng một lần. Không lưu mật khẩu, không đưa liên hệ/thu nhập vào URL, không tự gửi hồ sơ; consent phải xác nhận lại.
- Hội thoại guest được chuyển tiếp phía UI khi khách đăng nhập trong cùng tab; backend vẫn kiểm chứng quyền sở hữu bằng guest proof có sẵn. Không chuyển hội thoại từ tài khoản khác.

## Kiểm chứng

- Unit/component tests đích mặc định/returnTo/query/đăng ký, phân quyền và open redirect; form snapshot và không tự gửi; guest transcript và cách ly tài khoản.
- Toàn bộ frontend tests, typecheck, build; browser kiểm login chuyển trang với API fixture tách khỏi DB người dùng nếu có thể.
- Giữ thay đổi bảo mật TECH-007/008 và các thay đổi có sẵn của người dùng. Không deploy EC2.
