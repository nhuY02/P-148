import type { SalesStore } from "@/services/proposed-api";

export interface StorePoint { latitude: number; longitude: number }

export function hasCoordinates(store: SalesStore): store is SalesStore & StorePoint {
  return typeof store.latitude === "number" && Number.isFinite(store.latitude) && Math.abs(store.latitude) <= 90
    && typeof store.longitude === "number" && Number.isFinite(store.longitude) && Math.abs(store.longitude) <= 180;
}

export function directionsUrl(store: SalesStore, origin: StorePoint | null) {
  const params = new URLSearchParams({ api: "1", destination: hasCoordinates(store)
    ? `${store.latitude},${store.longitude}` : `${store.name}, ${store.address}` });
  if (origin) params.set("origin", `${origin.latitude},${origin.longitude}`);
  return `https://www.google.com/maps/dir/?${params}`;
}

export function nearbyStationUrl(kind: "charging" | "battery-swap", origin: StorePoint | null) {
  const label = kind === "charging" ? "trạm sạc xe máy điện VinFast" : "trạm đổi pin xe máy điện VinFast";
  const query = origin ? `${label} gần ${origin.latitude},${origin.longitude}` : `${label} gần tôi`;
  return `https://www.google.com/maps/search/?${new URLSearchParams({ api: "1", query })}`;
}
