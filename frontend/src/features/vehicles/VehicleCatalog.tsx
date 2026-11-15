"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import type { Vehicle } from "@/lib/types";
import { VehicleCard } from "./VehicleCard";
import { catalogApi } from "@/services/proposed-api";

const PAGE_SIZE = 6;

export function VehicleCatalog() {
  const [items, setItems] = useState<Vehicle[]>([]);
  const [model, setModel] = useState("");
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(1);
  const [modelMenuOpen, setModelMenuOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const modelMenuRef = useRef<HTMLDivElement>(null);
  const modelTriggerRef = useRef<HTMLButtonElement>(null);
  const modelOptionRefs = useRef<Array<HTMLButtonElement | null>>([]);

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      setItems(await catalogApi.vehicles());
    } catch {
      setError("Không thể tải danh sách xe từ máy chủ. Hãy kiểm tra kết nối rồi thử lại.");
    } finally {
      setLoading(false);
    }
  };
  useEffect(() => { void load(); }, []);

  useEffect(() => {
    if (!modelMenuOpen) return;
    const closeOnOutsideClick = (event: PointerEvent) => {
      if (!modelMenuRef.current?.contains(event.target as Node)) setModelMenuOpen(false);
    };
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setModelMenuOpen(false);
        modelTriggerRef.current?.focus();
      }
    };
    document.addEventListener("pointerdown", closeOnOutsideClick);
    document.addEventListener("keydown", closeOnEscape);
    return () => {
      document.removeEventListener("pointerdown", closeOnOutsideClick);
      document.removeEventListener("keydown", closeOnEscape);
    };
  }, [modelMenuOpen]);

  const models = useMemo(
    () => [...new Set(items.map((vehicle) => vehicle.name))].sort((a, b) => a.localeCompare(b, "vi")),
    [items]
  );
  useEffect(() => {
    if (modelMenuOpen) {
      const selectedIndex = models.indexOf(model);
      modelOptionRefs.current[selectedIndex + 1]?.focus();
    }
  }, [modelMenuOpen, model, models]);
  const visible = useMemo(() => {
    const search = query.trim().toLocaleLowerCase("vi");
    return items
      .filter((vehicle) =>
        (!model || vehicle.name === model) &&
        (vehicle.name + " " + vehicle.variant).toLocaleLowerCase("vi").includes(search)
      )
      .sort((a, b) => a.name.localeCompare(b.name, "vi") || a.variant.localeCompare(b.variant, "vi"));
  }, [items, model, query]);
  const pageCount = Math.ceil(visible.length / PAGE_SIZE);
  const pageItems = visible.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

  return (
    <section id="catalog" aria-label="Danh mục xe VinFast">
      <div className="filter-bar">
        <div className="catalog-search">
          <input className="input search-field" value={query} onChange={(event) => { setQuery(event.target.value); setPage(1); }} aria-label="Tìm mẫu xe" placeholder="Tìm mẫu hoặc phiên bản" />
          <svg className="catalog-search-icon" aria-hidden="true" viewBox="0 0 24 24" width="20" height="20" fill="none"><circle cx="10.8" cy="10.8" r="6.8" stroke="currentColor" strokeWidth="1.8" /><path d="m16 16 4.5 4.5" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" /></svg>
        </div>
        <div className="model-filter" ref={modelMenuRef}>
          <button
            ref={modelTriggerRef}
            className="input model-filter-trigger"
            type="button"
            aria-label="Lọc theo mẫu xe"
            aria-haspopup="listbox"
            aria-expanded={modelMenuOpen}
            aria-controls="vehicle-model-options"
            onClick={() => setModelMenuOpen((open) => !open)}
            onKeyDown={(event) => {
              if (event.key === "ArrowDown" || event.key === "ArrowUp") {
                event.preventDefault();
                setModelMenuOpen(true);
              }
            }}
          >
            <span>{model || "Tất cả mẫu xe"}</span>
            <svg aria-hidden="true" viewBox="0 0 16 16" width="16" height="16"><path d="m3 6 5 5 5-5" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" /></svg>
          </button>
          {modelMenuOpen && <div className="model-filter-menu" id="vehicle-model-options" role="listbox" aria-label="Chọn mẫu xe">
            {["", ...models].map((name, index) => {
              const selected = model === name;
              return <button
                key={name || "all-models"}
                ref={(element) => { modelOptionRefs.current[index] = element; }}
                className={`model-filter-option${selected ? " is-selected" : ""}`}
                type="button"
                role="option"
                aria-selected={selected}
                tabIndex={selected ? 0 : -1}
                onClick={() => {
                  setModel(name);
                  setPage(1);
                  setModelMenuOpen(false);
                  modelTriggerRef.current?.focus();
                }}
                onKeyDown={(event) => {
                  const nextIndex = event.key === "ArrowDown" ? Math.min(index + 1, models.length) : event.key === "ArrowUp" ? Math.max(index - 1, 0) : event.key === "Home" ? 0 : event.key === "End" ? models.length : -1;
                  if (nextIndex >= 0) {
                    event.preventDefault();
                    modelOptionRefs.current[nextIndex]?.focus();
                  } else if (event.key === "Enter" || event.key === " ") {
                    event.preventDefault();
                    modelOptionRefs.current[index]?.click();
                  }
                }}
              >{name || "Tất cả mẫu xe"}</button>;
            })}
          </div>}
        </div>
      </div>
      {loading && <p role="status">Đang tải danh mục xe...</p>}
      {error && <div role="alert"><p>{error}</p><button className="button button-secondary" type="button" onClick={() => void load()}>Thử lại</button></div>}
      {!loading && !error && visible.length === 0 && (
        <div className="empty-state"><h2>Chưa tìm thấy mẫu phù hợp</h2><p>Thử tên hoặc chọn mẫu khác.</p></div>
      )}
      {!loading && !error && visible.length > 0 && (
        <>
          <div className="vehicle-grid" aria-live="polite">{pageItems.map((vehicle) => <VehicleCard key={vehicle.id} vehicle={vehicle} />)}</div>
          {pageCount > 1 && <nav className="catalog-pagination" aria-label="Phân trang danh sách xe">
            <button className="catalog-page-button catalog-page-direction" type="button" onClick={() => setPage((current) => Math.max(1, current - 1))} disabled={page === 1} aria-label="Trang trước">‹ <span>Trước</span></button>
            <div className="catalog-page-numbers" aria-label={`Trang ${page} trên ${pageCount}`}>
              {Array.from({ length: pageCount }, (_, index) => index + 1).map((pageNumber) => <button key={pageNumber} className={`catalog-page-button${pageNumber === page ? " is-current" : ""}`} type="button" onClick={() => setPage(pageNumber)} aria-label={`Trang ${pageNumber}`} aria-current={pageNumber === page ? "page" : undefined}>{pageNumber}</button>)}
            </div>
            <button className="catalog-page-button catalog-page-direction" type="button" onClick={() => setPage((current) => Math.min(pageCount, current + 1))} disabled={page === pageCount} aria-label="Trang sau"><span>Sau</span> ›</button>
          </nav>}
        </>
      )}
    </section>
  );
}
