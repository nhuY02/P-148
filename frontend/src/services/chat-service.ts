import type { ConsultationProfile, Recommendation, Vehicle } from "@/lib/types";

export type ChatComposerState = {
  placeholder: string;
  options: string[];
};

export type ChatSource = {
  sourceId: string;
  title: string;
  url?: string;
};

export type ChatSuggestedAction = {
  actionId: string;
  label: string;
} & ({
  prompt: string;
  actionType: "send_message";
} | { href: string; actionType: "open_url" });

export type ChatReply = {
  text: string;
  sources?: ChatSource[];
  suggestedActions?: ChatSuggestedAction[];
  recommendations?: Recommendation[];
  action?: "cost";
  links?: { label: string; href: string }[];
};

export type ChatTurnInput = {
  actionId?: "finance-assisted" | "finance-retry";
  conversationId?: string;
  sessionToken?: string;
  message: string;
  history?: { role: "user" | "assistant"; content: string }[];
  profile: ConsultationProfile;
  vehicles: Vehicle[];
};

export type ChatTurnResult = {
  conversationId?: string;
  sessionToken?: string;
  profile: ConsultationProfile;
  replies: ChatReply[];
  /** Whether the user turn should appear in the transcript. */
  showUserMessage: boolean;
};

export type ChatProgress = {
  stage: "rule_based" | "jev_classifier" | "tools" | "llm_executor" | "response";
  status: "running" | "complete" | "clarify" | "skipped" | "error";
  label: string;
};

export type ChatStreamEvent =
  | { type: "delta"; text: string }
  | ({ type: "progress" } & ChatProgress)
  | { type: "complete"; result: ChatTurnResult };

/** Boundary for the backend conversation behavior. */
export interface ChatService {
  getWelcomeMessage(): string;
  getComposerState(profile: ConsultationProfile): ChatComposerState;
  sendMessage(input: ChatTurnInput): Promise<ChatTurnResult>;
  /** Optional stream boundary for a backend that supports server events. */
  streamMessage?(input: ChatTurnInput, signal: AbortSignal): AsyncIterable<ChatStreamEvent>;
}
