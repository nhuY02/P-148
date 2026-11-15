"use client";

import { useRouter } from "next/navigation";
import Link from "next/link";
import { useEffect, useState, type FormEvent } from "react";
import { authApi } from "@/services/auth-api";
import { sessionStore } from "@/services/session-store";
import { loginDestination, requestedReturnTo } from "@/services/login-return";
import { normalizeLoginEmail, useLoginLockout } from "./use-login-lockout";
import { LoginLockoutNotice } from "./LoginLockoutNotice";
import { useLoginCaptcha } from "./use-login-captcha";
import { LoginCaptcha } from "./LoginCaptcha";

export function StaffAccessView({ role = "staff" }: { role?: "staff" | "admin" }) {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [sessionNotice, setSessionNotice] = useState<string>();
  const lockout = useLoginLockout(email);
  const captcha = useLoginCaptcha(email);
  useEffect(() => { setSessionNotice(sessionStore.notice(role)); }, [role]);
  async function submit(event: FormEvent) {
    event.preventDefault();
    if (loading || lockout.locked || captcha.blocked) return;
    const attemptedEmail = email;
    setError(""); setLoading(true);
    try {
      const proof = captcha.token;
      captcha.invalidate();
      const result = await authApi.login(email, password, role, proof);
      if (result.role !== role) throw new Error(role === "admin" ? "Tài khoản này không có quyền quản trị viên." : "Tài khoản này không có quyền nhân viên.");
      authApi.saveSession(role, result.access_token);
      router.replace(loginDestination(role, requestedReturnTo(), result.must_change_password));
    } catch (cause) {
      if (captcha.recordChallenge(cause, attemptedEmail)) setError("");
      else if (lockout.recordLock(cause, attemptedEmail)) { captcha.clear(); setPassword(""); setError(""); }
      else setError(cause instanceof Error ? cause.message : "Không đăng nhập được.");
    }
    finally { setLoading(false); }
  }
  return <div className="container staff-access-page"><div className="staff-access-card">
    <h1>Đăng nhập</h1>
    {sessionNotice && <p role="status">{sessionNotice}</p>}
    <form className="stack" onSubmit={submit}>
      <div className="field"><label htmlFor="staff-email">Email</label><input id="staff-email" className="input" type="email" required autoComplete="username" disabled={loading} value={email} onChange={e => {
        if (normalizeLoginEmail(e.target.value) !== normalizeLoginEmail(email)) { captcha.clear(); setError(""); setPassword(""); }
        setEmail(e.target.value);
      }} /></div>
      <div className="field"><label htmlFor="staff-password">Mật khẩu</label><input id="staff-password" className="input" type="password" required autoComplete="current-password" disabled={lockout.locked || loading} aria-describedby={lockout.locked ? "login-lockout-notice" : undefined} value={password} onChange={e => setPassword(e.target.value)} /></div>
      {lockout.locked && <LoginLockoutNotice remaining={lockout.remaining} />}
      {!lockout.locked && captcha.challenge && <LoginCaptcha challenge={captcha.challenge} revision={captcha.revision} onToken={captcha.setToken} />}
      {error && <p className="field-error" role="alert">{error}</p>}
      <button className="button button-primary" type="submit" disabled={loading || lockout.locked || captcha.blocked}>{loading ? "Đang đăng nhập…" : "Đăng nhập"}</button>
    </form>
    {role === "staff" && <p className="staff-login-switch"><Link href="/admin/login">Đăng nhập quản trị</Link></p>}
  </div></div>;
}
