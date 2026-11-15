"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { authApi, leadApi, type LeadRecord, type UserAccount } from "@/services/auth-api";
import { catalogApi } from "@/services/proposed-api";
import { connectNotificationsWs } from "@/services/notification-api";
import { formatVnd } from "@/lib/format";

const labels: Record<string, string> = { pending_review: "Chờ xử lý", approved: "Đồng ý sơ bộ", rejected: "Đã từ chối", confirmed: "Đã xác nhận tiếp nhận", needs_info: "Cần bổ sung" };
type QueueFilter = "pending_review" | "approved" | "needs_info" | "rejected";
const queueTabs: { id: QueueFilter; label: string }[] = [
  { id: "pending_review", label: "Chờ xử lý" },
  { id: "approved", label: "Đồng ý" },
  { id: "needs_info", label: "Cần bổ sung" },
  { id: "rejected", label: "Đã từ chối" },
];
const queueCategory = (status: string): QueueFilter => status === "confirmed" ? "approved" : status === "approved" || status === "pending_review" || status === "needs_info" || status === "rejected" ? status : "pending_review";
const kindLabel = (kind: LeadRecord["kind"]) => kind === "installment" ? "Đăng ký trả góp" : kind === "deposit" ? "Đề xuất đặt cọc" : "Tư vấn mua xe";
const statusLabel = (lead: LeadRecord) => lead.status === "approved" && lead.kind !== "installment" ? "Đã duyệt" : labels[lead.status] ?? lead.status;
export function EmployeeWorkbench() {
  const [user, setUser] = useState<UserAccount | null>(null);
  const [leads, setLeads] = useState<LeadRecord[]>([]);
  const [vehicleNames, setVehicleNames] = useState<Record<string, string>>({});
  const [selectedId, setSelectedId] = useState("");
  const [activeFilter, setActiveFilter] = useState<QueueFilter>("pending_review");
  const [error, setError] = useState("");
  const [realtimeNotice, setRealtimeNotice] = useState("");
  const [loading, setLoading] = useState(true);
  const knownLeadIds = useRef<Set<string> | null>(null);
  async function refresh(showLoading = true) {
    const token = authApi.staffToken();
    if (!token) {
      setUser(null);
      setError("Phiên nhân viên chưa đăng nhập hoặc đã hết hạn. Vui lòng đăng nhập lại.");
      setLoading(false);
      return;
    }
    if (showLoading) setLoading(true);
    setError("");
    try {
      const [account, queue, vehicles] = await Promise.all([authApi.meWithToken(token), leadApi.queue(token), catalogApi.vehicles()]);
      if (account.role !== "staff") throw new Error("Tài khoản không có quyền nhân viên.");
      const nextLeadIds = new Set(queue.items.map(lead => lead.lead_id));
      if (knownLeadIds.current) {
        const newLeads = queue.items.filter(lead => !knownLeadIds.current?.has(lead.lead_id));
        if (newLeads.length) {
          const first = newLeads[0];
          const vehicleName = vehicles.find(vehicle => vehicle.id === first.vehicle_id)?.name ?? first.vehicle_id;
          const notice = newLeads.length === 1
            ? `Có yêu cầu mới từ ${first.customer_name || "khách hàng"} cho xe ${vehicleName}.`
            : `Có ${newLeads.length} yêu cầu mới đang chờ xử lý.`;
          setRealtimeNotice(notice);
          window.setTimeout(() => setRealtimeNotice(""), 6000);
        }
      }
      knownLeadIds.current = nextLeadIds;
      setUser(account); setLeads(queue.items); setVehicleNames(Object.fromEntries(vehicles.map(v => [v.id, v.name])));
      setSelectedId(current => current || queue.items[0]?.lead_id || "");
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Chưa tải được danh sách yêu cầu. Vui lòng thử lại."); }
    finally { if (showLoading) setLoading(false); }
  }
  useEffect(() => { void refresh(); }, []);
  useEffect(() => {
    const token = authApi.staffToken();
    if (!token) return;
    return connectNotificationsWs(token, notification => {
      if (notification.kind !== "lead_created") return;
      setRealtimeNotice(notification.message);
      window.setTimeout(() => setRealtimeNotice(""), 6000);
      void refresh(false);
    });
  }, []);
  useEffect(() => {
    const timer = window.setInterval(() => void refresh(false), 5000);
    return () => window.clearInterval(timer);
  }, []);
  const filteredLeads = leads.filter(lead => queueCategory(lead.status) === activeFilter);
  const selected = filteredLeads.find(lead => lead.lead_id === selectedId) ?? filteredLeads[0];
  async function review(status: "approved" | "rejected" | "confirmed" | "needs_info") {
    if (!selected) return;
    const token = authApi.staffToken();
    if (!token) { setError("Phiên nhân viên chưa đăng nhập hoặc đã hết hạn. Vui lòng đăng nhập lại."); return; }
    try { await leadApi.updateStatus(selected.lead_id, status, undefined, token); await refresh(); }
    catch (cause) { setError(cause instanceof Error ? cause.message : "Không cập nhật được yêu cầu."); }
  }
  if (loading) return <div className="container page compact-page" role="status">Đang tải hàng đợi…</div>;
  if (!user || user.role !== "staff") return <div className="container page compact-page"><div className="panel stack"><h1>Hàng đợi nhân viên</h1><p className="notice">{error}</p>{authApi.staffToken() ? <button className="button button-primary" onClick={() => void refresh()}>Thử tải lại</button> : <Link className="button button-primary" href="/staff/login">Đăng nhập nhân viên</Link>}</div></div>;
  return <div className="container page compact-page"><div className="panel stack">
    <div className="employee-section-head"><div><h1>Yêu cầu ({leads.length})</h1></div><button className="button button-secondary" type="button" onClick={() => void refresh()}>Tải lại</button></div>
    <nav className="employee-queue-tabs" aria-label="Lọc yêu cầu theo trạng thái">{queueTabs.map(tab => { const count = leads.filter(lead => queueCategory(lead.status) === tab.id).length; return <button key={tab.id} type="button" className={`employee-queue-tab ${activeFilter === tab.id ? "employee-queue-tab--active" : ""}`} aria-pressed={activeFilter === tab.id} onClick={() => setActiveFilter(tab.id)}>{tab.label}<span>{count}</span></button>; })}</nav>
    {!leads.length ? <div className="empty-state"><h2>Chưa có yêu cầu</h2><p>Yêu cầu khách gửi sẽ xuất hiện tại đây.</p></div> : !filteredLeads.length ? <div className="empty-state"><h2>Không có yêu cầu trong mục này</h2><p>Yêu cầu mới sẽ xuất hiện trong mục “Chờ xử lý”.</p></div> : <div className="employee-layout"><section className="employee-queue"><div className="employee-request-list">{filteredLeads.map(lead => <button type="button" key={lead.lead_id} className={`employee-request ${selected?.lead_id === lead.lead_id ? "employee-request--active" : ""}`} onClick={() => setSelectedId(lead.lead_id)}><span className="employee-request-top"><strong>{lead.lead_id.slice(0, 8)}</strong><span className="employee-request-kind">{kindLabel(lead.kind)}</span></span><span className="employee-request-vehicle">{vehicleNames[lead.vehicle_id] ?? lead.vehicle_id}</span><span className="microcopy">{statusLabel(lead)}</span></button>)}</div></section>
      {selected && <section className="employee-detail"><span className="eyebrow">{selected.lead_id}</span><h2>{vehicleNames[selected.vehicle_id] ?? selected.vehicle_id}</h2><dl className="employee-summary"><div><dt>Loại yêu cầu</dt><dd>{kindLabel(selected.kind)}</dd></div><div><dt>Trạng thái</dt><dd>{statusLabel(selected)}</dd></div><div><dt>Khách hàng</dt><dd>{selected.customer_name || "Chưa cung cấp"}</dd></div><div><dt>Điện thoại</dt><dd>{selected.customer_phone || "Chưa cung cấp"}</dd></div>{selected.kind !== "purchase_advice" && <div><dt>{selected.kind === "deposit" ? "Tiền đặt cọc đề xuất (chưa thu)" : "Khoản trả trước dự kiến"}</dt><dd>{formatVnd(selected.amount_vnd)}</dd></div>}{selected.kind === "installment" && <><div><dt>Kỳ hạn</dt><dd>{selected.months ? `${selected.months} tháng` : "Chưa có"}</dd></div><div><dt>Khoản trả hàng tháng dự kiến</dt><dd>{selected.estimated_monthly_payment_vnd ? formatVnd(selected.estimated_monthly_payment_vnd) : "Chưa có"}</dd></div></>}<div><dt>Điểm bán</dt><dd>{selected.preferred_branch_id || "Chưa chọn"}</dd></div><div className="employee-summary-wide"><dt>Tóm tắt</dt><dd>{selected.conversation_summary || "—"}</dd></div></dl>
      {selected.status === "pending_review" && <div className="cluster"><button className="button button-primary" onClick={() => void review(selected.kind === "deposit" ? "confirmed" : "approved")}>{selected.kind === "deposit" ? "Xác nhận tiếp nhận" : "Đồng ý sơ bộ"}</button><button className="button button-secondary" onClick={() => void review("needs_info")}>Cần bổ sung</button><button className="button button-ghost" onClick={() => void review("rejected")}>Từ chối</button></div>}</section>}
    </div>}
  </div>{error && <div className="employee-error-popup" role="alert"><p>{error}</p><button type="button" aria-label="Đóng thông báo" onClick={() => setError("")}>×</button></div>}{realtimeNotice && <div className="employee-live-notice" role="status"><p>{realtimeNotice}</p><button type="button" aria-label="Đóng thông báo" onClick={() => setRealtimeNotice("")}>×</button></div>}</div>;
}
