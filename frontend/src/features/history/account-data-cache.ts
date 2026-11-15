import { authApi, leadApi, type LeadRecord, type UserAccount } from "@/services/auth-api";
import { catalogApi } from "@/services/proposed-api";

export interface AccountData {
  user: UserAccount;
  leads: LeadRecord[];
  vehicleNames: Record<string, string>;
}

interface CachedAccountData extends AccountData { token: string }

let cached: CachedAccountData | null = null;
let pending: { token: string; request: Promise<AccountData> } | null = null;

export function readCachedAccountData(): AccountData | null {
  const token = authApi.token();
  return cached?.token === token ? cached : null;
}

export function loadAccountData(refresh = false): Promise<AccountData> {
  const token = authApi.token();
  if (!token) return Promise.reject(new Error("Đăng nhập để xem yêu cầu đã lưu trên máy chủ."));
  if (!refresh && cached?.token === token) return Promise.resolve(cached);
  if (!refresh && pending?.token === token) return pending.request;

  const request = Promise.all([authApi.me(), leadApi.mine(), catalogApi.vehicles()])
    .then(([user, result, vehicles]) => {
      const data: CachedAccountData = { token, user, leads: result.items, vehicleNames: Object.fromEntries(vehicles.map(vehicle => [vehicle.id, vehicle.name])) };
      cached = data;
      return data;
    })
    .finally(() => { if (pending?.request === request) pending = null; });
  pending = { token, request };
  return request;
}

export function invalidateAccountData() {
  cached = null;
  pending = null;
}
