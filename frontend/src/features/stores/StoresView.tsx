"use client";

import dynamic from "next/dynamic";
import { useEffect, useRef, useState } from "react";
import { calculatorApi, catalogApi, type NearbyStore, type SalesStore } from "@/services/proposed-api";
import { directionsUrl, hasCoordinates, nearbyStationUrl, type StorePoint } from "./store-utils";
import { locationFailure, locationPermission, locationPolicyAllows } from "./browser-location";

const StoreMap = dynamic(() => import("./StoreMap"), {
  ssr: false, loading: () => <div className="store-map-loading" role="status">Đang tải bản đồ…</div>,
});

export function StoresView() {
  const [stores, setStores] = useState<SalesStore[]>([]);
  const [nearby, setNearby] = useState<NearbyStore[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [origin, setOrigin] = useState<StorePoint | null>(null);
  const [choosingPoint, setChoosingPoint] = useState(false);
  const [loading, setLoading] = useState(true);
  const [locating, setLocating] = useState(false);
  const [searching, setSearching] = useState(false);
  const [loadError, setLoadError] = useState("");
  const [locationError, setLocationError] = useState("");
  const [searchError, setSearchError] = useState("");
  const [reload, setReload] = useState(0);
  const searchVersion = useRef(0);
  const locationVersion = useRef(0);

  useEffect(() => {
    let active = true;
    let status: PermissionStatus | null = null;
    const changed = () => { if (active) setLocationError(""); };
    void locationPermission(navigator).then(result => {
      if (!active || !result) return;
      status = result;
      status.addEventListener("change", changed);
    });
    return () => { active = false; status?.removeEventListener("change", changed); };
  }, []);

  function showMap() {
    if (!window.matchMedia("(max-width: 800px)").matches) return;
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    document.getElementById("store-map-panel")?.scrollIntoView?.({ block: "nearest", behavior: reducedMotion ? "auto" : "smooth" });
  }

  useEffect(() => {
    let active = true;
    setLoading(true); setLoadError("");
    void catalogApi.stores().then(data => {
      if (!active) return;
      setStores(data.items); setSelectedId(null);
    }).catch(cause => { if (active) setLoadError(cause instanceof Error ? cause.message : "Không tải được cửa hàng."); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; searchVersion.current++; locationVersion.current++; };
  }, [reload]);

  async function findNearest(point: StorePoint) {
    const version = ++searchVersion.current;
    setOrigin(point); setChoosingPoint(false); setNearby([]); setSearching(true); setSearchError("");
    try {
      const result = await calculatorApi.nearbyStores({ ...point, radius_km: 20000, limit: 100 });
      if (version !== searchVersion.current) return;
      // Rank only stores belonging to the supported catalog.
      const supported = result.stores.filter(store => stores.some(item => item.location_id === store.location_id));
      setNearby(supported); setSelectedId(supported[0]?.location_id ?? null);
      if (!supported.length) setSearchError("Chưa tìm được cửa hàng có tọa độ. Bạn vẫn có thể chọn từ danh sách.");
    } catch (cause) {
      if (version === searchVersion.current) setSearchError(cause instanceof Error ? cause.message : "Không tìm được cửa hàng gần nhất.");
    } finally { if (version === searchVersion.current) setSearching(false); }
  }

  function locate() {
    setLocationError(""); setChoosingPoint(false);
    if (!window.isSecureContext) {
      setLocationError("Định vị cần kết nối an toàn. Mở trang qua HTTPS (localhost trên máy tính cũng được) hoặc chọn điểm trên bản đồ.");
      return;
    }
    if (!navigator.geolocation) {
      setLocationError("Trình duyệt này chưa hỗ trợ định vị. Bạn có thể chọn điểm trên bản đồ.");
      return;
    }
    if (!locationPolicyAllows(document)) {
      setLocationError("Trang đang bị chính sách trình duyệt chặn định vị. Hãy mở trực tiếp trang trong một tab mới hoặc chọn điểm trên bản đồ.");
      return;
    }
    const version = ++locationVersion.current;
    setLocating(true);
    navigator.geolocation.getCurrentPosition(position => {
      if (version !== locationVersion.current) return;
      setLocating(false); setLocationError("");
      void findNearest({ latitude: position.coords.latitude, longitude: position.coords.longitude });
    }, async cause => {
      if (version !== locationVersion.current) return;
      const permission = await locationPermission(navigator);
      if (version !== locationVersion.current) return;
      setLocating(false);
      setLocationError(locationFailure(cause.code, permission?.state));
      console.warn("[store-location]", { code: cause.code, permission: permission?.state ?? "unknown", reason: cause.message });
    }, { enableHighAccuracy: false, timeout: 15000, maximumAge: 60000 });
  }

  function choosePoint(point: StorePoint) {
    locationVersion.current++; setLocating(false); setLocationError("");
    void findNearest(point);
  }

  function resetOrigin() {
    searchVersion.current++; locationVersion.current++;
    setOrigin(null); setNearby([]); setSearching(false); setLocating(false); setChoosingPoint(false);
    setLocationError(""); setSearchError("");
  }

  const distances = new Map(nearby.map(store => [store.location_id, store.distance_km]));
  const ranked = [...stores].sort((a, b) => (distances.get(a.location_id) ?? Infinity) - (distances.get(b.location_id) ?? Infinity));
  const nearestId = nearby[0]?.location_id;
  const missingCoordinates = stores.filter(store => !hasCoordinates(store)).length;

  return <div className="container page compact-page store-page">
    <div className="store-heading"><h1>Tìm cửa hàng gần bạn</h1></div>
    <div className="store-locator">
      <section className="store-controls" aria-label="Tìm cửa hàng">
        <div className="store-location-actions">
          <button className="button button-primary" type="button" disabled={loading || !stores.length || locating} onClick={locate}>{locating ? "Đang lấy vị trí…" : "Dùng vị trí của tôi"}</button>
          <button className="button button-secondary" type="button" disabled={loading || !stores.length} aria-pressed={choosingPoint} onClick={() => { locationVersion.current++; setLocating(false); setLocationError(""); setChoosingPoint(value => !value); if (!choosingPoint) showMap(); }}>{choosingPoint ? "Hủy chọn vị trí" : "Chọn vị trí trên bản đồ"}</button>
        </div>
        <div className="store-station-actions" aria-label="Tìm trạm VinFast trên Google Maps">
          <a className="button button-secondary" href={nearbyStationUrl("charging", origin)} target="_blank" rel="noopener noreferrer">Tìm trạm sạc gần bạn ↗</a>
          <a className="button button-secondary" href={nearbyStationUrl("battery-swap", origin)} target="_blank" rel="noopener noreferrer">Tìm trạm đổi pin gần bạn ↗</a>
        </div>
        {locationError && <p className="field-error" role="alert">{locationError}</p>}
        {origin && <div className="store-origin"><p>Đã chọn điểm xuất phát</p><div className="store-origin-actions"><button className="store-text-button" type="button" onClick={resetOrigin}>Xóa vị trí</button><button className="store-text-button" type="button" disabled={searching} onClick={() => void findNearest(origin)}>Tìm lại gần nhất</button></div></div>}
        {searching && <p role="status">Đang tìm cửa hàng gần nhất…</p>}
        {searchError && <p className="field-error" role="alert">{searchError}</p>}
        {loading && <p role="status">Đang tải cửa hàng…</p>}
        {loadError && <div role="alert"><p className="field-error">{loadError}</p><button className="button button-secondary" type="button" onClick={() => setReload(value => value + 1)}>Thử tải lại</button></div>}
      </section>
      <StoreMap stores={stores} selectedId={selectedId} origin={origin} choosingPoint={choosingPoint} onSelect={setSelectedId} onChoosePoint={choosePoint} />
      <section className="store-list-panel" aria-label="Danh sách cửa hàng">
        {!loading && !loadError && <p className="microcopy" role="status">{stores.length} cửa hàng{nearby.length ? " · Gần nhất trước" : ""}</p>}
        {missingCoordinates > 0 && <p className="microcopy">{missingCoordinates} cửa hàng chưa có tọa độ để đặt ghim.</p>}
        <div className="store-results">{ranked.map(store => {
          const index = stores.findIndex(item => item.location_id === store.location_id) + 1;
          const distance = distances.get(store.location_id);
          return <article className={`store-result${store.location_id === selectedId ? " is-selected" : ""}`} key={store.location_id}>
            <span className="store-card-index" aria-hidden="true">{String(index).padStart(2, "0")}</span>
            <div className="store-result-body">
              {store.location_id === nearestId && <span className="store-nearest">Gần bạn nhất</span>}
              <h2><button className="store-select" type="button" aria-pressed={store.location_id === selectedId} onClick={() => { setSelectedId(store.location_id); showMap(); }}>{store.name}</button></h2>
              <p>{store.address}</p>
              {distance !== undefined && <p className="store-distance">~ {distance.toLocaleString("vi-VN")} km đường chim bay</p>}
              <p>Giờ mở cửa: {store.opening_hours ?? "Chưa công bố"}</p>
              <div className="store-contact-actions">{store.phone && <a className="store-call" aria-label={`Gọi ${store.name}: ${store.phone}`} href={`tel:${store.phone.replace(/[^+\d]/g, "")}`}>Gọi điện</a>}<a className="store-directions" aria-label={`Chỉ đường đến ${store.name}`} href={directionsUrl(store, origin)} target="_blank" rel="noopener noreferrer">Chỉ đường ↗</a></div>
              {store.phone && <p className="store-phone">{store.phone}</p>}
              {store.source_url && <p className="store-source"><a href={store.source_url} target="_blank" rel="noopener noreferrer">Nguồn cửa hàng</a>{store.verified_at ? ` · đối chiếu ${store.verified_at}` : ""}</p>}
            </div>
          </article>;
        })}</div>
        <p className="microcopy store-disclosure">Khoảng cách chỉ là ước tính đường chim bay. Giờ mở cửa theo lịch công bố; nên gọi trước khi đến.</p>
      </section>
    </div>
  </div>;
}
