"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { formatVnd } from "@/lib/format";
import type { Vehicle } from "@/lib/types";
import { ApiRequestError, catalogApi } from "@/services/proposed-api";
import { VehicleVisual } from "@/shared/ui/VehicleVisual";

export function VehicleDetailView({ vehicleId, initialVehicle }: { vehicleId: string; initialVehicle?: Vehicle }) {
  const [vehicle, setVehicle] = useState<Vehicle | null>(initialVehicle ?? null);
  const [error, setError] = useState("");
  const [missing, setMissing] = useState(false);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    if (initialVehicle) return;
    let active = true;
    setVehicle(null); setError(""); setMissing(false);
    void catalogApi.vehicle(vehicleId).then(value => { if (active) setVehicle(value); }).catch(cause => {
      if (!active) return;
      if (cause instanceof ApiRequestError && cause.status === 404) setMissing(true);
      else setError("Chưa tải được thông tin mẫu xe này. Chị thử lại hoặc quay lại danh mục xe nhé.");
    });
    return () => { active = false; };
  }, [vehicleId, initialVehicle, attempt]);
  if (missing) return <div className="container page"><div className="empty-state"><span className="eyebrow">404</span><h1>Không tìm thấy mẫu xe</h1><p>Mẫu xe này không có trong danh mục hiện tại. Chị có thể xem các mẫu xe khác nhé.</p><Link className="button button-primary" href="/vehicles">Xem danh mục xe</Link></div></div>;
  if (error) return <div className="container page"><div className="empty-state"><h1>Không tải được thông tin xe</h1><p role="alert">{error}</p><button className="button button-primary" onClick={() => setAttempt(value => value + 1)}>Thử lại</button><Link href="/vehicles">Quay lại danh mục xe</Link></div></div>;
  if (!vehicle) return <div className="container page" role="status">Đang tải thông tin xe…</div>;
  const raw = vehicle.raw;
  const specs: [string, unknown][] = [
    ["Tầm hoạt động tiêu chuẩn (km)", raw?.performance?.range_standard_km],
    ["Tầm hoạt động tối đa (km)", raw?.performance?.range_max_km],
    ["Tốc độ tối đa (km/h)", raw?.performance?.max_speed_kmh],
    ["Dung lượng pin (kWh)", raw?.battery?.total_capacity_kwh],
    ["Số pin của phiên bản đang xem", raw?.battery?.count],
    ["Loại pin", raw?.battery?.type],
    ["Thời gian sạc (giờ)", raw?.charging?.charging_time_standard_hours],
    ["Công suất bộ sạc (W)", raw?.charging?.charger_power_w],
    ["Tải trọng (kg)", raw?.utility?.payload_kg],
  ];
  return <div className="product-page">
    <div className="container product-breadcrumb"><Link href="/vehicles">← Tất cả mẫu xe</Link><span aria-hidden="true">/</span><span>{vehicle.name}</span></div>
    <section className="product-hero"><div className="container product-hero-inner"><span className="product-watermark" aria-hidden="true">{vehicle.name.replace("VinFast ", "").toUpperCase()}</span><h1 className="sr-only">{vehicle.name}</h1><div className="product-hero-art"><VehicleVisual vehicle={vehicle} priority /></div></div></section>
    <section className="container product-intro"><span className="eyebrow">{vehicle.name} · {vehicle.variant}</span><h2>Thông tin chi tiết mẫu xe</h2><p>Giá và thông số được lấy từ dữ liệu dự án; trạng thái tồn kho có thể cần xác nhận với đại lý.</p>
      <div className="product-highlights"><div><strong>{vehicle.rangeKm === null ? "—" : `${vehicle.rangeKm} km`}</strong><span>Tầm hoạt động{vehicle.batteryCount ? ` · bản ${vehicle.batteryCount} pin` : ""}</span></div><div><strong>{vehicle.batteryKwh === null ? "—" : `${vehicle.batteryKwh} kWh`}</strong><span>Dung lượng pin{vehicle.batteryCount ? ` · bản ${vehicle.batteryCount} pin` : ""}</span></div><div><strong>{vehicle.chargeHours === null ? "—" : `${vehicle.chargeHours} giờ`}</strong><span>Thời gian sạc</span></div></div>
      <p className="source-line">{vehicle.sourceLabel} · Xác minh {vehicle.sourceUpdatedAt}</p>
    </section>
      <div className="product-action-bar"><div className="container product-action-inner"><div><span>{vehicle.priceLabel ?? "Giá niêm yết"}</span><strong>{vehicle.price === null ? "Liên hệ xác nhận" : formatVnd(vehicle.price)}</strong></div><div className="product-action-links"><Link className="button button-secondary" href={`/installment?vehicle=${encodeURIComponent(vehicle.id)}&price=${vehicle.price ?? ""}`}>Đăng ký trả góp</Link><Link className="button button-primary" href={`/deposit?vehicle=${encodeURIComponent(vehicle.id)}&kind=deposit`}>Đăng ký đặt cọc</Link></div></div></div>
    <section id="specifications" className="container product-details"><div className="product-details-intro"><span className="eyebrow">Thông số có dữ liệu</span><h2>{vehicle.name} · {vehicle.variant}</h2><p>Giá xe kèm pin và thông số có thể thay đổi theo cấu hình; hãy kiểm tra nguồn trước khi đặt hàng.</p></div>
      <dl className="product-spec-list"><div><dt>Giá công bố</dt><dd>{vehicle.price === null ? "Chưa có" : formatVnd(vehicle.price)}</dd></div>{specs.filter(([, value]) => value !== null && value !== undefined).map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{String(value)}</dd></div>)}</dl>
      <p className="source-line">Nguồn: {vehicle.sourceLabel} · xác minh {vehicle.sourceUpdatedAt}</p>{vehicle.officialUrl && <a className="button button-secondary" href={vehicle.officialUrl} target="_blank" rel="noopener noreferrer">Mở nguồn VinFast ↗</a>}
    </section>
  </div>;
}
