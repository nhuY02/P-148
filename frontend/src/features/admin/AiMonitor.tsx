"use client";

import { useEffect, useState } from "react";
import { requestProposedApi } from "@/services/proposed-api";

type Observation = { id: string; started_at: string | null; duration_ms: number | null;
  level: "DEFAULT" | "DEBUG" | "WARNING" | "ERROR"; tokens: number | null; cost_usd: number | null };
type Dashboard = { enabled: boolean; configured: boolean; state: "disabled" | "not_configured" | "connected" | "invalid_credentials" | "unavailable";
  environment: string; window_hours: number; limit: number; items: Observation[]; has_more: boolean };
const messages: Record<Dashboard["state"], string> = {
  disabled: "Chưa bật theo dõi AI. Cấu hình Langfuse ở backend để bắt đầu ghi nhận.",
  not_configured: "Chưa cấu hình đầy đủ Langfuse. Cần địa chỉ dịch vụ và cặp khóa API ở backend.",
  connected: "Đã kết nối Langfuse.",
  invalid_credentials: "Langfuse chưa chấp nhận khóa hoặc quyền truy cập. Kiểm tra cấu hình backend rồi tải lại.",
  unavailable: "Chưa tải được dữ liệu từ Langfuse. Chị thử tải lại sau; tính năng chat vẫn hoạt động độc lập.",
};
const count = (value: number) => value.toLocaleString("vi-VN");
const cost = (value: number | null) => value === null ? "Chưa có" : `${value.toLocaleString("vi-VN", { maximumFractionDigits: 6 })} USD`;

export function AiMonitor({ token, refresh }: { token: string; refresh: number }) {
  const [data, setData] = useState<Dashboard | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let active = true;
    setLoading(true); setError(""); setData(null);
    void requestProposedApi<Dashboard>("/admin/ai-monitoring", { token }).then(result => {
      if (active) setData(result);
    }).catch(cause => {
      if (active) setError(cause instanceof Error ? cause.message : "Chưa tải được dữ liệu theo dõi AI.");
    }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [token, refresh, attempt]);
  const items = data?.items ?? [];
  const durations = items.flatMap(item => item.duration_ms === null ? [] : [item.duration_ms]);
  const knownCosts = items.flatMap(item => item.cost_usd === null ? [] : [item.cost_usd]);
  return <section className="ai-monitor stack" aria-busy={loading}>
    <div className="admin-heading"><div><h2>Theo dõi hoạt động AI</h2><p className="microcopy">Dữ liệu vận hành từ Langfuse; không hiển thị nội dung chat hoặc thông tin liên hệ khách hàng.</p></div>
      <button className="button button-secondary" disabled={loading} onClick={() => setAttempt(value => value + 1)}>Tải lại dữ liệu AI</button></div>
    {loading && <p role="status">Đang tải dữ liệu theo dõi AI…</p>}
    {error && <p className="admin-error" role="alert">{error}</p>}
    {data && <>
      {data.state !== "connected" && <p role={data.state === "unavailable" || data.state === "invalid_credentials" ? "alert" : "status"}>{messages[data.state]}</p>}
      {data.state === "connected" && <>
        <p className="microcopy">Tối đa {data.limit} lượt gần đây trong {data.window_hours} giờ · Môi trường: {data.environment === "production" ? "Production" : data.environment === "development" ? "Phát triển" : "Kiểm thử"}. Các chỉ số bên dưới chỉ tính trên danh sách này{data.has_more ? "; còn dữ liệu khác ngoài danh sách" : ""}.</p>
        <div className="admin-stat-grid">
          <article className="admin-stat"><span>Lượt hiển thị</span><strong>{count(items.length)}</strong></article>
          <article className="admin-stat"><span>Lượt lỗi</span><strong>{count(items.filter(item => item.level === "ERROR").length)}</strong></article>
          <article className="admin-stat"><span>Cần xem lại</span><strong>{count(items.filter(item => item.level === "WARNING").length)}</strong></article>
          <article className="admin-stat"><span>Thời gian trung bình</span><strong>{durations.length ? `${(durations.reduce((a, b) => a + b, 0) / durations.length / 1000).toLocaleString("vi-VN", { maximumFractionDigits: 2 })} giây` : "Chưa có"}</strong></article>
          <article className="admin-stat"><span>Chi phí ước tính</span><strong>{cost(knownCosts.length ? knownCosts.reduce((a, b) => a + b, 0) : null)}</strong></article>
        </div>
        {!items.length ? <p>Chưa có lượt xử lý AI trong khoảng thời gian này. Sau khi cấu hình, dùng trang Tư vấn AI rồi tải lại; dữ liệu có thể cần một lúc để xuất hiện.</p> : <div className="admin-table-wrap"><table className="admin-table"><thead><tr><th>Thời điểm</th><th>Mã lượt</th><th>Trạng thái</th><th>Thời gian</th><th>Token đã ghi nhận</th><th>Chi phí ước tính</th></tr></thead><tbody>
          {items.map(item => <tr key={item.id}><td>{item.started_at ? new Date(item.started_at).toLocaleString("vi-VN", { timeZone: "Asia/Ho_Chi_Minh" }) : "Chưa có"}</td><td><span className="ai-observation-id" title={item.id}>{item.id.slice(0, 12)}</span></td><td>{item.level === "ERROR" ? "Lỗi" : item.level === "WARNING" ? "Cần xem lại" : "Hoàn tất"}</td><td>{item.duration_ms === null ? "Chưa có" : `${count(Math.round(item.duration_ms))} ms`}</td><td>{item.tokens === null ? "Chưa có" : count(item.tokens)}</td><td>{cost(item.cost_usd)}</td></tr>)}
        </tbody></table></div>}
        <p className="microcopy">Đã có thông tin chi phí cho {knownCosts.length}/{items.length} lượt hiển thị. Token là đơn vị mô hình dùng để xử lý văn bản. Thiếu thông tin sử dụng hoặc đơn giá sẽ hiện “Chưa có”, không coi là miễn phí. Chi phí ở đây là ước tính do backend ghi nhận.</p>
      </>}
    </>}
  </section>;
}
