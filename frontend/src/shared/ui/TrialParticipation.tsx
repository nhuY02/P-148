"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { usePathname } from "next/navigation";
import { sessionStore } from "@/services/session-store";
import { requestProposedApi } from "@/services/proposed-api";
import { setTrialTracking, trackTrial, trialPageEvent } from "@/services/trial-tracking";

export function TrialParticipation() {
  const pathname = usePathname();
  const [token, setToken] = useState<string>();
  const [active, setActive] = useState(false);
  const [category, setCategory] = useState("feedback");
  const [rating, setRating] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const requestId = useRef<string | undefined>(undefined);
  const lastPage = useRef("");

  useEffect(() => {
    const sync = () => setToken(sessionStore.token("customer"));
    sync(); return sessionStore.subscribe(sync);
  }, []);

  useEffect(() => {
    let cancelled = false;
    setActive(false); setTrialTracking();
    setMessage(""); setRating(""); setNotice(""); requestId.current = undefined; lastPage.current = "";
    if (!token) return;
    const check = () => {
      void requestProposedApi<{ active: boolean }>("/trial/status", { token }).then(result => {
        if (cancelled || sessionStore.token("customer") !== token) return;
        setActive(result.active); setTrialTracking(result.active ? token : undefined);
      }).catch(() => { if (!cancelled) { setActive(false); setTrialTracking(); } });
    };
    check();
    window.addEventListener("focus", check);
    return () => { cancelled = true; setTrialTracking(); window.removeEventListener("focus", check); };
  }, [token]);

  useEffect(() => {
    if (!active || !token) return;
    const name = trialPageEvent(pathname);
    const key = `${token}:${pathname}`;
    if (name && lastPage.current !== key) { lastPage.current = key; trackTrial(name, token); }
    const outcome = (event: Event) => {
      const detail = (event as CustomEvent<{ name: string; token?: string }>).detail;
      if (detail?.token === token) trackTrial(detail.name, token);
    };
    window.addEventListener("dai:trial-event", outcome);
    return () => window.removeEventListener("dai:trial-event", outcome);
  }, [active, pathname, token]);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (busy || !token) return;
    setBusy(true); setNotice("");
    const actorToken = token;
    try {
      requestId.current ??= crypto.randomUUID();
      await requestProposedApi("/trial/feedback", { method: "POST", token, body: {
        id: requestId.current, category, message: message.trim(), rating: rating ? Number(rating) : null,
      } });
      if (sessionStore.token("customer") !== actorToken) return;
      setNotice("Đã gửi phản hồi. Cảm ơn bạn đã dùng thử!"); setMessage(""); setRating(""); requestId.current = undefined;
    } catch (cause) { if (sessionStore.token("customer") === actorToken) setNotice(cause instanceof Error ? cause.message : "Chưa gửi được. Vui lòng thử lại."); }
    finally { setBusy(false); }
  }

  if (!active) return null;
  return <aside className="trial-participation">
    <div className="container"><details>
      <summary><strong>Bạn đang tham gia dùng thử</strong><span>Hoạt động sử dụng được ghi nhận để cải thiện website. Gửi phản hồi →</span></summary>
      <form className="stack trial-feedback-form" onSubmit={submit}>
        <p>Chỉ ghi nhận chức năng đã dùng và thời điểm sử dụng; không sao chép nội dung hội thoại vào thống kê. Tránh đưa mật khẩu hoặc thông tin nhạy cảm vào góp ý.</p>
        <div className="trial-form-row"><label>Loại phản hồi<select className="input" value={category} disabled={busy} onChange={e => {setCategory(e.target.value); requestId.current = undefined;}}><option value="feedback">Góp ý trải nghiệm</option><option value="bug">Báo lỗi</option></select></label>
          <label>Mức hài lòng (tùy chọn)<select className="input" value={rating} disabled={busy} onChange={e => {setRating(e.target.value); requestId.current = undefined;}}><option value="">Chưa đánh giá</option>{[1,2,3,4,5].map(n => <option value={n} key={n}>{n} / 5{n === 1 ? " — Rất khó sử dụng" : n === 5 ? " — Rất hài lòng" : ""}</option>)}</select></label></div>
        <label>Nội dung<textarea className="input" rows={3} minLength={5} maxLength={3000} required disabled={busy} value={message} onChange={e => { setMessage(e.target.value); requestId.current = undefined; }} /></label>
        <button className="button button-primary" disabled={busy}>{busy ? "Đang gửi…" : "Gửi phản hồi"}</button>
        {notice && <p role="status">{notice}</p>}
      </form>
    </details></div>
  </aside>;
}
