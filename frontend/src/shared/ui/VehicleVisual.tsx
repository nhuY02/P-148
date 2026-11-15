"use client";

import { useRef, useState, type PointerEvent } from "react";
import type { Vehicle } from "@/lib/types";
import { getVehicleImages } from "@/lib/vehicle-images";

type VehicleVisualProps = { vehicle: Vehicle; compact?: boolean; priority?: boolean };

export function VehicleVisual(props: VehicleVisualProps) {
  // A new model always starts at its own cover image, even when a card is reused.
  return <VehicleGallery key={props.vehicle.id} {...props} />;
}

function VehicleGallery({ vehicle, compact = false, priority = false }: VehicleVisualProps) {
  const images = getVehicleImages(vehicle.id);
  const [index, setIndex] = useState(0);
  const [failedSrc, setFailedSrc] = useState<string | null>(null);
  const gesture = useRef<{ x: number; y: number; pointerId: number } | null>(null);
  const source = images[index];

  function move(step: number) {
    setIndex(current => (current + step + images.length) % images.length);
  }

  function startGesture(event: PointerEvent<HTMLDivElement>) {
    event.stopPropagation();
    if (!event.isPrimary || event.button !== 0 || (event.target as HTMLElement).closest("button")) return;
    gesture.current = { x: event.clientX, y: event.clientY, pointerId: event.pointerId };
    event.currentTarget.setPointerCapture(event.pointerId);
  }

  function endGesture(event: PointerEvent<HTMLDivElement>) {
    event.stopPropagation();
    const start = gesture.current;
    if (!start || start.pointerId !== event.pointerId) return;
    gesture.current = null;
    const dx = event.clientX - start.x;
    const dy = event.clientY - start.y;
    if (images.length > 1 && Math.abs(dx) >= 45 && Math.abs(dx) > Math.abs(dy)) move(dx < 0 ? 1 : -1);
  }

  if (!source) return (
    <div className={`vehicle-visual vehicle-data-visual ${compact ? "vehicle-visual--compact" : ""}`} aria-label={`Ảnh ${vehicle.name}`}>
      <strong>{vehicle.name}</strong>
      <small>Chưa có ảnh cho mẫu xe này.</small>
    </div>
  );

  return (
    <div
      className={`vehicle-visual vehicle-gallery ${compact ? "vehicle-visual--compact" : ""}`}
      role="region"
      aria-roledescription="bộ ảnh"
      aria-label={`Ảnh ${vehicle.name}`}
      tabIndex={images.length > 1 ? 0 : undefined}
      onPointerDown={startGesture}
      onPointerUp={endGesture}
      onPointerCancel={() => { gesture.current = null; }}
      onLostPointerCapture={() => { gesture.current = null; }}
      onTouchStart={event => event.stopPropagation()}
      onTouchMove={event => event.stopPropagation()}
      onTouchEnd={event => event.stopPropagation()}
      onKeyDown={event => {
        if (event.target !== event.currentTarget || images.length < 2) return;
        if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
          event.preventDefault();
          event.stopPropagation();
          move(event.key === "ArrowRight" ? 1 : -1);
        }
      }}
    >
      {failedSrc === source ? <p className="vehicle-gallery-error" role="status">Chưa tải được ảnh này. Hãy chuyển sang ảnh khác.</p> : (
        <img
          key={source}
          className="vehicle-gallery-image"
          src={source}
          alt={`${vehicle.name} — ảnh ${index + 1} / ${images.length}`}
          width={900}
          height={650}
          loading={priority ? "eager" : "lazy"}
          fetchPriority={priority ? "high" : "auto"}
          decoding="async"
          draggable={false}
          onError={() => setFailedSrc(source)}
        />
      )}
      {images.length > 1 && <>
        <button type="button" className="vehicle-gallery-arrow vehicle-gallery-arrow--prev" aria-label={`Ảnh trước của ${vehicle.name}`} onClick={() => move(-1)}><span aria-hidden="true">‹</span></button>
        <button type="button" className="vehicle-gallery-arrow vehicle-gallery-arrow--next" aria-label={`Ảnh tiếp theo của ${vehicle.name}`} onClick={() => move(1)}><span aria-hidden="true">›</span></button>
        <span className="vehicle-gallery-count" aria-live="polite" aria-atomic="true">{index + 1} / {images.length}</span>
      </>}
    </div>
  );
}
