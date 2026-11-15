import { currentPage, safeReturnTo } from "./login-return";

type Form = "deposit" | "installment";
type Fields = Record<string, string | number | boolean>;
const forms: Form[] = ["deposit", "installment"];
const key = (form: Form) => `xe-x-login-draft:${form}`;
const maxAge = 30 * 60 * 1000;

function subject(token?: string): string | undefined {
  try {
    const sub = JSON.parse(atob(token!.split(".")[1].replace(/-/g, "+").replace(/_/g, "/"))).sub;
    return typeof sub === "string" && sub ? sub : undefined;
  } catch { return; }
}

function load(form: Form): { path: string; owner: string; at: number; fields: Fields } | undefined {
  const saved = JSON.parse(window.sessionStorage.getItem(key(form)) ?? "null");
  if (!saved || typeof saved.owner !== "string" || !Number.isFinite(saved.at) ||
      Date.now() - saved.at < 0 || Date.now() - saved.at > maxAge ||
      safeReturnTo(saved.path) !== saved.path || new URL(saved.path, "https://return.invalid").pathname !== `/${form}` ||
      !saved.fields || typeof saved.fields !== "object" || Array.isArray(saved.fields) ||
      !Object.values(saved.fields).every(v => typeof v === "string" || typeof v === "boolean" || (typeof v === "number" && Number.isFinite(v)))) return;
  return saved;
}

/** Only explicit login navigation saves these fields; never persist passwords or consent. */
export function saveLoginDraft(form: Form, fields: Fields): boolean {
  try {
    const path = safeReturnTo(currentPage());
    if (!path) return false;
    window.sessionStorage.setItem(key(form), JSON.stringify({ path, owner: "guest", at: Date.now(), fields }));
    return true;
  } catch { return false; }
}

export function claimLoginDrafts(destination: string, token: string, customer: boolean) {
  for (const form of forms) {
    try {
      const saved = load(form), owner = subject(token);
      if (customer && saved?.owner === "guest" && saved.path === destination && owner) {
        window.sessionStorage.setItem(key(form), JSON.stringify({ ...saved, owner }));
      } else window.sessionStorage.removeItem(key(form));
    } catch { /* Disabled storage must not prevent login. */ }
  }
}

export function takeLoginDraft(form: Form, token?: string): Fields | undefined {
  try {
    const saved = load(form);
    window.sessionStorage.removeItem(key(form));
    if (saved && saved.owner === subject(token) && saved.path === currentPage()) return saved.fields;
  } catch { /* A broken draft must never block the form. */ }
}

/** Capture header login/register links as well as the form's own login button. */
export function captureLoginDraft(form: Form, fields: Fields, onFailure: () => void): () => void {
  const capture = (event: MouseEvent) => {
    const anchor = event.target instanceof Element ? event.target.closest("a") : null;
    if (!anchor) return;
    const target = new URL(anchor.href, window.location.href);
    if (target.origin !== window.location.origin || !["/login", "/register"].includes(target.pathname) ||
        target.searchParams.get("returnTo") !== currentPage()) return;
    if (!saveLoginDraft(form, fields)) { event.preventDefault(); onFailure(); }
  };
  document.addEventListener("click", capture, true);
  return () => document.removeEventListener("click", capture, true);
}
