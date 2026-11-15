"use client";

import Link from "next/link";
import { useEffect, useMemo, useRef, useState, type CSSProperties } from "react";
import { formatVnd } from "@/lib/format";
import type { Vehicle } from "@/lib/types";
import { getVehicleImages } from "@/lib/vehicle-images";

// Editorial selection, not a sales/popularity ranking. Exact IDs avoid mixing variants.
const FEATURED_IDS = ["vinfast-amio", "vinfast-evo", "vinfast-feliz-ii", "vinfast-evo-grand", "vinfast-viper", "vinfast-kinet"];

export function FeaturedCoverflow({ vehicles, isLoading, isError, onRetry }: {
  vehicles: Vehicle[]; isLoading: boolean; isError: boolean; onRetry: () => void;
}) {
  const list = useMemo(() => FEATURED_IDS.flatMap(id => {
    const vehicle = vehicles.find(v => v.id === id);
    return vehicle && getVehicleImages(id).length ? [vehicle] : [];
  }), [vehicles]);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [hovered, setHovered] = useState(false);
  const [focused, setFocused] = useState(false);
  const [reducedMotion, setReducedMotion] = useState(true);
  const [hidden, setHidden] = useState(false);
  const touchStart = useRef<{ x: number; y: number } | null>(null);
  const dots = useRef<Array<HTMLButtonElement | null>>([]);
  const count = list.length;
  const index = count ? currentIndex % count : 0;
  const ready = !isLoading && !isError && count > 0;
  const move = (direction: number) => {
    if (count > 1) setCurrentIndex(i => (i + direction + count) % count);
  };

  useEffect(() => {
    const media = window.matchMedia("(prefers-reduced-motion: reduce)");
    const motion = () => setReducedMotion(media.matches);
    const visibility = () => setHidden(document.hidden);
    motion(); visibility();
    media.addEventListener("change", motion);
    document.addEventListener("visibilitychange", visibility);
    return () => {
      media.removeEventListener("change", motion);
      document.removeEventListener("visibilitychange", visibility);
    };
  }, []);

  useEffect(() => {
    if (!ready || count < 2 || hovered || focused || reducedMotion || hidden) return;
    const timer = window.setInterval(() => setCurrentIndex(i => (i + 1) % count), 3500);
    return () => window.clearInterval(timer);
  }, [ready, count, hovered, focused, reducedMotion, hidden, currentIndex]);

  return <div className="featured-coverflow" role="region" aria-roledescription="trình chiếu" aria-label="Các mẫu xe nổi bật"
    onMouseEnter={() => setHovered(true)} onMouseLeave={() => setHovered(false)}
    onFocusCapture={() => setFocused(true)} onBlurCapture={e => { if (!e.currentTarget.contains(e.relatedTarget)) setFocused(false); }}
    onKeyDown={e => {
      if (e.key === "ArrowLeft" || e.key === "ArrowRight") { e.preventDefault(); move(e.key === "ArrowLeft" ? -1 : 1); }
    }}>
    <div className="featured-coverflow-heading">
      <Link href="/vehicles">{vehicles.length ? `Xem tất cả ${vehicles.length} mẫu xe` : "Xem toàn bộ mẫu xe"} <span aria-hidden="true">↗</span></Link>
    </div>
    {!ready ? <div className="featured-coverflow-empty" role="status">
      <p>{isLoading ? "Đang tải các mẫu xe nổi bật…" : "Chưa tải được các mẫu xe nổi bật."}</p>
      {!isLoading && <button className="button button-secondary" onClick={onRetry}>Thử lại</button>}
    </div> : <>
      <div className="featured-coverflow-stage"
        onTouchStart={e => { const t = e.touches[0]; touchStart.current = { x: t.clientX, y: t.clientY }; }}
        onTouchCancel={() => { touchStart.current = null; }}
        onTouchEnd={e => {
          const start = touchStart.current; touchStart.current = null;
          if (!start || !e.changedTouches.length) return;
          const t = e.changedTouches[0]; const dx = t.clientX-start.x; const dy = t.clientY-start.y;
          if (Math.abs(dx) > 45 && Math.abs(dx) > Math.abs(dy)) move(dx < 0 ? 1 : -1);
        }}>
        {list.map((vehicle, i) => {
          let offset = (i-index+count) % count;
          if (offset > count/2) offset -= count;
          const distance = Math.abs(offset);
          const active = i === index;
          return <article key={vehicle.id} className={`featured-coverflow-card${active ? " is-active" : ""}`}
            data-vehicle-id={vehicle.id} data-position={offset} aria-hidden={distance > 1} inert={distance > 1}
            style={{ "--offset": offset, "--distance": distance } as CSSProperties}>
            <Link className="featured-coverflow-link" href={`/vehicles/${vehicle.id}`} tabIndex={active ? 0 : -1} aria-hidden={!active}>
              <div className="featured-coverflow-art"><img src={getVehicleImages(vehicle.id)[0]} alt={vehicle.name} loading="lazy" /></div>
              <div className="featured-coverflow-body">
                <h3>{vehicle.name}</h3>
                <p className="featured-coverflow-price">{vehicle.price === null ? "Liên hệ xác nhận" : formatVnd(vehicle.price)}<small>{vehicle.priceLabel || "Giá niêm yết"}</small></p>
                <dl className="featured-coverflow-specs">
                  <div><dt>Tầm hoạt động</dt><dd>{vehicle.rangeKm ?? "—"} <small>km</small></dd></div>
                  <div><dt>Dung lượng pin</dt><dd>{vehicle.batteryKwh ?? "—"} <small>kWh</small></dd></div>
                  <div><dt>Thời gian sạc</dt><dd>{vehicle.chargeHours ?? "—"} <small>giờ</small></dd></div>
                </dl>
                <p className="featured-coverflow-source">{vehicle.batteryCount ? `Cấu hình ${vehicle.batteryCount} pin · ` : ""}{vehicle.sourceLabel}<br />Xác minh: {vehicle.sourceUpdatedAt || "Đang cập nhật"}</p>
                <span className="featured-coverflow-cta">Xem chi tiết <span aria-hidden="true">↗</span></span>
              </div>
            </Link>
            {!active && distance === 1 && <button type="button" className="featured-coverflow-pick"
              aria-label={`Đưa ${vehicle.name} ra giữa`} onClick={() => {
                setCurrentIndex(i); dots.current[i]?.focus({ preventScroll: true });
              }} />}
          </article>;
        })}
      </div>
      <div className="featured-coverflow-controls">
        <button type="button" className="featured-coverflow-arrow" disabled={count < 2} aria-label="Mẫu nổi bật trước" onClick={() => move(-1)}>←</button>
        <div className="featured-coverflow-dots" aria-label="Chọn mẫu xe nổi bật">
          {list.map((vehicle, i) => <button type="button" key={vehicle.id} ref={node => { dots.current[i] = node; }} aria-label={`Đưa ${vehicle.name} ra giữa`}
            aria-pressed={i === index} className={i === index ? "is-active" : ""} onClick={() => setCurrentIndex(i)} />)}
        </div>
        <button type="button" className="featured-coverflow-arrow" disabled={count < 2} aria-label="Mẫu nổi bật tiếp theo" onClick={() => move(1)}>→</button>
      </div>
      <p className="featured-coverflow-caption" aria-live={focused ? "polite" : "off"} aria-atomic="true">{list[index].name} <span>· {index+1} / {count} mẫu được chọn</span></p>
    </>}
  </div>;
}
