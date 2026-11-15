"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { formatVnd } from "@/lib/format";
import { authApi, type LeadRecord, type UserAccount } from "@/services/auth-api";
import { invalidateAccountData, loadAccountData, readCachedAccountData } from "./account-data-cache";
import { ReturnToLink } from "@/shared/ui/ReturnToLink";

function resetNavigationScroll() {
  window.scrollTo({ top: 0, left: 0, behavior: "instant" });
}

const statusText: Record<string, string> = { pending_review: "Chờ nhân viên", approved: "Đã duyệt", rejected: "Đã từ chối", confirmed: "Đã xác nhận", needs_info: "Cần bổ sung" };
export function AccountView({ section = "overview" }: { section?: "overview" | "history" }) {
  const router = useRouter();
  const [initialData] = useState(readCachedAccountData);
  const [user, setUser] = useState<UserAccount | null>(initialData?.user ?? null);
  const [leads, setLeads] = useState<LeadRecord[]>(initialData?.leads ?? []);
  const [vehicleNames, setVehicleNames] = useState<Record<string, string>>(initialData?.vehicleNames ?? {});
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(!initialData);
  const [signingOut, setSigningOut] = useState(false);
  async function logout() {
    setSigningOut(true);
    try { await authApi.logout("customer"); invalidateAccountData(); router.push("/login"); }
    catch { setError("Chưa kết nối được để đăng xuất. Vui lòng thử lại."); }
    finally { setSigningOut(false); }
  }
  useEffect(() => {
    if (!authApi.token()) { setError("Đăng nhập để xem yêu cầu đã lưu trên máy chủ."); setLoading(false); return; }
    if (initialData) return;
    void loadAccountData().then(data => {
      setUser(data.user); setLeads(data.leads); setVehicleNames(data.vehicleNames);
    }).catch(cause => { setError(cause instanceof Error ? cause.message : "Không tải được dữ liệu tài khoản."); }).finally(() => setLoading(false));
  }, [initialData]);
  if (loading) return <div className="account-page" data-account-ready="false" aria-busy="true"><div className="container account-grid"><aside className="account-sidebar account-loading-sidebar" aria-hidden="true"><div /><div /></aside><main className="account-main account-loading-main" role="status"><div className="account-main-head"><h1>{section === "overview" ? "Tổng quan" : "Yêu cầu của tôi"}</h1></div><p>Đang tải tài khoản…</p><div className="account-loading-lines" aria-hidden="true"><span /><span /><span /></div></main></div></div>;
  if (!user) return <div className="container page"><div className="empty-page"><h1>Tài khoản</h1><p>{error}</p><ReturnToLink className="button button-primary">Đăng nhập</ReturnToLink></div></div>;
  const shown = section === "overview" ? leads.slice(0, 3) : leads;
  return <div className="account-page" data-account-ready="true"><div className="container account-grid">
    <aside className="account-sidebar" aria-label="Điều hướng tài khoản"><div className="account-greeting"><span aria-hidden="true">{(user.full_name || user.email).trim().charAt(0).toLocaleUpperCase()}</span><div><small>Xin chào,</small><strong>{user.full_name || user.email}</strong></div></div><nav className="account-nav"><span>TÀI KHOẢN</span><Link href="/account" aria-current={section === "overview" ? "page" : undefined} scroll={false} onNavigate={resetNavigationScroll}>Tổng quan</Link><Link href="/history" aria-current={section === "history" ? "page" : undefined} scroll={false} onNavigate={resetNavigationScroll}>Yêu cầu của tôi</Link></nav><button className="account-signout" type="button" disabled={signingOut} onClick={() => void logout()}>{signingOut ? "Đang đăng xuất…" : "Đăng xuất"}</button></aside>
    <main className="account-main"><div className="account-main-head"><div><h1>{section === "overview" ? "Tổng quan" : "Yêu cầu của tôi"}</h1></div><span className="badge">Đã đăng nhập</span></div>
      {error && <p className="field-error" role="alert">{error}</p>}
      {section === "overview" && <div className="account-shortcuts"><Link href="/advisor"><strong>Tiếp tục tư vấn</strong><span>Đặt câu hỏi cho trợ lý →</span></Link><Link href="/vehicles"><strong>Khám phá mẫu xe</strong><span>Xem danh mục xe có nguồn →</span></Link><Link href="/deposit"><strong>Gửi yêu cầu tư vấn mua</strong><span>Nhân viên liên hệ lại →</span></Link></div>}
      <div className="account-list-head"><h2>{section === "overview" ? "Yêu cầu gần đây" : "Lịch sử yêu cầu"}</h2>{section === "overview" && <Link href="/history" scroll={false} onNavigate={resetNavigationScroll}>Xem tất cả →</Link>}</div>
      {!shown.length ? <div className="account-empty"><span aria-hidden="true">◎</span><h3>Chưa có yêu cầu</h3><p>Yêu cầu tạo sẽ được lưu trên máy chủ sau khi bạn gửi.</p><div className="cluster"><Link className="button button-secondary" href="/installment">Trả góp</Link><Link className="button button-primary" href="/deposit">Tư vấn mua xe</Link></div></div> : <div className="account-leads">{shown.map(lead => <article key={lead.lead_id}><div><span className="eyebrow">{lead.kind === "installment" ? "Trả góp" : "Tư vấn mua xe"}</span><h3>{vehicleNames[lead.vehicle_id] ?? lead.vehicle_id}</h3><p>{lead.lead_id}</p></div><div><strong>{statusText[lead.status] ?? lead.status}</strong>{lead.kind !== "purchase_advice" && <span>Trả trước: {formatVnd(lead.amount_vnd)}</span>}<small>{new Date(lead.created_at).toLocaleDateString("vi-VN")}</small></div></article>)}</div>}
    </main>
  </div></div>;
}
