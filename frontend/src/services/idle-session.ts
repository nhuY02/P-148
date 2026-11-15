import { requestProposedApi } from "@/services/proposed-api";
import { sessionStore, type SessionDeadline, type SessionRole } from "@/services/session-store";

// Only explicit user input renews a session. Polls, focus and websocket pings never do.
export function watchIdleSession(role: SessionRole, token: string): () => void {
  let stopped = false;
  let lastSent = 0;
  let inFlight = false;
  let pendingActivity = false;
  let trailing: ReturnType<typeof setTimeout> | undefined;
  const inputEvents = ["pointerdown", "keydown", "wheel", "touchmove"] as const;

  const valid = () => !stopped && sessionStore.token(role) === token;
  async function synchronize(activity: boolean) {
    if (!valid()) return;
    sessionStore.expire();
    if (!valid()) return;
    if (activity) { inFlight = true; lastSent = Date.now(); }
    try {
      const status = await requestProposedApi<SessionDeadline>(activity ? "/auth/activity" : "/auth/session", {
        method: activity ? "POST" : "GET", token,
      });
      if (valid()) sessionStore.sync(role, token, status);
    } catch { /* 401 is handled by transport. Offline never extends the known deadline. */ }
    finally { if (activity) inFlight = false; }
  }

  function flush() {
    trailing = undefined;
    if (!valid() || !pendingActivity) return;
    if (inFlight) { trailing = setTimeout(flush, 1000); return; }
    pendingActivity = false;
    void synchronize(true);
  }
  function onInput(event: Event) {
    if (!event.isTrusted || document.visibilityState !== "visible" || !valid()) return;
    sessionStore.expire();
    if (!valid()) return; // Returning after idle must not resurrect the token.
    pendingActivity = true;
    const remaining = (sessionStore.idle(role, token)?.deadline ?? 0) - Date.now();
    const wait = remaining < 30000 ? 0 : Math.max(0, 15000 - (Date.now() - lastSent));
    if (!wait && !inFlight) { if (trailing) clearTimeout(trailing); flush(); }
    else if (!trailing) trailing = setTimeout(flush, Math.max(100, wait));
  }
  function onResume() {
    if (document.visibilityState !== "visible") return;
    sessionStore.expire();
    void synchronize(false);
  }
  for (const event of inputEvents) window.addEventListener(event, onInput, { passive: true, capture: true });
  window.addEventListener("focus", onResume);
  document.addEventListener("visibilitychange", onResume);
  const timer = setInterval(() => { if (valid()) sessionStore.expire(); }, 1000);
  void synchronize(false);
  return () => {
    stopped = true;
    if (trailing) clearTimeout(trailing);
    clearInterval(timer);
    for (const event of inputEvents) window.removeEventListener(event, onInput, { capture: true });
    window.removeEventListener("focus", onResume);
    document.removeEventListener("visibilitychange", onResume);
  };
}
