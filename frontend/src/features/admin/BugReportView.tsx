"use client";

import { useEffect, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { authApi } from "@/services/auth-api";
import { requestProposedApi } from "@/services/proposed-api";
import { authPageHref, currentPage } from "@/services/login-return";

export function BugReportView() {
  const router = useRouter();
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [feedback, setFeedback] = useState<{ type: "success" | "error"; message: string } | null>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    if (!feedback) return;
    const timer = window.setTimeout(() => setFeedback(null), 6000);
    return () => window.clearTimeout(timer);
  }, [feedback]);
  async function submit(event: FormEvent) {
    event.preventDefault(); setBusy(true); setFeedback(null);
    const token = authApi.staffToken();
    if (!token) { setBusy(false); router.push(authPageHref("/staff/login", currentPage())); return; }
    try {
      await requestProposedApi("/admin/bug-reports", { method: "POST", token, body: { title, description } });
      setFeedback({ type: "success", message: "Đã gửi báo lỗi thành công. Quản trị viên sẽ tiếp nhận." }); setTitle(""); setDescription("");
    } catch (cause) { setFeedback({ type: "error", message: cause instanceof Error ? `Gửi báo lỗi thất bại: ${cause.message}` : "Gửi báo lỗi thất bại. Vui lòng thử lại." }); }
    finally { setBusy(false); }
  }
  return <section className="container admin-page"><div className="admin-form-card"><p className="admin-eyebrow">HỖ TRỢ HỆ THỐNG</p><h1>Báo lỗi</h1><p>Mô tả ngắn gọn vấn đề để quản trị viên kiểm tra.</p><form className="stack" onSubmit={submit}><div className="field"><label htmlFor="bug-title">Tiêu đề</label><input id="bug-title" className="input" value={title} onChange={event => setTitle(event.target.value)} minLength={3} maxLength={200} required /></div><div className="field"><label htmlFor="bug-description">Mô tả</label><textarea id="bug-description" className="input" rows={6} value={description} onChange={event => setDescription(event.target.value)} minLength={5} maxLength={5000} required /></div><button className="button button-primary" disabled={busy}>{busy ? "Đang gửi…" : "Gửi báo lỗi"}</button></form></div>{feedback && <div className={`bug-feedback ${feedback.type}`} role={feedback.type === "error" ? "alert" : "status"} aria-live={feedback.type === "error" ? "assertive" : "polite"}><strong>{feedback.type === "success" ? "Gửi thành công" : "Không gửi được"}</strong><span>{feedback.message}</span><button type="button" aria-label="Đóng thông báo" onClick={() => setFeedback(null)}>×</button></div>}</section>;
}
