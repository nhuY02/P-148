import { sessionStore } from "./session-store";

let enrolledToken: string | undefined;
export function setTrialTracking(token?: string) { enrolledToken = token; }

// Deliberately no retry queue, URL parameters, message text or device identity.
// Analytics failure must never reject the user's main action.
export function trackTrial(name: string, actorToken?: string) {
  try {
    if (typeof window === "undefined") return;
    actorToken ??= sessionStore.token("customer");
    const base = process.env.NEXT_PUBLIC_API_BASE_URL;
    if (!base || !actorToken || enrolledToken !== actorToken || sessionStore.token("customer") !== actorToken) return;
    void fetch(new URL("/api/v1/trial/events", base), {
      method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${actorToken}` },
      body: JSON.stringify({ id: crypto.randomUUID(), name }),
      signal: AbortSignal.timeout(5000),
    }).catch(() => {});
  } catch { /* Unsupported storage/crypto/transport cannot block the page. */ }
}

export const trialPageEvent = (path: string): string | undefined => {
  const pages: Record<string, string> = { "/": "home_view", "/advisor": "advisor_view", "/vehicles": "vehicles_view",
    "/cost": "cost_view", "/installment": "installment_view", "/stores": "stores_view",
    "/deposit": "deposit_view", "/compare": "compare_view" };
  return pages[path] ?? (/^\/vehicles\/[^/]+$/.test(path) ? "vehicle_view" : undefined);
};
