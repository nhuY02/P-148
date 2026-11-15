"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { requestProposedApi } from "@/services/proposed-api";

const eventLabels: Record<string, string> = {
  home_view: "Trang chủ", advisor_view: "Mở tư vấn AI", vehicles_view: "Danh mục xe", vehicle_view: "Chi tiết xe",
  cost_view: "Mở ước tính chi phí", installment_view: "Mở mô phỏng trả góp", stores_view: "Tìm cửa hàng",
  deposit_view: "Mở yêu cầu mua xe", compare_view: "Mở so sánh xe", chat_completed: "Đã nhận phản hồi AI",
  chat_failed: "Lượt chat gặp lỗi", cost_completed: "Đã nhận ước tính chi phí", cost_failed: "Ước tính chi phí gặp lỗi",
  installment_completed: "Đã nhận mô phỏng trả góp", installment_failed: "Mô phỏng trả góp gặp lỗi",
};
type Participant = { user_id: string; email: string; name?: string; active: boolean; enrolled_at: string; events: number; last_seen: string | null; active_days: number; requests: number };
type Report = {
  start: string; end: string; page: number; page_size: number; total: number;
  summary: { enrolled: number; tracking: number; used: number; returned: number; requests: number; feedback: number; open_feedback: number; average_rating: number | null };
  features: { name: string; events: number; users: number }[]; participants: Participant[];
};
type FeedbackStatus = "open" | "in_progress" | "resolved";
type Feedback = { id: string; email: string; category: "bug" | "feedback"; message: string; rating: number | null; status: FeedbackStatus; created_at: string };
type FeedbackPage = { total: number; page_size: number; items: Feedback[] };
type Detail = { total: number; limit: number; items: { id: string; name: string; created_at: string }[] };
const statuses = { open: "Mới", in_progress: "Đang xử lý", resolved: "Đã xử lý" };
const date = (value: string) => new Date(value).toLocaleString("vi-VN", { timeZone: "Asia/Ho_Chi_Minh" });

export function TrialMonitor({ token, refresh = 0 }: { token: string; refresh?: number }) {
  const [days, setDays] = useState(7);
  const [page, setPage] = useState(1);
  const [feedbackPage, setFeedbackPage] = useState(1);
  const [report, setReport] = useState<Report>();
  const [feedback, setFeedback] = useState<FeedbackPage>();
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [selected, setSelected] = useState<Participant>();
  const [detail, setDetail] = useState<Detail>();
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState("");
  const sequence = useRef(0);
  const detailSequence = useRef(0);

  const load = useCallback(async () => {
    const id = ++sequence.current;
    setLoading(true); setError("");
    try {
      const [nextReport, nextFeedback] = await Promise.all([
        requestProposedApi<Report>(`/admin/trial/report?days=${days}&page=${page}`, { token }),
        requestProposedApi<FeedbackPage>(`/admin/trial/feedback?days=${days}&page=${feedbackPage}`, { token }),
      ]);
      if (id === sequence.current) { setReport(nextReport); setFeedback(nextFeedback); }
    } catch (cause) { if (id === sequence.current) setError(cause instanceof Error ? cause.message : "Không tải được dữ liệu dùng thử."); }
    finally { if (id === sequence.current) setLoading(false); }
  }, [token, days, page, feedbackPage, refresh]);
  useEffect(() => { void load(); return () => { sequence.current++; }; }, [load]);
  useEffect(() => () => { detailSequence.current++; }, []);

  async function enrollment(target: string, active: boolean) {
    if (busy) return;
    setBusy(true); setNotice(""); setError("");
    try {
      await requestProposedApi("/admin/trial/participants", { method: "POST", token, body: { email: target, active } });
      setNotice(active ? "Đã bật ghi nhận dùng thử cho tài khoản." : "Đã tạm dừng ghi nhận; lịch sử vẫn được giữ."); await load();
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Không cập nhật được người dùng thử."); }
    finally { setBusy(false); }
  }
  async function changeStatus(id: string, status: FeedbackStatus) {
    if (busy) return;
    setBusy(true); setError("");
    try { await requestProposedApi(`/admin/trial/feedback/${id}`, { method: "PATCH", token, body: { status } }); await load(); }
    catch (cause) { setError(cause instanceof Error ? cause.message : "Không cập nhật được trạng thái."); }
    finally { setBusy(false); }
  }
  async function showDetail(person: Participant) {
    const id = ++detailSequence.current;
    setSelected(person); setDetail(undefined); setDetailError(""); setDetailLoading(true);
    try {
      const result = await requestProposedApi<Detail>(`/admin/trial/participants/${encodeURIComponent(person.user_id)}?days=${days}`, { token });
      if (id === detailSequence.current) setDetail(result);
    } catch (cause) { if (id === detailSequence.current) setDetailError(cause instanceof Error ? cause.message : "Không tải được hoạt động."); }
    finally { if (id === detailSequence.current) setDetailLoading(false); }
  }

  return <div className="trial-monitor page-wrapper">
    <div className="admin-heading page-header"><div><h2>Theo dõi dùng thử</h2><p>Tài khoản khách mới đăng ký được tự động ghi nhận. Xem hoạt động và xử lý góp ý tại đây.</p></div>
      <div className="trial-toolbar"><label>Khoảng thời gian<select className="input" value={days} disabled={busy} onChange={e => {
        setDays(Number(e.target.value)); setPage(1); setFeedbackPage(1); setSelected(undefined); detailSequence.current++;
      }}><option value={7}>7 ngày gần nhất</option><option value={30}>30 ngày gần nhất</option><option value={90}>90 ngày gần nhất</option></select></label>
      <button type="button" className="button button-secondary" disabled={loading || busy} onClick={() => void load()}>Tải lại số liệu</button></div>
    </div>
    {error && <p className="admin-error" role="alert">{error} <button type="button" className="button button-secondary" onClick={() => void load()}>Thử tải lại</button></p>}
    {notice && <p className="notice" role="status">{notice}</p>}
    {loading && <p role="status">Đang tải số liệu dùng thử…</p>}
    {report && <div className="page-body" aria-busy={loading}>
      <p className="trial-data-note">Dữ liệu từ {date(report.start)} đến {date(report.end)} (giờ Việt Nam). Khách mới đăng ký tự động xuất hiện trong danh sách; không gồm khách ẩn danh, nhân viên và admin.</p>
      <div className="admin-stat-grid">
        <article className="admin-stat card"><span>Đã tham gia</span><strong>{report.summary.enrolled}</strong><small>{report.summary.tracking} tài khoản đang bật ghi nhận</small></article>
        <article className="admin-stat card"><span>Đã sử dụng</span><strong>{report.summary.used}</strong><small>Có ít nhất một sự kiện trong khoảng chọn</small></article>
        <article className="admin-stat card"><span>Có quay lại</span><strong>{report.summary.returned}</strong><small>Hoạt động trên ít nhất hai ngày hoạt động (tính theo giờ quốc tế) trong khoảng chọn</small></article>
        <article className="admin-stat card"><span>Yêu cầu đã gửi</span><strong>{report.summary.requests}</strong><small>Đã lưu trong hệ thống, từ khi tham gia và trong khoảng chọn</small></article>
        <article className="admin-stat card"><span>Phản hồi dùng thử</span><strong>{report.summary.feedback}</strong><small>{report.summary.open_feedback} phản hồi chưa xử lý xong</small></article>
        <article className="admin-stat card"><span>Mức hài lòng</span><strong>{report.summary.average_rating === null ? "—" : `${report.summary.average_rating} / 5`}</strong><small>Trung bình phản hồi có đánh giá; mỗi phản hồi là một lượt</small></article>
      </div>
      <section className="card admin-form-card"><h3>Chức năng đã thử</h3><p>Lượt mở trang và kết quả thao tác được thống kê riêng. Các bước có thể dùng độc lập; chưa dùng một chức năng không đồng nghĩa gặp lỗi.</p>
        <div className="admin-table-wrap"><table className="admin-table table"><thead><tr><th>Hoạt động</th><th>Số người</th><th>Số lượt</th></tr></thead><tbody>
          {report.features.map(item => <tr key={item.name}><td>{eventLabels[item.name] ?? item.name}</td><td>{item.users}</td><td>{item.events}</td></tr>)}
          {!report.features.length && <tr><td colSpan={3}>Chưa có hoạt động trong khoảng thời gian này.</td></tr>}
        </tbody></table></div><p className="trial-data-note">Mở trang/kết quả hiển thị do trình duyệt ghi nhận, có thể thiếu khi mất kết nối. “Đã nhận phản hồi AI” chỉ có nghĩa đã nhận được câu trả lời, chưa đánh giá độ đúng hoặc việc hoàn thành tác vụ.</p>
      </section>
      <section className="card admin-form-card"><h3>Người tham gia ({report.total})</h3><div className="admin-table-wrap"><table className="admin-table table trial-participants-table"><thead><tr><th>Tài khoản</th><th>Hoạt động</th><th>Lần gần nhất</th><th>Ghi nhận</th><th>Thao tác</th></tr></thead><tbody>
        {report.participants.map(person => <tr key={person.user_id}><td><strong>{person.name || person.email}</strong><br /><small>{person.email}<br />Tham gia: {date(person.enrolled_at)}</small></td><td>{person.events} lượt · {person.active_days} ngày hoạt động (tính theo giờ quốc tế)<br /><small>{person.requests} yêu cầu đã gửi</small></td><td>{person.last_seen ? date(person.last_seen) : "Chưa có hoạt động"}</td><td>{person.active ? "Đang bật" : "Tạm dừng"}</td><td><div className="trial-row-actions"><button type="button" className="button button-secondary" onClick={() => void showDetail(person)}>Xem hoạt động</button><button type="button" className="button button-secondary" disabled={busy} onClick={() => void enrollment(person.email, !person.active)}>{person.active ? "Tạm dừng" : "Tiếp tục ghi nhận"}</button></div></td></tr>)}
        {!report.participants.length && <tr><td colSpan={5}>Chưa có người tham gia. Tài khoản khách mới sẽ tự xuất hiện sau khi đăng ký thành công.</td></tr>}
      </tbody></table></div>
        <div className="trial-pagination"><button className="button button-secondary" disabled={page <= 1 || loading || busy} onClick={() => setPage(p => p-1)}>Trước</button><span>Trang {page} / {Math.max(1, Math.ceil(report.total / report.page_size))}</span><button className="button button-secondary" disabled={page * report.page_size >= report.total || loading || busy} onClick={() => setPage(p => p+1)}>Sau</button></div>
      </section>
      {selected && <section className="card admin-form-card" aria-label="Chi tiết hoạt động"><div className="admin-heading"><h3>Hoạt động của {selected.name || selected.email}</h3><button className="button button-secondary" onClick={() => { setSelected(undefined); detailSequence.current++; }}>Đóng</button></div>
        {detailLoading && <p role="status">Đang tải hoạt động…</p>}{detailError && <p role="alert">{detailError} <button className="button button-secondary" onClick={() => void showDetail(selected)}>Thử lại</button></p>}
        {detail && <><p>Hiển thị {detail.items.length} / {detail.total} hoạt động gần nhất trong {days} ngày.</p><ol className="trial-timeline">{detail.items.map(item => <li key={item.id}><time>{date(item.created_at)}</time><span>{eventLabels[item.name] ?? item.name}</span></li>)}</ol>{!detail.total && <p>Chưa có hoạt động trong khoảng chọn.</p>}</>}
      </section>}
    </div>}
    {feedback && <section className="card admin-form-card"><h3>Phản hồi & báo lỗi dùng thử ({feedback.total})</h3><div className="admin-report-list">
      {feedback.items.map(item => <article className="admin-report" key={item.id}><div><strong>{item.category === "bug" ? "Báo lỗi" : "Góp ý trải nghiệm"}{item.rating ? ` · ${item.rating}/5` : ""}</strong><p className="trial-feedback-message">{item.message}</p><small>{item.email} · {date(item.created_at)}</small></div><label>Trạng thái<select className="input report-status-select" data-status={item.status} disabled={busy} value={item.status} onChange={e => void changeStatus(item.id, e.target.value as FeedbackStatus)}>{Object.entries(statuses).map(([value, label]) => <option value={value} key={value}>{label}</option>)}</select></label></article>)}
      {!feedback.items.length && <p>Chưa có phản hồi dùng thử trong khoảng chọn. Người tham gia gửi góp ý từ thanh dùng thử trên trang khách.</p>}
    </div><div className="trial-pagination"><button className="button button-secondary" disabled={feedbackPage <= 1 || loading || busy} onClick={() => setFeedbackPage(p => p-1)}>Trước</button><span>Trang {feedbackPage} / {Math.max(1, Math.ceil(feedback.total / feedback.page_size))}</span><button className="button button-secondary" disabled={feedbackPage * feedback.page_size >= feedback.total || loading || busy} onClick={() => setFeedbackPage(p => p+1)}>Sau</button></div></section>}
  </div>;
}
