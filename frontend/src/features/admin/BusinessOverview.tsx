"use client";

import { useEffect, useRef, useState } from "react";
import { requestProposedApi } from "@/services/proposed-api";

type Kind = "deposit" | "installment" | "purchase_advice" | "other";
type Daily = Record<Kind, number> & { date: string; total: number };
export type BusinessReport = {
  start_date: string; end_date: string; timezone: string; generated_at: string;
  summary: Record<Kind, number> & { requests: number; customers: number };
  daily: Daily[]; statuses: { status: string; count: number }[];
  vehicles: { vehicle_id: string; name: string; count: number }[]; other_vehicle_requests: number;
};
const kinds: { key: Kind; label: string }[] = [
  { key: "deposit", label: "Đặt cọc" }, { key: "installment", label: "Trả góp" },
  { key: "purchase_advice", label: "Tư vấn mua xe" }, { key: "other", label: "Khác" },
];
const statuses: Record<string, string> = { pending_review: "Chờ xử lý", needs_info: "Cần bổ sung",
  confirmed: "Đã tiếp nhận", approved: "Đồng ý sơ bộ / đã duyệt", rejected: "Đã từ chối", other: "Khác" };
const count = (value: number) => value.toLocaleString("vi-VN");
function shortDate(value: string) { const [, month, day] = value.split("-"); return `${day}/${month}`; }
function fullDate(value: string) { const [year, month, day] = value.split("-"); return `${day}/${month}/${year}`; }

function DailyChart({ rows, series }: { rows: Daily[]; series: typeof kinds }) {
  const container = useRef<HTMLDivElement>(null);
  const [availableWidth, setAvailableWidth] = useState(600);
  useEffect(() => {
    const element = container.current;
    if (!element) return;
    const observer = new ResizeObserver(([entry]) => setAvailableWidth(Math.floor(entry.contentRect.width)));
    observer.observe(element);
    return () => observer.disconnect();
  }, []);
  const max = Math.max(1, ...rows.map(row => row.total));
  const width = Math.max(600, availableWidth, rows.length * 22 + 70), height = 230, baseline = 190;
  const step = (width - 70) / rows.length;
  return <>
    <div className="business-legend">{series.map(item => <span key={item.key}><i className={`business-dot business-kind-${item.key}`} />{item.label}</span>)}</div>
    <div ref={container} className="business-chart-scroll" tabIndex={0} role="region" aria-label="Biểu đồ yêu cầu theo ngày, có thể cuộn ngang">
      <svg className="business-daily-chart" width={width} height={height} viewBox={`0 0 ${width} ${height}`} role="img" aria-label={`Số yêu cầu theo ngày từ ${fullDate(rows[0].date)} đến ${fullDate(rows[rows.length - 1].date)}. Mở Xem số liệu theo ngày để đọc chi tiết.`}>
        {[...new Set([0, Math.ceil(max / 2), max])].map(value => <g key={value}><line className="business-grid-line" x1={48} x2={width - 10} y1={baseline - value / max * 160} y2={baseline - value / max * 160} /><text className="business-axis-text" x={40} y={baseline - value / max * 160 + 4} textAnchor="end">{count(value)}</text></g>)}
        {rows.map((row, index) => {
          let accumulated = 0;
          return <g key={row.date}>
            <title>{fullDate(row.date)}: {row.total} yêu cầu. {series.map(item => `${item.label}: ${row[item.key]}`).join("; ")}</title>
            {series.map(item => {
              const value = row[item.key], barHeight = value / max * 160;
              accumulated += barHeight;
              return <rect className={`business-kind-${item.key}`} key={item.key} x={52 + index * step} y={baseline - accumulated} width={Math.max(3, step - 6)} height={barHeight} />;
            })}
            {(index % Math.max(1, Math.ceil(rows.length / 12)) === 0 || index === rows.length - 1) && <text className="business-axis-text" x={52 + index * step + (step - 6) / 2} y={baseline + 22} textAnchor="middle">{shortDate(row.date)}</text>}
          </g>;
        })}
      </svg>
    </div>
    <p className="microcopy">Vuốt hoặc cuộn ngang nếu biểu đồ chưa hiện hết các ngày; mở bảng bên dưới để xem số liệu chi tiết.</p>
    <details className="business-data-details"><summary>Xem số liệu theo ngày</summary><div className="admin-table-wrap"><table className="admin-table"><caption className="sr-only">Số yêu cầu theo ngày, giờ Việt Nam</caption><thead><tr><th>Ngày</th>{series.map(item => <th key={item.key}>{item.label}</th>)}<th>Tổng</th></tr></thead><tbody>{rows.map(row => <tr key={row.date}><td>{fullDate(row.date)}</td>{series.map(item => <td key={item.key}>{count(row[item.key])}</td>)}<td>{count(row.total)}</td></tr>)}</tbody></table></div></details>
  </>;
}

function Bars({ rows, total, variant }: { rows: { id: string; label: string; value: number }[]; total: number; variant: "status" | "vehicle" }) {
  const max = Math.max(1, total);
  return <ul className="business-bars">{rows.map(row => <li key={row.id}>
    <div className="business-bar-heading"><span>{row.label}</span><strong>{count(row.value)} <small>({total ? Math.round(row.value / total * 100) : 0}%)</small></strong></div>
    <div className="business-bar-track" aria-hidden="true"><div className={`business-bar-fill business-${variant}-${row.id}`} style={{ width: `${row.value / max * 100}%` }} /></div>
  </li>)}</ul>;
}

export function BusinessOverview({ token, refresh }: { token: string; refresh: number }) {
  const [period, setPeriod] = useState("30");
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [query, setQuery] = useState("days=30");
  const [report, setReport] = useState<BusinessReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [filterError, setFilterError] = useState("");
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let active = true;
    setLoading(true); setError(""); setReport(null);
    void requestProposedApi<BusinessReport>(`/admin/business-overview?${query}`, { token }).then(value => {
      if (active) setReport(value);
    }).catch(cause => {
      if (active) setError(cause instanceof Error ? cause.message : "Chưa tải được thống kê nghiệp vụ.");
    }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [token, query, refresh, attempt]);
  function apply() {
    setFilterError("");
    if (period !== "custom") { setQuery(`days=${period}`); setAttempt(value => value + 1); return; }
    if (!start || !end) { setFilterError("Chị chọn đầy đủ ngày bắt đầu và ngày kết thúc nhé."); return; }
    const span = (Date.parse(end) - Date.parse(start)) / 86400000 + 1;
    if (!Number.isFinite(span) || span < 1 || span > 366) { setFilterError("Ngày kết thúc phải từ ngày bắt đầu; tối đa 366 ngày."); return; }
    setQuery(new URLSearchParams({ start_date: start, end_date: end }).toString());
    setAttempt(value => value + 1);
  }
  const series = kinds.filter(item => item.key !== "other" || (report?.summary.other ?? 0) > 0);
  return <section className="business-overview stack">
    <div className="business-heading"><div><h2>Tổng quan yêu cầu mua xe</h2><p>Thống kê các hồ sơ đã gửi, gồm đặt cọc, trả góp và tư vấn mua xe.</p></div></div>
    <form className="business-filters" onSubmit={event => { event.preventDefault(); apply(); }}>
      <label>Khoảng thời gian<select aria-label="Khoảng thời gian" className="input" value={period} onChange={event => { setPeriod(event.target.value); setFilterError(""); }}><option value="7">7 ngày gần nhất</option><option value="30">30 ngày gần nhất</option><option value="custom">Chọn khoảng ngày</option></select></label>
      {period === "custom" && <><label>Từ ngày<input className="input" type="date" value={start} onChange={event => setStart(event.target.value)} /></label><label>Đến ngày<input className="input" type="date" value={end} onChange={event => setEnd(event.target.value)} /></label></>}
      <button className="button button-primary" type="submit">Xem thống kê</button>
    </form>
    {filterError && <p className="field-error" role="alert">{filterError} Bộ lọc này chưa được áp dụng.</p>}
    {loading && <p role="status">Đang tải thống kê…</p>}
    {error && <p className="admin-error" role="alert">{error} <button className="button button-secondary" onClick={() => setAttempt(value => value + 1)}>Thử lại thống kê</button></p>}
    {report && <div className="business-report stack" aria-live="polite">
      <p className="business-range">Đang xem: <strong>{fullDate(report.start_date)} – {fullDate(report.end_date)}</strong> · Ngày theo giờ Việt Nam.</p>
      <div className="admin-stat-grid business-stats">{[
        ["Tổng yêu cầu", report.summary.requests], ["Yêu cầu đặt cọc", report.summary.deposit],
        ["Yêu cầu trả góp", report.summary.installment], ["Tư vấn mua xe", report.summary.purchase_advice],
        ["Khách gửi yêu cầu", report.summary.customers],
      ].map(([label, value]) => <article className="admin-stat" key={label}><span>{label}</span><strong>{count(Number(value))}</strong></article>)}</div>
      <p className="microcopy">Mỗi hồ sơ được tính một yêu cầu; một khách có thể gửi nhiều hồ sơ. “Khách gửi yêu cầu” đếm tài khoản khách không trùng trong khoảng đã chọn.</p>
      {!report.summary.requests && <p className="business-empty" role="status">Chưa có yêu cầu trong khoảng ngày này. Chị có thể chọn khoảng ngày khác để xem dữ liệu.</p>}
      <div className="business-chart-grid">
        <article className="business-chart-card business-chart-wide"><h3>Yêu cầu theo ngày</h3><p>Số hồ sơ mới được gửi mỗi ngày; ngày không phát sinh được tính là 0.</p><DailyChart rows={report.daily} series={series} /></article>
        <article className="business-chart-card"><h3>Tình trạng hồ sơ</h3><p>Trạng thái hiện tại của hồ sơ tạo trong khoảng đã chọn.</p><Bars total={report.summary.requests} variant="status" rows={report.statuses.map(item => ({ id: item.status, label: statuses[item.status] ?? "Khác", value: item.count }))} /><small>Tỷ lệ tính trên tổng yêu cầu trong khoảng chọn, làm tròn đến phần trăm.</small></article>
        <article className="business-chart-card"><h3>Mẫu xe được quan tâm</h3><p>Top 5 mẫu xe theo số hồ sơ gửi về từng xe.</p>{report.vehicles.length ? <Bars total={report.summary.requests} variant="vehicle" rows={report.vehicles.map(item => ({ id: item.vehicle_id, label: item.name, value: item.count }))} /> : <p>Chưa có dữ liệu mẫu xe trong khoảng này.</p>}{report.other_vehicle_requests > 0 && <small>Các mẫu xe khác: {count(report.other_vehicle_requests)} yêu cầu.</small>}<small>Số yêu cầu không phải số xe đã bán hoặc số khách duy nhất.</small></article>
      </div>
      <p className="business-data-note">Nguồn: hồ sơ lưu trong hệ thống. Chấp thuận sơ bộ hoặc tiếp nhận hồ sơ chưa phải mua xe thành công; hệ thống hiện chưa thống kê số xe bán và doanh thu.</p>
    </div>}
  </section>;
}
