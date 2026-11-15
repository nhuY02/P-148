"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import { authApi } from "@/services/auth-api";
import { sessionStore } from "@/services/session-store";
import { authPageHref, loginDestination, requestedReturnTo } from "@/services/login-return";
import { claimLoginDrafts } from "@/services/login-draft";
import { claimGuestConsultation } from "@/features/consultation/consultation-session";
import { normalizeLoginEmail, useLoginLockout } from "./use-login-lockout";
import { LoginLockoutNotice } from "./LoginLockoutNotice";
import { useLoginCaptcha } from "./use-login-captcha";
import { LoginCaptcha } from "./LoginCaptcha";

const gmailAddressPattern = /^[a-z0-9](?!.*\.\.)[a-z0-9.]{4,28}[a-z0-9]@gmail\.com$/;
const strongPasswordPattern = /^(?=.*[A-Z])(?=.*[a-z])(?=.*\d)(?=.*[^A-Za-z0-9\s]).{8,128}$/;

export function AuthView({ mode }: { mode: "login" | "register" }) {
  const router = useRouter();
  const isRegister = mode === "register";
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [sessionNotice, setSessionNotice] = useState<string>();
  const [returnTo, setReturnTo] = useState<string>();
  const lockout = useLoginLockout(email);
  const captcha = useLoginCaptcha(email);
  const locked = !isRegister && lockout.locked;
  useEffect(() => { setSessionNotice(sessionStore.notice("customer")); setReturnTo(requestedReturnTo()); }, []);
  async function submit(event: FormEvent) {
    event.preventDefault();
    if (loading || locked || (!isRegister && captcha.blocked)) return;
    const attemptedEmail = email;
    setError(""); setLoading(true);
    try {
      if (isRegister) {
        const normalizedEmail = email.trim().toLowerCase();
        if (!gmailAddressPattern.test(normalizedEmail)) {
          throw new Error("Vui lòng nhập địa chỉ Gmail hợp lệ: tên trước @gmail.com cần dài 6–30 ký tự, chỉ gồm chữ cái không dấu, số và dấu chấm đơn.");
        }
        if (!strongPasswordPattern.test(password)) {
          throw new Error("Mật khẩu cần dài 8–128 ký tự, có chữ hoa, chữ thường, số và ký tự đặc biệt.");
        }
        await authApi.register(normalizedEmail, password, name);
        const login = authPageHref("/login", requestedReturnTo());
        router.replace(`${login}${login.includes("?") ? "&" : "?"}registered=1`);
      } else {
        const proof = captcha.token;
        captcha.invalidate();
        const token = await authApi.login(email, password, "customer", proof);
        if (token.role !== "customer") throw new Error("Cổng này chỉ dành cho khách hàng. Vui lòng dùng cổng đăng nhập phù hợp.");
        const destination = loginDestination(token.role, requestedReturnTo(), token.must_change_password);
        claimLoginDrafts(destination, token.access_token, token.role === "customer");
        if (token.role === "customer") claimGuestConsultation(token.access_token);
        authApi.saveSession(token.role, token.access_token);
        router.replace(destination);
      }
    } catch (cause) {
      if (!isRegister && captcha.recordChallenge(cause, attemptedEmail)) setError("");
      else if (!isRegister && lockout.recordLock(cause, attemptedEmail)) { captcha.clear(); setPassword(""); setError(""); }
      else setError(cause instanceof Error ? cause.message : "Không thực hiện được yêu cầu tài khoản.");
    }
    finally { setLoading(false); }
  }
  return <section className="auth-center" aria-labelledby="auth-title">
    <h1 id="auth-title">{isRegister ? "Đăng ký" : "Đăng nhập"}</h1>
    {!isRegister && sessionNotice && <p role="status">{sessionNotice}</p>}
    <form className="stack" onSubmit={submit}>
      {isRegister && <div className="field"><label htmlFor="auth-name">Họ và tên</label><input id="auth-name" className="input" autoComplete="name" required value={name} onChange={e => setName(e.target.value)} /></div>}
      <div className="field"><label htmlFor="auth-email">Email</label><input id="auth-email" className="input" type="email" autoComplete="email" required disabled={loading} value={email} onChange={e => {
        if (normalizeLoginEmail(e.target.value) !== normalizeLoginEmail(email)) { captcha.clear(); setError(""); if (!isRegister) setPassword(""); }
        setEmail(e.target.value);
      }} /></div>
      <div className="field"><label htmlFor="auth-password">Mật khẩu</label><input id="auth-password" className="input" type="password" disabled={locked || loading} aria-describedby={locked ? "login-lockout-notice" : undefined} autoComplete={isRegister ? "new-password" : "current-password"} minLength={isRegister ? 8 : 4} maxLength={isRegister ? 128 : undefined} required value={password} onChange={e => setPassword(e.target.value)} /></div>
      {locked && <LoginLockoutNotice remaining={lockout.remaining} />}
      {!isRegister && !locked && captcha.challenge && <LoginCaptcha challenge={captcha.challenge} revision={captcha.revision} onToken={captcha.setToken} />}
      {error && <p className="field-error" role="alert">{error}</p>}
      <button className="button button-primary auth-main-action" type="submit" disabled={loading || locked || (!isRegister && captcha.blocked)}>{loading ? "Đang xử lý…" : isRegister ? "Tạo tài khoản" : "Đăng nhập"}</button>
    </form>
    <div className="auth-links"><Link href={authPageHref(isRegister ? "/login" : "/register", returnTo)}>{isRegister ? "Đã có tài khoản? Đăng nhập" : "Chưa có tài khoản? Đăng ký"}</Link></div>
  </section>;
}

