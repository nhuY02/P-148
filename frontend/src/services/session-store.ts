export type SessionRole = "customer" | "staff" | "admin";

const keys: Record<SessionRole, string> = {
  customer: "xe-x-access-token",
  staff: "xe-x-staff-access-token",
  admin: "xe-x-admin-access-token",
};
const changed = "xe-x-session-changed";
const roles = Object.keys(keys) as SessionRole[];
export interface SessionDeadline {
  idle_expires_at: number;
  idle_timeout_seconds: number;
  expires_at: number;
  server_time: number;
}
interface IdleState { id: string; deadline: number; serverTime: number }
function claims(token: string) {
  return JSON.parse(atob(token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/"))) as {
    jti?: string; exp?: number; idle_timeout_seconds?: number;
  };
}

interface SessionStore {
  token(role: SessionRole): string | undefined;
  save(role: SessionRole, token: string): void;
  clear(role: SessionRole, expectedToken?: string, reason?: "idle" | "expired"): void;
  reject(token?: string, reason?: "idle" | "expired"): void;
  idle(role: SessionRole, token: string): IdleState | undefined;
  sync(role: SessionRole, token: string, status: SessionDeadline): void;
  notice(role: SessionRole): string | undefined;
  expire(): void;
  subscribe(listener: () => void): () => void;
}

export const sessionStore: SessionStore = {
  token(role: SessionRole): string | undefined {
    if (typeof window === "undefined") return;
    return window.localStorage.getItem(keys[role]) ?? undefined;
  },
  save(role: SessionRole, token: string) {
    window.localStorage.setItem(keys[role], token);
    window.localStorage.removeItem(`${keys[role]}:notice`);
    window.localStorage.removeItem(`${keys[role]}:idle`);
    try {
      const payload = claims(token);
      if (payload.jti && payload.idle_timeout_seconds) {
        window.localStorage.setItem(`${keys[role]}:idle`, JSON.stringify({
          id: payload.jti, deadline: Date.now() + payload.idle_timeout_seconds * 1000, serverTime: 0,
        }));
      }
    } catch { /* expire() rejects malformed or legacy tokens. */ }
    window.dispatchEvent(new Event(changed));
  },
  clear(role: SessionRole, expectedToken = sessionStore.token(role), reason) {
    if (typeof window === "undefined" || sessionStore.token(role) !== expectedToken) return;
    window.localStorage.removeItem(keys[role]);
    window.localStorage.removeItem(`${keys[role]}:idle`);
    if (reason) window.localStorage.setItem(`${keys[role]}:notice`, JSON.stringify({ reason, at: Date.now() }));
    else window.localStorage.removeItem(`${keys[role]}:notice`);
    window.dispatchEvent(new Event(changed));
  },
  reject(token, reason = "expired") {
    if (!token) return;
    for (const role of roles) {
      if (sessionStore.token(role) === token) sessionStore.clear(role, token, reason);
    }
  },
  idle(role, token) {
    try {
      const value = JSON.parse(window.localStorage.getItem(`${keys[role]}:idle`) ?? "null") as IdleState | null;
      return value && value.id === claims(token).jti && Number.isFinite(value.deadline) ? value : undefined;
    } catch { return; }
  },
  sync(role, token, status) {
    if (sessionStore.token(role) !== token) return;
    const id = claims(token).jti;
    if (!id || ![status.idle_expires_at, status.expires_at, status.server_time].every(Number.isFinite)) return;
    if ((sessionStore.idle(role, token)?.serverTime ?? 0) > status.server_time) return;
    const remaining = Math.min(status.idle_expires_at, status.expires_at) - status.server_time;
    if (remaining <= 0) { sessionStore.clear(role, token, "idle"); return; }
    window.localStorage.setItem(`${keys[role]}:idle`, JSON.stringify({
      id, deadline: Date.now() + remaining * 1000, serverTime: status.server_time,
    }));
    window.dispatchEvent(new Event(changed));
  },
  notice(role) {
    if (typeof window === "undefined") return;
    try {
      const value = JSON.parse(window.localStorage.getItem(`${keys[role]}:notice`) ?? "null");
      if (!value || Date.now() - value.at > 24 * 60 * 60 * 1000) return;
      return value.reason === "idle" ? "Phiên đã hết hạn do không hoạt động. Vui lòng đăng nhập lại."
        : "Phiên đăng nhập đã hết hạn hoặc không còn hợp lệ. Vui lòng đăng nhập lại.";
    } catch { return; }
  },
  expire() {
    for (const role of roles) {
      const token = sessionStore.token(role);
      if (!token) continue;
      try {
        const payload = claims(token);
        if (typeof payload.exp !== "number" || payload.exp * 1000 <= Date.now()) sessionStore.clear(role, token, "expired");
        else {
          const idle = sessionStore.idle(role, token);
          if (!idle || idle.deadline <= Date.now()) sessionStore.clear(role, token, "idle");
        }
      } catch { sessionStore.clear(role, token, "expired"); }
    }
  },
  subscribe(listener: () => void) {
    const storage = (event: StorageEvent) => {
      if (event.storageArea === window.localStorage && (event.key === null || Object.values(keys).some(key => event.key === key || event.key === `${key}:idle`))) listener();
    };
    window.addEventListener("storage", storage);
    window.addEventListener(changed, listener);
    return () => {
      window.removeEventListener("storage", storage);
      window.removeEventListener(changed, listener);
    };
  },
};

export function pageSessionRole(pathname: string): SessionRole {
  if (pathname === "/admin" || pathname.startsWith("/admin/")) return "admin";
  if (pathname === "/staff" || pathname.startsWith("/staff/")) return "staff";
  if (pathname === "/report-bug") return "staff";
  return "customer";
}

export function sessionLoginPath(pathname: string): string | undefined {
  if (pathname === "/admin/login" || pathname === "/staff/login") return;
  if (pathname === "/admin" || pathname.startsWith("/admin/")) return "/admin/login";
  if (pathname === "/staff" || pathname.startsWith("/staff/") || pathname === "/report-bug") return "/staff/login";
  if (pathname === "/account" || pathname === "/history" || pathname.startsWith("/history/")) return "/login";
}
