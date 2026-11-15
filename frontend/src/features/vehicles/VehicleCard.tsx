"use client";

import Link from "next/link";
import { formatVnd } from "@/lib/format";
import type { Vehicle } from "@/lib/types";
import { VehicleVisual } from "@/shared/ui/VehicleVisual";

export function VehicleCard({ vehicle, reason, reasons }: { vehicle: Vehicle; reason?: string; reasons?: string[] }) {
  const hasSource = Boolean(vehicle.sourceLabel && vehicle.sourceUpdatedAt);
  const reasonList = reasons?.length ? <ul className="reason-list">{reasons.map(item => <li key={item}>{item}</li>)}</ul> : null;
  return (
    <article className="vehicle-card">
      <div className="vehicle-card-visual"><VehicleVisual vehicle={vehicle} compact /></div>
      <div className="vehicle-card-body">
        <span className="eyebrow">{vehicle.variant}</span>
        <h3>{vehicle.name}</h3>
        <p>{reason ?? vehicle.tagline}</p>
        {hasSource ? (
          <>
            <strong className="vehicle-price">{vehicle.price === null ? "Liên hệ xác nhận giá" : formatVnd(vehicle.price)} <small>{vehicle.priceLabel}</small></strong>
            <div className="spec-row">
              <span><strong>{vehicle.rangeKm === null ? "—" : `${vehicle.rangeKm} km`}</strong><small>tầm hoạt động{vehicle.batteryCount ? ` · bản ${vehicle.batteryCount} pin` : ""}</small></span>
              <span><strong>{vehicle.batteryKwh === null ? "—" : `${vehicle.batteryKwh} kWh`}</strong><small>dung lượng pin{vehicle.batteryCount ? ` · bản ${vehicle.batteryCount} pin` : ""}</small></span>
              <span><strong>{vehicle.chargeHours === null ? "—" : `${vehicle.chargeHours} giờ`}</strong><small>thời gian sạc</small></span>
            </div>
            {reasonList}
            <p className="source-line">{vehicle.sourceLabel} · Xác minh {vehicle.sourceUpdatedAt}{vehicle.officialUrl && <> · <a href={vehicle.officialUrl} target="_blank" rel="noreferrer">Mở nguồn</a></>}</p>
          </>
        ) : <><p className="field-error">Thiếu nguồn; thông số chưa thể hiển thị.</p>{reasonList}</>}
        <Link className="button button-secondary" href={`/vehicles/${vehicle.id}`}>Xem chi tiết</Link>
      </div>
    </article>
  );
}
