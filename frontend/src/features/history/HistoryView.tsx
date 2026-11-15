"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { formatVnd } from "@/lib/format";
import { authApi, type LeadRecord } from "@/services/auth-api";
import { loadAccountData, readCachedAccountData } from "./account-data-cache";
import { ReturnToLink } from "@/shared/ui/ReturnToLink";

type HistoryTab = "requested" | "feedback";

const statusText: Record<string, string> = {
  pending_review: "Chờ nhân viên",
  approved: "Đồng ý sơ bộ",
  rejected: "Đã từ chối",
  confirmed: "Đã xác nhận",
  needs_info: "Cần bổ sung",
};
const leadStatusText = (lead: LeadRecord) => {
  if (lead.status === "approved" && lead.kind === "installment") return "Đồng ý sơ bộ";
  if (lead.status === "approved") return "Đồng ý";
  if (lead.status === "confirmed") return "Đã xác nhận tiếp nhận";
  return statusText[lead.status] ?? lead.status;
};

const responseDescription = (lead: LeadRecord) => {
  if (lead.status === "approved" && lead.kind === "installment") return "Nhân viên đồng ý sơ bộ. Đây chưa phải phê duyệt tín dụng.";
  if (lead.status === "approved") return "Nhân viên đã đồng ý với yêu cầu của bạn.";
  if (lead.status === "needs_info") return "Nhân viên cần bạn bổ sung thông tin.";
  if (lead.status === "rejected") return "Nhân viên đã từ chối yêu cầu.";
  if (lead.status === "confirmed") return "Nhân viên đã xác nhận tiếp nhận đề xuất đặt cọc; chưa thu tiền và chưa xác nhận giao dịch.";
  return "Yêu cầu đã gửi, đang chờ nhân viên phản hồi.";
};

export function HistoryView() {
  const searchParams = useSearchParams();
  const routeTab: HistoryTab = searchParams.get("tab") === "feedback" ? "feedback" : "requested";
  const [initialData] = useState(readCachedAccountData);
  const [leads, setLeads] = useState<LeadRecord[]>(initialData?.leads ?? []);
  const [vehicleNames, setVehicleNames] = useState<Record<string, string>>(initialData?.vehicleNames ?? {});
  const [activeTab, setActiveTab] = useState<HistoryTab>("requested");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const refreshHistory = () => {
      if (!authApi.token()) {
        setError("Đăng nhập để xem lịch sử yêu cầu của bạn.");
        setLoading(false);
        return;
      }
      setLoading(true);
      setError("");
      void loadAccountData(true)
        .then(data => {
          setLeads(data.leads);
          setVehicleNames(data.vehicleNames);
        })
        .catch(cause => setError(cause instanceof Error ? cause.message : "Không tải được lịch sử yêu cầu."))
        .finally(() => setLoading(false));
    };
    const handleShowHistoryTab = (event: Event) => {
      const tab = (event as CustomEvent<{ tab?: HistoryTab }>).detail?.tab;
      if (tab !== "requested" && tab !== "feedback") return;
      setActiveTab(tab);
      refreshHistory();
    };
    window.addEventListener("dai:show-history-tab", handleShowHistoryTab);
    refreshHistory();
    return () => window.removeEventListener("dai:show-history-tab", handleShowHistoryTab);
  }, []);

  useEffect(() => {
    setActiveTab(routeTab);
  }, [routeTab]);

  const requestedLeads = leads.filter(lead => lead.status === "pending_review");
  const responseLeads = leads.filter(lead => lead.status !== "pending_review");
  const visibleLeads = activeTab === "requested" ? requestedLeads : responseLeads;

  return (
    <section className="history-page" data-account-ready={!loading} aria-busy={loading}>
      <div className="container history-panel">
        <h1>Lịch sử yêu cầu</h1>
        {error && (
          <div className="history-message" role="alert">
            <p>{error}</p>
            {!authApi.token() && <ReturnToLink className="button button-primary">Đăng nhập</ReturnToLink>}
          </div>
        )}
        {loading ? (
          <div className="history-loading" role="status">
            <span>Đang tải lịch sử…</span>
            <i /><i /><i />
          </div>
        ) : !error && leads.length === 0 ? (
          <p className="history-empty">Bạn chưa có yêu cầu nào.</p>
        ) : !error ? (
          <>
          <nav className="history-tabs" aria-label="Lịch sử yêu cầu">
            <button type="button" className={activeTab === "requested" ? "history-tab history-tab--active" : "history-tab"} aria-pressed={activeTab === "requested"} onClick={() => setActiveTab("requested")}>Đã yêu cầu <span>{requestedLeads.length}</span></button>
            <button type="button" className={activeTab === "feedback" ? "history-tab history-tab--active" : "history-tab"} aria-pressed={activeTab === "feedback"} onClick={() => setActiveTab("feedback")}>Phản hồi <span>{responseLeads.length}</span></button>
          </nav>
          {!visibleLeads.length ? <p className="history-empty">{activeTab === "requested" ? "Không còn yêu cầu nào đang chờ nhân viên." : "Nhân viên chưa phản hồi yêu cầu nào."}</p> : <div className="history-records">
            {visibleLeads.map(lead => (
              <article key={lead.lead_id}>
                <div>
                  <span className="eyebrow">{lead.kind === "installment" ? "Đăng ký trả góp" : lead.kind === "deposit" ? "Đề xuất đặt cọc" : "Tư vấn mua xe"}</span>
                  <h2>{vehicleNames[lead.vehicle_id] ?? lead.vehicle_id}</h2>
                  <p>{lead.lead_id}</p>
                </div>
                <div className="history-record-meta">
                  <strong className={`history-status history-status--${lead.status}`}>{leadStatusText(lead)}</strong>
                  <span className="history-response-description">{responseDescription(lead)}</span>
                  {lead.review_note && <span className="history-review-note">Ghi chú của nhân viên: {lead.review_note}</span>}
                  {lead.kind === "installment" && <span>Trả trước dự kiến: {formatVnd(lead.amount_vnd)}</span>}
                  {lead.kind === "deposit" && <span>Đề xuất đặt cọc: {formatVnd(lead.amount_vnd)} · chưa thu tiền</span>}
                  <time dateTime={lead.created_at}>{new Date(lead.created_at).toLocaleDateString("vi-VN")}</time>
                </div>
              </article>
            ))}
          </div>}
          </>
        ) : null}
      </div>
    </section>
  );
}
