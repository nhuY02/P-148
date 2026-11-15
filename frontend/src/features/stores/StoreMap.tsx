"use client";

import { useEffect, useRef, useState } from "react";
import * as L from "leaflet";
import "leaflet/dist/leaflet.css";
import type { SalesStore } from "@/services/proposed-api";
import { hasCoordinates, type StorePoint } from "./store-utils";

interface Props {
  stores: SalesStore[];
  selectedId: string | null;
  origin: StorePoint | null;
  choosingPoint: boolean;
  onSelect: (id: string) => void;
  onChoosePoint: (point: StorePoint) => void;
}

export default function StoreMap({ stores, selectedId, origin, choosingPoint, onSelect, onChoosePoint }: Props) {
  const container = useRef<HTMLDivElement>(null);
  const mapRef = useRef<L.Map | null>(null);
  const tilesRef = useRef<L.TileLayer | null>(null);
  const markers = useRef(new Map<string, L.Marker>());
  const latest = useRef({ choosingPoint, onSelect, onChoosePoint, stores, origin });
  latest.current = { choosingPoint, onSelect, onChoosePoint, stores, origin };
  const [tileError, setTileError] = useState(false);
  const [tileLoading, setTileLoading] = useState(false);
  const [tileDetail, setTileDetail] = useState("");

  function fitStores(map: L.Map) {
    const points: L.LatLngTuple[] = latest.current.stores.filter(hasCoordinates).map(store => [store.latitude, store.longitude]);
    if (latest.current.origin) points.push([latest.current.origin.latitude, latest.current.origin.longitude]);
    if (points.length) map.fitBounds(L.latLngBounds(points), { padding: [30, 30], maxZoom: 15 });
  }

  useEffect(() => {
    if (!container.current) return;
    const map = L.map(container.current, { scrollWheelZoom: false, dragging: true, touchZoom: true }).setView([21.02, 105.8], 12);
    mapRef.current = map;
    fitStores(map);
    const tiles = L.tileLayer("/map-tiles/{z}/{x}/{y}", {
      maxZoom: 19,
      referrerPolicy: "strict-origin-when-cross-origin",
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap</a> contributors',
    });
    tilesRef.current = tiles;
    const failed = new Set<HTMLElement>();
    const diagnostic = new AbortController();
    let diagnosing = false;
    let active = true;
    let cycle = 0;
    tiles.on("loading", () => { cycle++; diagnosing = false; setTileLoading(true); });
    tiles.on("load", () => setTileLoading(false));
    tiles.on("tileerror", (event: L.TileErrorEvent) => {
      failed.add(event.tile); setTileError(true);
      if (diagnosing) return;
      diagnosing = true;
      const revision = cycle;
      // Image errors have no HTTP status. Inspect one failed same-origin request.
      void fetch((event.tile as HTMLImageElement).src, { signal: diagnostic.signal }).then(async response => {
        if (response.ok || !active || revision !== cycle) return;
        const data = await response.json().catch(() => null) as { error?: string } | null;
        if (!active || !failed.size || revision !== cycle) return;
        const code = data?.error;
        setTileDetail(response.status === 404 ? "Bản đồ tạm thời chưa hiển thị được. Chị thử tải lại trang sau nhé."
          : code === "tile_timeout" ? "Máy chủ bản đồ phản hồi quá chậm."
          : code === "tile_network" ? "Chưa tải được bản đồ. Chị kiểm tra kết nối mạng và thử lại nhé."
          : code === "tile_missing_referer" ? "Trình duyệt đang hạn chế tải bản đồ. Chị có thể thử trình duyệt khác hoặc mở chỉ đường để tiếp tục."
          : code?.startsWith("tile_upstream_") ? "Dịch vụ bản đồ tạm thời chưa sẵn sàng. Chị thử lại sau nhé."
          : "Chưa tải được bản đồ. Chị thử lại sau nhé.");
      }).catch(() => { if (active && failed.size && revision === cycle) setTileDetail("Trình duyệt không kết nối được đường tải ảnh bản đồ của trang."); });
    });
    const clearFailed = (event: L.TileEvent) => { failed.delete(event.tile); setTileError(failed.size > 0); };
    tiles.on("tileload", clearFailed);
    tiles.on("tileunload", clearFailed);
    tiles.addTo(map);
    map.on("click", (event: L.LeafletMouseEvent) => {
      if (latest.current.choosingPoint) latest.current.onChoosePoint({ latitude: event.latlng.lat, longitude: event.latlng.lng });
    });
    map.zoomControl.setPosition("topright");
    map.zoomControl.getContainer()?.setAttribute("aria-label", "Phóng to hoặc thu nhỏ bản đồ");
    let resizeFrame: number | null = null;
    const resize = () => {
      if (resizeFrame !== null) cancelAnimationFrame(resizeFrame);
      resizeFrame = requestAnimationFrame(() => {
        resizeFrame = null;
        map.invalidateSize({ pan: false, debounceMoveend: true });
        fitStores(map);
      });
    };
    const observer = typeof ResizeObserver !== "undefined" ? new ResizeObserver(resize) : null;
    observer?.observe(container.current);
    window.addEventListener("resize", resize);
    return () => { active = false; diagnostic.abort(); observer?.disconnect(); window.removeEventListener("resize", resize); if (resizeFrame !== null) cancelAnimationFrame(resizeFrame); map.remove(); mapRef.current = null; tilesRef.current = null; };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    markers.current.clear();
    const layer = L.layerGroup().addTo(map);
    stores.forEach((store, index) => {
      if (!hasCoordinates(store)) return;
      const marker = L.marker([store.latitude, store.longitude], {
        icon: L.divIcon({ className: "store-pin", html: `<span><b>${index + 1}</b></span>`, iconSize: [44, 44], iconAnchor: [22, 40] }),
        title: store.name, alt: `Chọn ${store.name}`,
      }).addTo(layer);
      const popup = document.createElement("div");
      const name = document.createElement("strong"); name.textContent = store.name;
      const address = document.createElement("p"); address.textContent = store.address;
      popup.append(name, address);
      marker.bindPopup(popup, { maxWidth: 230 });
      marker.on("click", () => {
        if (window.matchMedia("(max-width: 800px)").matches) map.closePopup();
        latest.current.onSelect(store.location_id);
      });
      markers.current.set(store.location_id, marker);
    });
    return () => { layer.remove(); markers.current.clear(); };
  }, [stores]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    fitStores(map);
  }, [stores, origin]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !origin) return;
    const marker = L.circleMarker([origin.latitude, origin.longitude], {
      radius: 8, color: "#fff", weight: 3, fillColor: "#0759bd", fillOpacity: 1,
    }).addTo(map).bindTooltip("Điểm xuất phát của bạn");
    return () => { marker.remove(); };
  }, [origin]);

  useEffect(() => {
    markers.current.forEach((marker, id) => {
      const selected = id === selectedId;
      marker.getElement()?.classList.toggle("is-selected", selected);
      marker.setZIndexOffset(selected ? 1000 : 0);
      if (selected) {
        mapRef.current?.panTo(marker.getLatLng());
        // On phones the full details remain in the list; a popup would hide most of the map.
        if (!window.matchMedia("(max-width: 800px)").matches) marker.openPopup();
      }
      else marker.closePopup();
    });
  }, [selectedId, stores]);

  return <section id="store-map-panel" className="store-map-panel" aria-label="Bản đồ cửa hàng Huy Hiệu">
    <div className="store-map-canvas">
      <div className={`store-map${choosingPoint ? " is-choosing" : ""}`} ref={container} aria-label="Bản đồ tương tác" />
      {choosingPoint && <p className="store-map-hint" role="status">Chạm vào bản đồ để chọn điểm xuất phát</p>}
    </div>
    {tileError && <div className="store-map-notice"><p role="status">{tileDetail || "Không tải được một phần ảnh bản đồ. Kiểm tra kết nối và thử lại."}</p><button className="store-text-button" type="button" disabled={tileLoading} onClick={() => { setTileDetail(""); tilesRef.current?.redraw(); }}>{tileLoading ? "Đang tải…" : "Tải lại bản đồ"}</button></div>}
  </section>;
}
