"use client";

import Script from "next/script";
import { useEffect, useRef, useState } from "react";
import type { LoginCaptchaChallenge } from "@/services/proposed-api";

type Turnstile = {
  render(container: HTMLElement, options: Record<string, unknown>): string;
  remove(id: string): void;
};
declare global { interface Window { turnstile?: Turnstile } }

export function LoginCaptcha({ challenge, revision, onToken }: {
  challenge: LoginCaptchaChallenge; revision: number; onToken: (token?: string) => void;
}) {
  const container = useRef<HTMLDivElement>(null);
  const callback = useRef(onToken);
  callback.current = onToken;
  const [ready, setReady] = useState(false);
  const [error, setError] = useState("");
  const [compact, setCompact] = useState(false);
  useEffect(() => {
    const element = container.current;
    if (!element) return;
    const update = () => setCompact(element.clientWidth < 300);
    update();
    const observer = new ResizeObserver(update);
    observer.observe(element);
    return () => observer.disconnect();
  }, []);
  useEffect(() => {
    if (!ready || !container.current || !window.turnstile) return;
    setError("");
    let mounted = true;
    const api = window.turnstile;
    let id: string | undefined;
    const fail = () => {
      if (!mounted) return;
      callback.current(undefined);
      setError("Chưa hoàn tất xác minh. Chị thử lại hoặc tải lại trang nhé.");
    };
    try {
      id = api.render(container.current, {
        sitekey: challenge.siteKey, action: challenge.action, cData: challenge.cData,
        language: "vi", theme: "light", size: compact ? "compact" : "flexible", "response-field": false,
        callback: (token: string) => { if (mounted) { setError(""); callback.current(token); } },
        "expired-callback": fail, "error-callback": fail, "timeout-callback": fail,
      });
    } catch { fail(); }
    return () => { mounted = false; if (id) api.remove(id); };
  }, [ready, challenge.siteKey, challenge.action, challenge.cData, revision, compact]);
  return <div className="login-captcha">
    <p role="status">Xác minh để tiếp tục đăng nhập</p>
    <Script id="login-turnstile" src="https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit"
      strategy="afterInteractive" onReady={() => setReady(true)}
      onError={() => { callback.current(undefined); setError("Chưa tải được bước xác minh. Chị kiểm tra mạng hoặc tải lại trang nhé."); }} />
    <div ref={container} />
    {error && <><p role="alert" className="field-error">{error}</p>
      <button type="button" className="button button-secondary" onClick={() => window.location.reload()}>Tải lại trang</button></>}
  </div>;
}
