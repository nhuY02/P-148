"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { authApi } from "@/services/auth-api";
import { ApiRequestError, requestProposedApi } from "@/services/proposed-api";
import { CreateAccountForm, type AdminAccount } from "./CreateAccountForm";
import { TrialMonitor } from "./TrialMonitor";
import { AiMonitor } from "./AiMonitor";
import { BusinessOverview } from "./BusinessOverview";
import { authPageHref, currentPage } from "@/services/login-return";

type Tab = "overview" | "logs" | "bugs" | "accounts" | "trial" | "ai";
type BugReport = { id: string; title: string; description: string; status: "open" | "in_progress" | "resolved"; reporter: string; created_at: string };
type AuditLog = { id: string; actor: string; action: string; target_type: string; target_id?: string | null; details?: string | null; created_at: string };

const labels: Record<Tab, string> = { overview: "Tổng quan", ai: "Theo dõi AI", trial: "Theo dõi dùng thử", logs: "Nhật ký", bugs: "Báo lỗi", accounts: "Tài khoản & phân quyền" };
const statusLabels = { open: "Mới", in_progress: "Đang xử lý", resolved: "Đã xử lý" };
const auditLabels: Record<string, string> = {
  customer_registered: "Khách hàng đăng ký tài khoản", account_created: "Tạo tài khoản",
  account_permissions_changed: "Đổi quyền hoặc trạng thái tài khoản", password_changed: "Đổi mật khẩu",
  lead_created: "Gửi yêu cầu mua xe", lead_status_changed: "Cập nhật yêu cầu mua xe",
  notification_read: "Đọc thông báo", notifications_read: "Đọc thông báo",
  bug_report_created: "Gửi báo lỗi", bug_report_status_changed: "Cập nhật báo lỗi",
};
const auditSubjects: Record<string, string> = { user: "Tài khoản", lead: "Yêu cầu mua xe", bug_report: "Báo lỗi", notification: "Thông báo" };
const detailLabels: Record<string, string> = { customer: "Khách hàng", staff: "Nhân viên", admin: "Quản trị viên",
  pending_review: "Chờ xử lý", approved: "Đồng ý sơ bộ", rejected: "Từ chối", confirmed: "Đã xác nhận", needs_info: "Cần bổ sung thông tin" };
function auditDetails(details?: string | null) {
  if (!details) return "—";
  if (detailLabels[details]) return detailLabels[details];
  try {
    const parsed = JSON.parse(details) as {role?: string; is_active?: boolean};
    const parts = [];
    if (parsed.role) parts.push(`Vai trò: ${detailLabels[parsed.role] ?? "đã cập nhật"}`);
    if (typeof parsed.is_active === "boolean") parts.push(`Trạng thái: ${parsed.is_active ? "Đang hoạt động" : "Đã vô hiệu hóa"}`);
    return parts.join(" · ") || "Đã ghi nhận thay đổi.";
  } catch { return details.replace(/^installment\b/, "Đăng ký trả góp").replace(/^deposit\b/, "Đề xuất đặt cọc").replace(/^purchase_advice\b/, "Tư vấn mua xe"); }
}

export function AdminView() {
  const router = useRouter();
  const [tab, setTab] = useState<Tab>("overview");
  const [ready, setReady] = useState(false);
  const [error, setError] = useState("");
  const [overview, setOverview] = useState<Record<string, number> | null>(null);
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [bugs, setBugs] = useState<BugReport[]>([]);
  const [accounts, setAccounts] = useState<AdminAccount[]>([]);
  const [creatingAccount, setCreatingAccount] = useState(false);
  const [accountNotice, setAccountNotice] = useState("");
  const [trialRefresh, setTrialRefresh] = useState(0);
  const [aiRefresh, setAiRefresh] = useState(0);
  const [overviewRefresh, setOverviewRefresh] = useState(0);
  const [accountsLoading, setAccountsLoading] = useState(false);
  const accountRequest = useRef(0);
  const token = authApi.adminToken();

  async function load(selected = tab) {
    if (!token) return;
    const requestId = selected === "accounts" ? ++accountRequest.current : 0;
    setError("");
    if (selected === "trial") { setTrialRefresh(value => value + 1); return; }
    if (selected === "ai") { setAiRefresh(value => value + 1); return; }
    if (selected === "accounts") setAccountsLoading(true);
    try {
      if (selected === "overview") {
        setOverviewRefresh(value => value + 1);
        setOverview(await requestProposedApi<Record<string, number>>("/admin/overview", { token }));
      }
      if (selected === "logs") setLogs((await requestProposedApi<{ items: AuditLog[] }>("/admin/logs", { token })).items);
      if (selected === "bugs") setBugs((await requestProposedApi<{ items: BugReport[] }>("/admin/bug-reports", { token })).items);
      if (selected === "accounts") {
        const result = await requestProposedApi<{ items: AdminAccount[] }>("/admin/accounts", { token });
        if (requestId === accountRequest.current) setAccounts(result.items);
      }
    } catch (cause) {
      const message = cause instanceof Error ? cause.message : "Không tải được dữ liệu quản trị.";
      setError(message);
      if (cause instanceof ApiRequestError && cause.status === 401) router.replace(authPageHref("/admin/login", currentPage()));
    } finally { if (selected === "accounts" && requestId === accountRequest.current) setAccountsLoading(false); }
  }

  useEffect(() => {
    if (!token) { router.replace(authPageHref("/admin/login", currentPage())); return; }
    authApi.meWithToken(token).then(user => {
      if (user.role !== "admin") { router.replace("/staff"); return; }
      setReady(true);
      void load("overview");
    }).catch(cause => {
      setError(cause instanceof Error ? cause.message : "Không xác minh được phiên quản trị. Vui lòng tải lại.");
      if (cause instanceof ApiRequestError && cause.status === 401) router.replace(authPageHref("/admin/login", currentPage()));
    });
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function setBugStatus(id: string, status: BugReport["status"]) {
    try { await requestProposedApi(`/admin/bug-reports/${encodeURIComponent(id)}`, { method: "PATCH", body: { status }, token }); await load("bugs"); }
    catch (cause) { setError(cause instanceof Error ? cause.message : "Không cập nhật được báo lỗi."); }
  }

  async function updateAccount(account: AdminAccount, body: { role?: AdminAccount["role"]; is_active?: boolean }) {
    try { await requestProposedApi(`/admin/accounts/${encodeURIComponent(account.id)}`, { method: "PATCH", body, token }); await load("accounts"); }
    catch (cause) { setError(cause instanceof Error ? cause.message : "Không cập nhật được tài khoản."); }
  }

  return <section className="container admin-page">
    <div className="admin-heading"><div><h1>Trang Admin</h1></div><div className="admin-heading-links"><Link href="/staff/login">Khu vực nhân viên</Link><button className="button button-secondary" onClick={() => void load()}>Tải lại</button></div></div>
    <nav className="admin-tabs" aria-label="Mục quản trị">{(Object.keys(labels) as Tab[]).map(key => <button key={key} className={tab === key ? "active" : ""} onClick={() => { setTab(key); void load(key); }}>{labels[key]}</button>)}</nav>
    {error && <p className="admin-error" role="alert">{error}</p>}
    {!ready ? <p>Đang xác minh quyền quản trị…</p> : <>
      {tab === "trial" && token && <TrialMonitor token={token} refresh={trialRefresh} />}
      {tab === "ai" && token && <AiMonitor token={token} refresh={aiRefresh} />}
      {tab === "overview" && token && <>
        <BusinessOverview token={token} refresh={overviewRefresh} />
        <section className="business-system-summary stack"><h2>Thông tin hệ thống hiện tại</h2><p className="microcopy">Các số liệu dưới đây là tổng hiện tại, không phụ thuộc bộ lọc ngày phía trên. Tài khoản được bật không có nghĩa đang trực tuyến.</p>
          <div className="admin-stat-grid">{Object.entries({ "Tài khoản": "users", "Nhân viên được bật": "staff", "Quản trị viên được bật": "admins", "Yêu cầu chờ xử lý": "leads_waiting", "Báo lỗi chưa hoàn tất": "bug_reports_open" }).map(([label, key]) => <article className="admin-stat" key={key}><span>{label}</span><strong>{overview?.[key] ?? "—"}</strong></article>)}</div>
        </section>
      </>}
      {tab === "logs" && <div className="admin-table-wrap"><table className="admin-table"><thead><tr><th>Thời gian (Việt Nam)</th><th>Người thực hiện</th><th>Thao tác</th><th>Đối tượng</th><th>Chi tiết</th></tr></thead><tbody>{logs.map(row => <tr key={row.id}><td>{new Date(row.created_at).toLocaleString("vi-VN", { timeZone: "Asia/Ho_Chi_Minh" })}</td><td>{row.actor}</td><td>{auditLabels[row.action] ?? "Thao tác hệ thống"}</td><td>{auditSubjects[row.target_type] ?? "Nội dung liên quan"}{row.target_id ? ` · ${row.target_id}` : ""}</td><td>{auditDetails(row.details)}</td></tr>)}{!logs.length && <tr><td colSpan={5}>Chưa có nhật ký thao tác quản trị.</td></tr>}</tbody></table></div>}
      {tab === "bugs" && <div className="admin-report-list">{bugs.map(bug => <article className="admin-report" key={bug.id}><div><h2>{bug.title}</h2><p>{bug.description}</p><small>{bug.reporter} · {new Date(bug.created_at).toLocaleString("vi-VN")}</small></div><label>Trạng thái<select className="input report-status-select" data-status={bug.status} value={bug.status} onChange={event => void setBugStatus(bug.id, event.target.value as BugReport["status"])}>{Object.entries(statusLabels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label></article>)}{!bugs.length && <p>Chưa có báo lỗi nào.</p>}</div>}
      {tab === "accounts" && <>
        <div className="admin-heading admin-accounts-heading"><h2>Tài khoản & phân quyền</h2>{!creatingAccount && <button className="button button-primary" disabled={accountsLoading} onClick={() => { setAccountNotice(""); setCreatingAccount(true); }}>Tạo tài khoản</button>}</div>
        {accountNotice && <p className="notice" role="status">{accountNotice}</p>}
        {creatingAccount && token && <CreateAccountForm token={token} onCancel={() => setCreatingAccount(false)} onCreated={account => {
          accountRequest.current++; setAccountsLoading(false);
          setAccounts(current => [account, ...current.filter(item => item.id !== account.id)]);
          setAccountNotice(`Đã tạo tài khoản ${account.role === "staff" ? "nhân viên" : "quản trị viên"}: ${account.email}.`);
          setCreatingAccount(false);
        }} />}
        {accountsLoading && <p role="status">Đang tải tài khoản…</p>}
        <div className="admin-table-wrap"><table className="admin-table"><thead><tr><th>Tài khoản</th><th>Vai trò</th><th>Trạng thái</th><th>Thao tác</th></tr></thead><tbody>{accounts.map(account => <tr key={account.id}><td>{account.full_name || "—"}<br /><small>{account.email}</small></td><td><select className="input" aria-label={`Vai trò của ${account.email}`} value={account.role} onChange={event => void updateAccount(account, { role: event.target.value as AdminAccount["role"] })}><option value="customer">Khách hàng</option><option value="staff">Nhân viên</option><option value="admin">Admin</option></select></td><td>{account.is_active ? "Hoạt động" : "Đã khóa"}</td><td><button className="button button-secondary admin-account-status-button" disabled={account.id === undefined} onClick={() => void updateAccount(account, { is_active: !account.is_active })}>{account.is_active ? "Vô hiệu hóa" : "Kích hoạt"}</button></td></tr>)}{!accountsLoading && !accounts.length && <tr><td colSpan={4}>Chưa tải được tài khoản. Chọn Tải lại để thử lại.</td></tr>}</tbody></table></div>
      </>}
    </>}
  </section>;
}
