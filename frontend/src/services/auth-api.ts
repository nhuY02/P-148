import { ApiRequestError, requestProposedApi } from "@/services/proposed-api";
import { sessionStore, type SessionRole } from "@/services/session-store";

export interface UserAccount { id: string; email: string; role: "customer" | "staff" | "admin"; full_name?: string | null; must_change_password?: boolean }
export interface AuthToken { access_token: string; token_type: string; role: "customer" | "staff" | "admin"; expires_in: number; must_change_password?: boolean }

export const authApi = {
  login: (email: string, password: string, role: SessionRole = "customer", captchaToken?: string) => requestProposedApi<AuthToken>(
    role === "staff" ? "/auth/staff/login" : role === "admin" ? "/auth/admin/login" : "/auth/login",
    { method: "POST", body: { email, password, ...(captchaToken ? { captcha_token: captchaToken } : {}) } }),
  register: (email: string, password: string, full_name: string) => requestProposedApi<UserAccount>("/auth/register", { method: "POST", body: { email, password, full_name, role: "customer" } }),
  me: () => requestProposedApi<UserAccount>("/auth/me", { token: authApi.token() }),
  token: () => sessionStore.token("customer"),
  saveToken: (token: string) => authApi.saveSession("customer", token),
  clearToken: () => sessionStore.clear("customer"),
  staffToken: () => sessionStore.token("staff"),
  saveStaffToken: (token: string) => authApi.saveSession("staff", token),
  clearStaffToken: () => sessionStore.clear("staff"),
  adminToken: () => sessionStore.token("admin"),
  saveAdminToken: (token: string) => authApi.saveSession("admin", token),
  clearAdminToken: () => sessionStore.clear("admin"),
  saveSession: (role: UserAccount["role"], token: string) => {
    if (typeof window === "undefined") return;
    sessionStore.save(role, token);
  },
  clearAllTokens: () => {
    if (typeof window === "undefined") return;
    sessionStore.clear("customer");
    sessionStore.clear("staff");
    sessionStore.clear("admin");
  },
  logout: async (role: SessionRole) => {
    const token = sessionStore.token(role);
    if (!token) return;
    // Keep the local session on network failure so server logout can be retried.
    try { await requestProposedApi("/auth/logout", { method: "POST", token }); }
    catch (cause) {
      if (!(cause instanceof ApiRequestError && cause.status === 401)) throw cause;
    }
    sessionStore.clear(role, token);
  },
  meWithToken: (token: string) => requestProposedApi<UserAccount>("/auth/me", { token }),
  changePassword: (token: string, current_password: string, new_password: string) => requestProposedApi<AuthToken>("/auth/password", {
    method: "POST", token, body: { current_password, new_password },
  }),
};

export interface LeadRecord {
  lead_id: string; kind: "deposit" | "installment" | "purchase_advice"; status: string; vehicle_id: string;
  preferred_branch_id?: string | null; customer_name?: string | null; customer_phone?: string | null;
  amount_vnd: number; months?: number | null; estimated_monthly_payment_vnd?: number | null;
  conversation_summary?: string | null; review_note?: string | null; created_at: string; reviewed_at?: string | null;
}
export const leadApi = {
  create: (body: { kind: "deposit" | "installment" | "purchase_advice"; vehicle_id: string; preferred_branch_id?: string; customer_name?: string; customer_phone?: string; amount_vnd: number; months?: number; estimated_monthly_payment_vnd?: number; monthly_income_vnd?: number; conversation_summary?: string; request_key?: string }) =>
    requestProposedApi<LeadRecord>("/leads", { method: "POST", body, token: authApi.token() }),
  mine: () => requestProposedApi<{ items: LeadRecord[] }>("/leads/mine", { token: authApi.token() }),
  queue: (token = authApi.token()) => requestProposedApi<{ items: LeadRecord[] }>("/leads", { token }),
  updateStatus: (id: string, status: "approved" | "rejected" | "confirmed" | "needs_info", review_note?: string, token = authApi.token()) =>
    requestProposedApi<LeadRecord>(`/leads/${encodeURIComponent(id)}/status`, { method: "PATCH", body: { status, review_note }, token }),
};
