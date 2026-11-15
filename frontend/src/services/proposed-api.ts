import { sessionStore } from "@/services/session-store";

// Shared transport for the configured FastAPI backend.
export interface ApiSource {
  field_name: string;
  value: string | number;
  catalog_source: string;
  updated_at: string;
}

export interface ApiChatSource {
  source_id: string;
  title: string;
  url?: string | null;
  effective_from?: string | null;
  effective_to?: string | null;
}

export interface ApiSuggestedAction {
  action_id: string;
  label: string;
  prompt?: string;
  href?: string;
  action_type: "send_message" | "open_url";
}

export interface ApiChatResponse {
  response: string;
  conversation_id?: string | null;
  session_token?: string | null;
  intent?: string | null;
  citations?: Record<string, unknown>[];
  needs_handoff?: boolean;
  runtime?: Record<string, unknown>;
  sources: ApiChatSource[];
  suggested_actions: ApiSuggestedAction[];
  recommendations?: { vehicle_id: string; reasons: string[] }[];
  scope?: Record<string, unknown> | null;
  response_mode?: string | null;
}

export interface ApiVehicleSummary {
  id: string;
  name: string;
  variant: string;
  price: number;
  range_km: number;
  image_url?: string | null;
}

export interface ApiVehicleDetail extends ApiVehicleSummary {
  specs: Record<string, unknown>;
  source: string;
  updated_at: string;
  official_url?: string | null;
}

export interface ApiLead {
  lead_id: string;
  status: string;
  monthly_payment?: number | null;
  total_cost?: number | null;
  created_at: string;
}

export interface ApiStore {
  id: string;
  name: string;
  address: string;
  lat: number;
  lng: number;
  phone: string;
  distance_km?: number | null;
}

export const apiRoutes = {
  login: "/auth/login",
  register: "/auth/register",
  me: "/auth/me",
  chat: "/chat",
  vehicles: "/vehicles",
  compare: "/vehicles/compare",
  leads: "/leads",
  myLeads: "/leads/mine",
  stores: "/stores",
  services: "/services",
  campaigns: "/campaigns",
  recommendations: "/recommendations",
  costProfiles: "/tools/cost/profiles",
  costEstimate: "/tools/cost/estimate",
  installmentEstimate: "/tools/installment/estimate",
  nearbyStores: "/tools/stores/nearby",
} as const;

export interface StructuredVehicle {
  identity: { vehicle_id: string; model: string; variant?: string | null; vehicle_type?: string | null };
  sales: { price_vnd?: number | null; price_with_battery_vnd?: number | null; price_includes_battery?: boolean | null; included_battery_count?: number | null; sale_status?: string | null; recommendation_eligible?: boolean | null };
  performance: { range_standard_km?: number | null; range_max_km?: number | null; max_speed_kmh?: number | null; rated_power_w?: number | null; max_power_w?: number | null };
  battery: { type?: string | null; total_capacity_kwh?: number | null; count?: number | null; main_battery_removable?: boolean | null; battery_swap_supported?: boolean | null };
  charging: { charging_time_standard_hours?: number | null; charger_power_w?: number | null };
  utility: Record<string, number | string | boolean | null | undefined>;
  features: Record<string, unknown>;
  source: Record<string, unknown>;
  colors?: string[];
}
export interface SalesStore { location_id: string; name: string; address: string; province_city?: string | null; latitude?: number | null; longitude?: number | null; phone?: string | null; opening_hours?: string | null; source_url?: string | null; verified_at?: string | null }
export interface ServiceLocation extends SalesStore { service_id: string; services: string[]; service_scope_note?: string | null; fallback_phone?: string | null }

export function toVehicleViewModel(record: StructuredVehicle) {
  const identity = record.identity;
  const source = record.source;
  const price = record.sales.price_includes_battery === false
    ? record.sales.price_with_battery_vnd ?? record.sales.price_vnd ?? null
    : record.sales.price_vnd ?? null;
  const displayedBatteryCount = record.battery.count ?? null;
  const includedBatteryCount = record.sales.included_battery_count ?? null;
  const priceConfiguration = displayedBatteryCount !== null && includedBatteryCount !== null
    && displayedBatteryCount !== includedBatteryCount ? ` · giá gồm ${includedBatteryCount} pin` : "";
  const category = identity.variant ?? identity.vehicle_type ?? "";
  const categoryLabels: Record<string, string> = {
    school_urban: "Đi học, đi lại trong phố", urban: "Đi lại trong phố",
    mid_range: "Dòng tầm trung", premium: "Dòng cao cấp", sport: "Phong cách thể thao",
  };
  const sourceName = String(source.technical_source ?? source.data_source ?? "");
  const sourceLabel = !sourceName || /(?:\.json\b|data[_/]|structured\/|^[a-z0-9]+(?:_[a-z0-9]+)+$)/i.test(sourceName)
    ? "Danh mục xe của hệ thống" : sourceName;
  return {
    id: identity.vehicle_id,
    name: `VinFast ${identity.model}`,
    variant: categoryLabels[category.toLowerCase()] ?? category,
    tagline: "Thông tin lấy từ danh mục xe đã xác minh.",
    price,
    priceLabel: `${record.sales.price_includes_battery === false ? "Giá kèm pin niêm yết" : "Giá niêm yết"}${priceConfiguration}`,
    rangeKm: record.performance.range_standard_km ?? null,
    batteryKwh: record.battery.total_capacity_kwh ?? null,
    batteryCount: displayedBatteryCount,
    chargeHours: record.charging.charging_time_standard_hours ?? null,
    accent: "#42c883",
    bestFor: [],
    sourceLabel,
    sourceUpdatedAt: String(source.verified_at ?? "Chưa có ngày xác minh"),
    officialUrl: typeof source.technical_source_url === "string" ? source.technical_source_url : null,
    raw: record,
  };
}

export const catalogApi = {
  vehicles: async () => {
    const response = await requestProposedApi<{ items: StructuredVehicle[] }>(apiRoutes.vehicles);
    return response.items.map(toVehicleViewModel);
  },
  vehicle: async (id: string) => toVehicleViewModel(await requestProposedApi<StructuredVehicle>(`${apiRoutes.vehicles}/${encodeURIComponent(id)}`)),
  compare: (ids: string[]) => requestProposedApi<{ items: StructuredVehicle[] }>(apiRoutes.compare, { method: "POST", body: { vehicle_ids: ids } }),
  stores: () => requestProposedApi<{ items: SalesStore[]; verified_at: string; source_url: string }>(apiRoutes.stores),
  services: () => requestProposedApi<{ items: ServiceLocation[]; verified_at: string; source_url: string }>(apiRoutes.services),
  campaigns: () => requestProposedApi<{ items: Record<string, unknown>[]; verified_at: string; as_of: string }>(apiRoutes.campaigns),
  externalLookups: () => requestProposedApi<{ google_maps: { base_search_url: string; queries: Record<string, string> } }>("/external-lookups"),
  recommendations: (body: { daily_km: number; budget_vnd: number; purpose?: string; charging_access?: boolean }) =>
    requestProposedApi<{ recommendations: { vehicle_id: string; reasons: string[] }[]; recommendation_status: string }>(apiRoutes.recommendations, { method: "POST", body }),
};

export interface CostProfile { vehicle_id: string; configuration_id: string; reference_range_km: number; source: string; verified_at: string; disclosure: string }
export interface OperatingCostEstimate {
  vehicle_id: string; configuration_id: string; charging_mode: string; monthly_distance_km: number;
  electricity_cost_per_km_vnd: number; electricity_cost_per_month_vnd: number;
  gasoline_cost_per_km_vnd: number; gasoline_cost_per_month_vnd: number;
  estimated_saving_per_month_vnd: number; assumptions: { name: string; value?: number; wall_basis_kwh_per_100km?: number; source?: string; verified_at?: string }[]; warnings: string[];
}
export interface InstallmentEstimate {
  principal_vnd: number; months: number; monthly_payment_vnd: number; financed_repayment_vnd: number;
  total_repayment_vnd: number; total_interest_vnd: number; assumptions: string[]; not_a_credit_offer: boolean;
}
export interface NearbyStore {
  location_id: string; name: string; address: string; province_city: string; latitude: number; longitude: number;
  phone: string | null; opening_hours: string | null; live_open_status: string; distance_km: number;
  source_url: string; map_url?: string | null; verified_at: string; is_estimate: boolean;
}
export interface NearbyStoresResult { stores: NearbyStore[]; count: number; warning: string; dataset_verified_at: string }

export const calculatorApi = {
  costProfiles: () => requestProposedApi<{ profiles: CostProfile[] }>(apiRoutes.costProfiles),
  costEstimate: (body: { vehicle_id: string; configuration_id: string; daily_distance_km: number; days_per_month: number; charging_mode: "home" | "public"; electricity_price_vnd_per_kwh?: number }) =>
    requestProposedApi<OperatingCostEstimate>(apiRoutes.costEstimate, { method: "POST", body }),
  installmentEstimate: (body: { vehicle_price_vnd: number; down_payment_vnd: number; months: number; annual_interest_rate_percent: number }) =>
    requestProposedApi<InstallmentEstimate>(apiRoutes.installmentEstimate, { method: "POST", body }),
  nearbyStores: (body: { latitude: number; longitude: number; radius_km: number; limit: number }) =>
    requestProposedApi<NearbyStoresResult>(apiRoutes.nearbyStores, { method: "POST", body }),
};

export interface LoginCaptchaChallenge { siteKey: string; action: "login"; cData: string }

export class ApiRequestError extends Error {
  constructor(public readonly status: number, message: string,
    public readonly retry?: { code: string | null; afterSeconds: number },
    public readonly captcha?: LoginCaptchaChallenge) { super(message); }
}

export function loginCaptchaChallenge(status: number, detail: unknown): LoginCaptchaChallenge | undefined {
  if (status !== 403 || !detail || typeof detail !== "object") return;
  const value = detail as { code?: unknown; captcha?: { site_key?: unknown; action?: unknown; cdata?: unknown } };
  const proof = value.captcha;
  if (value.code === "captcha_required" && proof && typeof proof.site_key === "string" &&
      /^[A-Za-z0-9_-]{1,100}$/.test(proof.site_key) && proof.action === "login" &&
      typeof proof.cdata === "string" && /^[a-f0-9]{64}$/.test(proof.cdata)) {
    return { siteKey: proof.site_key, action: "login", cData: proof.cdata };
  }
}

export function publicErrorMessage(status: number, detail?: unknown): string {
  // Keep useful business guidance, while hiding implementation diagnostics.
  if (typeof detail === "string" && /[^\x00-\x7F]/.test(detail) && detail.trim() && status < 500 &&
      !/\b(?:API|Bearer|token|schema|backend|frontend|traceback|SQL|payload|quota)\b|\b[a-z]+(?:_[a-z]+)+\b/i.test(detail)) return detail;
  if (status === 401) return "Phiên truy cập không còn hợp lệ. Chị tải lại trang hoặc đăng nhập lại để tiếp tục nhé.";
  if (status === 403) return "Tài khoản này chưa được phép sử dụng chức năng này. Chị kiểm tra lại tài khoản đăng nhập nhé.";
  if (status === 404) return "Chưa tìm thấy thông tin chị cần. Chị kiểm tra lại hoặc thử lại sau nhé.";
  if (status === 409) return "Thông tin này đang bị trùng hoặc đã thay đổi. Chị kiểm tra lại rồi thử lại nhé.";
  if (status === 429) return "Có nhiều yêu cầu trong thời gian ngắn. Chị chờ một lát rồi thử lại nhé.";
  if (status === 422 || status === 400) return "Thông tin chưa hợp lệ. Chị kiểm tra lại các ô đã nhập nhé.";
  return "Hệ thống tạm thời chưa xử lý được yêu cầu. Chị thử lại sau nhé.";
}

export async function requestProposedApi<T>(
  route: string,
  options: { method?: "GET" | "POST" | "PATCH"; body?: unknown; token?: string; timeoutMs?: number } = {}
): Promise<T> {
  const base = process.env.NEXT_PUBLIC_API_BASE_URL;
  if (!base) throw new Error("Dịch vụ tạm thời chưa sẵn sàng. Chị thử lại sau nhé.");
  const url = new URL(`/api/v1${route}`, base);
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), options.timeoutMs ?? 10000);
  const trialFeature = route === apiRoutes.costEstimate ? "cost" : route === apiRoutes.installmentEstimate ? "installment" : route === "/chat" ? "chat" : undefined;
  let trialToken: string | undefined;
  try { if (trialFeature && typeof window !== "undefined") trialToken = sessionStore.token("customer"); }
  catch { /* Analytics storage must not affect the business request. */ }
  const trialOutcome = (outcome: string) => {
    try {
      if (trialFeature && trialToken && typeof window !== "undefined") window.dispatchEvent(new CustomEvent("dai:trial-event", {
        detail: { name: `${trialFeature}_${outcome}`, token: trialToken },
      }));
    } catch { /* Reporting must not alter the request's success or failure. */ }
  };
  try {
    const response = await fetch(url, {
      method: options.method ?? "GET",
      headers: {
        Accept: "application/json",
        ...(options.body === undefined ? {} : { "Content-Type": "application/json" }),
        ...(options.token ? { Authorization: `Bearer ${options.token}` } : {}),
      },
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
      signal: controller.signal,
      cache: "no-store",
    });
    if (!response.ok) {
      if (response.status === 401) sessionStore.reject(options.token, response.headers?.get("X-Session-Reason") === "idle" ? "idle" : "expired");
      const payload = await response.json().catch(() => null) as { detail?: unknown } | null;
      const captcha = loginCaptchaChallenge(response.status, payload?.detail);
      const detail = captcha ? "Chị hoàn tất bước xác minh bên dưới rồi bấm Đăng nhập lại nhé." : publicErrorMessage(response.status, payload?.detail);
      const retryAfter = response.headers?.get("Retry-After");
      const seconds = retryAfter ? Number(retryAfter) : NaN;
      const retry = Number.isFinite(seconds) && seconds > 0
        ? { code: response.headers?.get("X-Auth-Error") ?? null, afterSeconds: seconds } : undefined;
      throw new ApiRequestError(response.status, detail, retry, captcha);
    }
    const result = await response.json() as T;
    trialOutcome("completed");
    return result;
  } catch (cause) {
    trialOutcome("failed");
    if (cause instanceof TypeError) throw new Error("Chưa kết nối được với hệ thống. Chị kiểm tra mạng và thử lại nhé.");
    if (cause instanceof Error && cause.name === "AbortError") throw new Error("Hệ thống phản hồi chậm. Chị thử lại sau nhé.");
    throw cause;
  } finally {
    clearTimeout(timer);
  }
}
