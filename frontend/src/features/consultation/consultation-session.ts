import type { ChatProgress, ChatReply } from "@/services/chat-service";

export type ChatMessage = ChatReply & {
  id: number;
  role: "assistant" | "user";
  pending?: boolean;
  failed?: boolean;
  progress?: ChatProgress[];
};

type ConsultationSession = {
  messages: ChatMessage[];
  draft: string;
  conversation: { conversationId?: string; sessionToken?: string };
  nextId: number;
};
const storageKey = "xe-x-consultation-session-v1";

// Scope the local transcript to its account. API ownership remains server-verified.
function ownerKey(token?: string): string {
  if (!token) return "guest";
  try {
    const payload = token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/");
    const sub = JSON.parse(atob(payload)).sub;
    return typeof sub === "string" && sub ? `account:${sub}` : "invalid";
  } catch { return "invalid"; }
}

export function readConsultationSession(token?: string): ConsultationSession | undefined {
  try {
    const raw = window.sessionStorage.getItem(storageKey);
    if (!raw) return;
    const saved = JSON.parse(raw);
    if (saved.owner !== ownerKey(token) || Date.now() - saved.savedAt > 8 * 60 * 60 * 1000) {
      window.sessionStorage.removeItem(storageKey);
      return;
    }
    const session = saved.session;
    if (!Array.isArray(session?.messages) || !session.messages.length ||
        !session.messages.every((item: ChatMessage) => typeof item?.text === "string" && Number.isInteger(item.id) &&
          (item.role === "user" || item.role === "assistant")) ||
        typeof session.draft !== "string" || !Number.isInteger(session.nextId) || !session.conversation) return;
    return session;
  } catch { return; }
}

export function writeConsultationSession(session: ConsultationSession, token?: string) {
  try {
    window.sessionStorage.setItem(storageKey, JSON.stringify({ owner: ownerKey(token), savedAt: Date.now(), session }));
  } catch { /* Storage can be disabled; keep the live conversation usable. */ }
}

export function claimGuestConsultation(token: string) {
  try {
    const saved = JSON.parse(window.sessionStorage.getItem(storageKey) ?? "null");
    if (saved?.owner !== "guest" || ownerKey(token) === "invalid") return;
    const session = readConsultationSession();
    if (session) writeConsultationSession(session, token);
  } catch { /* Login works even when transcript storage is unavailable. */ }
}
