"use client";

import { useRef, useState, type FormEvent } from "react";
import { authApi } from "@/services/auth-api";
import { ApiRequestError } from "@/services/proposed-api";
import { sessionStore } from "@/services/session-store";

export function PasswordChangeForm({ role, required }: { role: "staff" | "admin"; required: boolean }) {
  const [current, setCurrent] = useState("");
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const sending = useRef(false);
  async function submit(event: FormEvent) {
    event.preventDefault();
    if (sending.current) return;
    setError("");
    if (!/^(?=.*[A-Z])(?=.*[a-z])(?=.*\d)(?=.*[^A-Za-z0-9\s]).{8,128}$/.test(password)) { setError("Mật khẩu mới cần 8–128 ký tự, có chữ hoa, chữ thường, số và ký tự đặc biệt."); return; }
    if (password !== confirmation) { setError("Xác nhận mật khẩu chưa khớp."); return; }
    if (password === current) { setError("Mật khẩu mới phải khác mật khẩu hiện tại."); return; }
    const token = sessionStore.token(role);
    if (!token) return;
    sending.current = true; setSaving(true);
    try {
      const result = await authApi.changePassword(token, current, password);
      setCurrent(""); setPassword(""); setConfirmation("");
      if (sessionStore.token(role) !== token) return;
      // A session rotation remounts the role guard; keep only a non-sensitive success notice.
      window.sessionStorage.setItem(`internal-password-changed:${role}`, "1");
      authApi.saveSession(role, result.access_token);
    } catch (cause) {
      setError(cause instanceof ApiRequestError ? cause.message : "Chưa xác nhận được kết quả đổi mật khẩu. Nếu không thể thử lại, hãy đăng nhập bằng mật khẩu mới.");
    } finally { sending.current = false; setSaving(false); }
  }
  return <section className="staff-account-card" aria-labelledby="password-title">
    <h2 id="password-title">Đổi mật khẩu</h2>
    <p>{required ? "Đổi mật khẩu được admin cấp để bắt đầu làm việc." : "Dùng mật khẩu riêng để bảo vệ tài khoản của bạn."}</p>
    <form className="stack" onSubmit={submit} aria-busy={saving}>
      <fieldset className="stack staff-password-fields" disabled={saving}>
        <div className="field"><label htmlFor="current-password">Mật khẩu hiện tại</label><input className="input" id="current-password" name="current_password" type="password" autoComplete="current-password" value={current} onChange={e => setCurrent(e.target.value)} required maxLength={128} /></div>
        <div className="field"><label htmlFor="personal-password">Mật khẩu mới</label><input className="input" id="personal-password" name="new_password" type="password" autoComplete="new-password" value={password} onChange={e => setPassword(e.target.value)} required minLength={8} maxLength={128} aria-describedby="password-policy" /><small id="password-policy">8–128 ký tự, gồm chữ hoa, chữ thường, số và ký tự đặc biệt.</small></div>
        <div className="field"><label htmlFor="confirm-password">Xác nhận mật khẩu mới</label><input className="input" id="confirm-password" name="password_confirmation" type="password" autoComplete="new-password" value={confirmation} onChange={e => setConfirmation(e.target.value)} required minLength={8} maxLength={128} /></div>
      </fieldset>
      {error && <p className="field-error" role="alert">{error}</p>}
      <p className="staff-account-hint">Đổi thành công sẽ thu hồi các phiên đăng nhập cũ và giữ lại phiên bạn đang sử dụng.</p>
      <button className="button button-primary" type="submit" disabled={saving}>{saving ? "Đang lưu…" : "Lưu mật khẩu mới"}</button>
    </form>
  </section>;
}
