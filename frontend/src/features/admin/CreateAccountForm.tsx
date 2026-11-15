"use client";

import { useRef, useState, type FormEvent } from "react";
import { ApiRequestError, requestProposedApi } from "@/services/proposed-api";

export type AdminAccount = { id: string; email: string; full_name?: string | null; role: "customer" | "staff" | "admin"; is_active: boolean; created_at: string };
const strongPassword = /^(?=.*[A-Z])(?=.*[a-z])(?=.*\d)(?=.*[^A-Za-z0-9\s]).{8,128}$/;

export function CreateAccountForm({ token, onCreated, onCancel }: {
  token: string; onCreated: (account: AdminAccount) => void; onCancel: () => void;
}) {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [role, setRole] = useState<"staff" | "admin">("staff");
  const [saving, setSaving] = useState(false);
  const sending = useRef(false);
  const [error, setError] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (sending.current) return;
    setError("");
    if (!name.trim()) { setError("Vui lòng nhập họ và tên."); return; }
    if (!strongPassword.test(password)) { setError("Mật khẩu cần dài 8–128 ký tự, có chữ hoa, chữ thường, số và ký tự đặc biệt."); return; }
    if (password !== confirmation) { setError("Mật khẩu xác nhận chưa khớp."); return; }
    sending.current = true; setSaving(true);
    try {
      const account = await requestProposedApi<AdminAccount>("/admin/accounts", {
        method: "POST", token, body: { full_name: name.trim(), email: email.trim().toLowerCase(), password, role },
      });
      setPassword(""); setConfirmation("");
      onCreated(account);
    } catch (cause) {
      setError(cause instanceof ApiRequestError ? cause.message
        : "Chưa xác nhận được kết quả tạo tài khoản. Hãy tải lại danh sách để kiểm tra email trước khi thử lại.");
    } finally { sending.current = false; setSaving(false); }
  }

  return <section className="admin-create-account" aria-labelledby="create-account-title">
    <h2 id="create-account-title">Tạo tài khoản nội bộ</h2>
    <p>Người dùng đăng nhập tại khu vực tương ứng và phải đổi mật khẩu được cấp trong lần đầu.</p>
    <form onSubmit={submit} aria-busy={saving}>
      <fieldset className="admin-account-fields" disabled={saving}>
        <div className="field"><label htmlFor="new-account-name">Họ và tên</label><input className="input" id="new-account-name" name="full_name" autoComplete="off" value={name} onChange={e => setName(e.target.value)} maxLength={255} required /></div>
        <div className="field"><label htmlFor="new-account-email">Email</label><input className="input" id="new-account-email" name="email" type="email" autoComplete="off" value={email} onChange={e => setEmail(e.target.value)} maxLength={255} required /></div>
        <div className="field"><label htmlFor="new-account-role">Vai trò</label><select className="input" id="new-account-role" name="role" value={role} onChange={e => setRole(e.target.value as "staff" | "admin")}><option value="staff">Nhân viên</option><option value="admin">Quản trị viên</option></select></div>
        <div className="field"><label htmlFor="new-account-password">Mật khẩu</label><input className="input" id="new-account-password" name="password" type="password" autoComplete="new-password" value={password} onChange={e => setPassword(e.target.value)} minLength={8} maxLength={128} required aria-describedby="new-account-password-hint" /><small id="new-account-password-hint">8–128 ký tự, gồm chữ hoa, chữ thường, số và ký tự đặc biệt.</small></div>
        <div className="field"><label htmlFor="new-account-confirmation">Xác nhận mật khẩu</label><input className="input" id="new-account-confirmation" name="password_confirmation" type="password" autoComplete="new-password" value={confirmation} onChange={e => setConfirmation(e.target.value)} minLength={8} maxLength={128} required /></div>
      </fieldset>
      {error && <p className="admin-error" role="alert">{error}</p>}
      <div className="cluster"><button className="button button-primary" type="submit" disabled={saving}>{saving ? "Đang tạo…" : "Tạo tài khoản"}</button><button className="button button-secondary" type="button" disabled={saving} onClick={onCancel}>Hủy</button></div>
    </form>
  </section>;
}
