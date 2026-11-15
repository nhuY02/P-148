"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { formatVnd } from "@/lib/format";
import type { Vehicle } from "@/lib/types";
import { catalogApi, toVehicleViewModel, type StructuredVehicle } from "@/services/proposed-api";

function formatVariant(variant: string) {
  return variant.replace(/_/g, " ");
}

function formatSaleStatus(status: string | null | undefined) {
  return status === "active" ? "Đang bán" : status ?? "Chưa xác minh";
}

export function VehicleCompareView() {
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [compareItems, setCompareItems] = useState<Vehicle[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    const requested = new URLSearchParams(window.location.search).get("vehicles")?.split(",") ?? [];
    void catalogApi.vehicles().then(items => {
      setVehicles(items);
      const valid = [...new Set(requested)].filter(id => items.some(vehicle => vehicle.id === id)).slice(0, 3);
      setSelectedIds(valid.length >= 2 ? valid : items.slice(0, 2).map(vehicle => vehicle.id));
    }).catch(() => setError("Không tải được danh sách xe. Vui lòng thử lại.")).finally(() => setLoading(false));
  }, []);
  useEffect(() => {
    if (selectedIds.length < 2) { setCompareItems([]); return; }
    void catalogApi.compare(selectedIds).then(result => setCompareItems(result.items.map(toVehicleViewModel))).catch(() => setError("Không tải được dữ liệu so sánh. Vui lòng thử lại."));
  }, [selectedIds]);
  const selected = useMemo(() => compareItems, [compareItems]);
  function toggle(id: string) { setSelectedIds(current => current.includes(id) ? current.filter(item => item !== id) : current.length < 3 ? [...current, id] : current); }
  const data = (vehicle: Vehicle) => vehicle.raw as StructuredVehicle;
  return <div className="container page compact-page"><div className="panel stack compare-panel">
    <h1>So sánh mẫu xe</h1><p className="notice">Thông tin lấy từ danh mục xe và hiển thị kèm nguồn. Dữ liệu chưa có sẽ ghi “Chưa có”; thông tin chưa xác minh sẽ ghi “Chưa xác minh”.</p>
    <fieldset className="compare-options"><legend>Chọn 2–3 mẫu xe</legend>{vehicles.map(vehicle => <label key={vehicle.id}><input type="checkbox" checked={selectedIds.includes(vehicle.id)} disabled={!selectedIds.includes(vehicle.id) && selectedIds.length >= 3} onChange={() => toggle(vehicle.id)} /><span>{vehicle.name} - {formatVariant(vehicle.variant)}</span></label>)}</fieldset>
    {loading && <p role="status">Đang tải danh sách xe…</p>}{error && <p className="field-error" role="alert">{error}</p>}
    {!loading && selected.length < 2 && <p role="status">Chọn ít nhất hai mẫu xe để so sánh.</p>}
    {selected.length >= 2 && <div id="comparison" className="compare-scroll"><table className="compare-table"><caption>Bảng so sánh xe</caption><thead><tr><th scope="col">Tiêu chí</th>{selected.map(v => <th key={v.id}>{v.name}<small>{formatVariant(v.variant)}</small></th>)}</tr></thead><tbody>
      <tr><th>Giá xe</th>{selected.map(v => <td key={v.id}>{v.price === null ? "Chưa có" : formatVnd(v.price)}</td>)}</tr>
      <tr><th>Tầm hoạt động tiêu chuẩn</th>{selected.map(v => <td key={v.id}>{v.rangeKm === null ? "Chưa có" : `${v.rangeKm} km`}</td>)}</tr>
      <tr><th>Tầm hoạt động tối đa</th>{selected.map(v => <td key={v.id}>{data(v).performance.range_max_km == null ? "Chưa có" : `${data(v).performance.range_max_km} km`}</td>)}</tr>
      <tr><th>Dung lượng pin</th>{selected.map(v => <td key={v.id}>{v.batteryKwh === null ? "Chưa có" : `${v.batteryKwh} kWh${v.batteryCount ? ` · ${v.batteryCount} pin` : ""}`}</td>)}</tr>
      <tr><th>Loại pin</th>{selected.map(v => <td key={v.id}>{data(v).battery.type ?? "Chưa có"}</td>)}</tr>
      <tr><th>Thời gian sạc tiêu chuẩn</th>{selected.map(v => <td key={v.id}>{v.chargeHours === null ? "Chưa có" : `${v.chargeHours} giờ`}</td>)}</tr>
      <tr><th>Trạng thái bán</th>{selected.map(v => <td key={v.id}>{formatSaleStatus(data(v).sales.sale_status)}</td>)}</tr>
      <tr><th>Nguồn và ngày đối chiếu</th>{selected.map(v => <td key={v.id}>{v.officialUrl
        ? <a className="compare-source-link" href={v.officialUrl} target="_blank" rel="noopener noreferrer">Mở nguồn tham khảo ↗</a>
        : <span>Chưa có liên kết nguồn</span>}<small>Ngày đối chiếu: {v.sourceUpdatedAt}</small></td>)}</tr>
    </tbody></table></div>}
    <div className="cluster"><Link className="button button-secondary" href="/vehicles">Về danh sách xe</Link><Link className="button button-primary" href="/installment">Ước tính trả góp</Link></div>
  </div></div>;
}
