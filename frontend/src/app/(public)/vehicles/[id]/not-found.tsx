import Link from "next/link";

export default function VehicleNotFound() {
  return <section className="container page"><div className="empty-state">
    <span className="eyebrow">404</span>
    <h1>Không tìm thấy mẫu xe</h1>
    <p>Mẫu xe này không có trong danh mục hiện tại. Chị có thể xem các mẫu xe khác nhé.</p>
    <div className="cluster vehicle-error-actions">
      <Link className="button button-primary" href="/vehicles">Xem danh mục xe</Link>
      <Link href="/">Về trang chủ</Link>
    </div>
  </div></section>;
}
