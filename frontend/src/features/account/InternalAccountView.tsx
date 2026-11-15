"use client";

import { useEffect, useState } from "react";
import { authApi, type UserAccount } from "@/services/auth-api";
import { sessionStore } from "@/services/session-store";
import { PasswordChangeForm } from "./PasswordChangeForm";

export function InternalAccountView({ role }: { role: "staff" | "admin" }) {
  const [account, setAccount] = useState<UserAccount>();
  const [error, setError] = useState(false);
  const [retry, setRetry] = useState(0);
  const [success, setSuccess] = useState(false);
  useEffect(() => {
    let cancelled = false;
    setError(false);
    const token = sessionStore.token(role);
    if (!token) return;
    authApi.meWithToken(token).then(user => { if (!cancelled) setAccount(user); }).catch(() => { if (!cancelled) setError(true); });
    if (window.sessionStorage.getItem(`internal-password-changed:${role}`)) {
      setSuccess(true); window.sessionStorage.removeItem(`internal-password-changed:${role}`);
    }
    return () => { cancelled = true; };
  }, [role, retry]);
  return <div className="container staff-account-page">
    <div className="staff-account-heading"><h1>Tài khoản của tôi</h1><p>Thông tin tài khoản và bảo mật đăng nhập.</p></div>
    {success && <p className="notice" role="status">Đã đổi mật khẩu thành công. Các phiên đăng nhập cũ đã kết thúc.</p>}
    {error ? <div role="alert"><p>Chưa tải được thông tin tài khoản.</p><button className="button button-secondary" onClick={() => setRetry(v => v + 1)}>Thử lại</button></div>
      : !account ? <p role="status">Đang tải tài khoản…</p> : <>
        {account.must_change_password && <p className="notice" role="status">Bạn cần đổi mật khẩu được cấp trước khi sử dụng khu vực làm việc.</p>}
        <div className="staff-account-grid"><section className="staff-account-card" aria-labelledby="profile-title">
          <h2 id="profile-title">Thông tin tài khoản</h2>
          <dl className="staff-account-details"><div><dt>Họ và tên</dt><dd>{account.full_name || "Chưa có họ tên"}</dd></div><div><dt>Email đăng nhập</dt><dd>{account.email}</dd></div><div><dt>Vai trò</dt><dd>{account.role === "admin" ? "Quản trị viên" : "Nhân viên"}</dd></div></dl>
          <p className="staff-account-hint">Liên hệ quản trị viên nếu cần cập nhật thông tin hoặc quyền truy cập.</p>
        </section><PasswordChangeForm role={role} required={Boolean(account.must_change_password)} /></div>
      </>}
  </div>;
}
