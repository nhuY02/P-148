import type { SessionRole } from "./session-store";

/** Navigation policy only; API authorization remains enforced by the backend. */
export function safeReturnTo(value: unknown, role: SessionRole = "customer"): string | undefined {
  if (typeof value !== "string" || value.length > 4096 || !value.startsWith("/") || value.startsWith("//")) return;
  try {
    const decoded = decodeURIComponent(value);
    if (/[\\\u0000-\u0020\u007f]/.test(value) || /[\\\u0000-\u001f\u007f]/.test(decoded)) return;
    const rawPath = value.split(/[?#]/, 1)[0];
    if (/%(?:2f|5c|25)/i.test(rawPath)) return;
    const url = new URL(value, "https://return.invalid");
    if (url.origin !== "https://return.invalid") return;
    const path = decodeURIComponent(url.pathname).replace(/\/$/, "") || "/";
    const allowed = role === "admin" ? ["/admin", "/admin/account"]
      : role === "staff" ? ["/staff", "/staff/account", "/report-bug"]
      : ["/", "/advisor", "/vehicles", "/compare", "/cost", "/installment", "/deposit", "/stores", "/terms", "/account", "/history"];
    if (!allowed.includes(path) && !(role === "customer" && /^\/(vehicles|history)\/[^/]+$/.test(path))) return;
    return url.pathname + url.search + url.hash;
  } catch { return; }
}

export function loginDestination(role: SessionRole, returnTo?: unknown, mustChangePassword = false): string {
  if (mustChangePassword && role !== "customer") return `/${role}/account`;
  return safeReturnTo(returnTo, role) ?? (role === "customer" ? "/" : `/${role}`);
}

export function authPageHref(page: string, returnTo?: unknown): string {
  const role = page.startsWith("/admin/") ? "admin" : page.startsWith("/staff/") ? "staff" : "customer";
  const destination = safeReturnTo(returnTo, role);
  return destination ? `${page}?returnTo=${encodeURIComponent(destination)}` : page;
}

export function currentPage(): string {
  return window.location.pathname + window.location.search + window.location.hash;
}

export function requestedReturnTo(): string | undefined {
  if (typeof window === "undefined") return;
  const params = new URLSearchParams(window.location.search);
  return params.getAll("returnTo").length === 1 ? params.get("returnTo") ?? undefined : undefined;
}
