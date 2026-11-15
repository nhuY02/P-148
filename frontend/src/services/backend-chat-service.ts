import type { ChatProgress, ChatReply, ChatService, ChatStreamEvent, ChatTurnInput, ChatTurnResult, ChatSuggestedAction } from "@/services/chat-service";
import { catalogApi, publicErrorMessage, requestProposedApi, type ApiChatResponse } from "@/services/proposed-api";
import { authApi } from "@/services/auth-api";

function safeSourceUrl(value: string | null | undefined): string | undefined {
  if (!value) return undefined;
  try {
    const url = new URL(value);
    return url.protocol === "https:" || url.protocol === "http:" ? url.href : undefined;
  } catch {
    return undefined;
  }
}

function chatRequestBody(input: ChatTurnInput) {
  return {
    message: input.message,
    conversation_id: input.conversationId,
    session_token: input.sessionToken,
    ...(input.actionId ? { action_id: input.actionId } : {}),
  };
}

const stageMinimumMs: Record<ChatProgress["stage"], number> = {
  rule_based: 700,
  jev_classifier: 1000,
  tools: 500,
  llm_executor: 1100,
  response: 400,
};

function wait(ms: number) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

function streamServiceError(message: string): Error {
  const error = new Error(message);
  error.name = "ChatStreamServiceError";
  return error;
}

async function mapChatResult(result: ApiChatResponse, input: ChatTurnInput): Promise<ChatTurnResult> {
  let cardWarning = "";
  const recommendations = result.recommendations?.length
    ? await catalogApi.vehicles()
      .then(items => result.recommendations!.flatMap(item => {
        const vehicle = items.find(candidate => candidate.id === item.vehicle_id);
        return vehicle ? [{ vehicle, reasons: item.reasons }] : [];
      }))
      .catch(() => {
        cardWarning = "\n\nChưa tải được thẻ xe. Hội thoại đã được lưu; bạn có thể tiếp tục hỏi hoặc thử mở danh mục xe sau.";
        return [];
      })
    : [];

  const sourceIds = new Set<string>();
  const sources = (result.sources ?? []).flatMap(source => {
    if (!source?.source_id || sourceIds.has(source.source_id)) return [];
    sourceIds.add(source.source_id);
    return [{
      sourceId: source.source_id,
      title: source.title?.trim() || "Tài liệu tham khảo",
      url: safeSourceUrl(source.url),
    }];
  });

  const actionIds = new Set<string>();
  const suggestedActions = (result.suggested_actions ?? []).flatMap<ChatSuggestedAction>(action => {
    if (!action?.action_id || !action.label?.trim()) return [];
    if (actionIds.has(action.action_id)) return [];
    if (action.action_type === "open_url") {
      // Finance/history pages on this site only, never remote or executable URLs.
      if (!action.href || !/^\/(?:installment(?:\?[^\s\\#]*)?|history)$/.test(action.href)) return [];
      actionIds.add(action.action_id);
      return [{ actionId: action.action_id, label: action.label.trim(), actionType: "open_url", href: action.href }];
    }
    if (action.action_type !== "send_message" || !action.prompt?.trim()) return [];
    actionIds.add(action.action_id);
    return [{
      actionId: action.action_id,
      label: action.label.trim(),
      prompt: action.prompt.trim(),
      actionType: "send_message" as const,
    }];
  }).slice(0, 3);

  const reply: ChatReply = {
    text: result.response + cardWarning,
    ...(sources.length ? { sources } : {}),
    ...(suggestedActions.length ? { suggestedActions } : {}),
    ...(recommendations.length ? { recommendations } : {}),
  };
  return {
    conversationId: result.conversation_id ?? undefined,
    sessionToken: result.session_token ?? input.sessionToken,
    profile: input.profile,
    replies: [reply],
    showUserMessage: true,
  };
}

export const backendChatService: ChatService = {
  getWelcomeMessage: () => "Bạn cứ hỏi tự nhiên về xe điện VinFast hoặc kể nhu cầu của mình. Mình sẽ dựa vào thông tin xe đã xác minh để tư vấn.",
  getComposerState: () => ({ placeholder: "Hỏi mình về xe hoặc nhu cầu của bạn…", options: ["Đề cử xe cho tôi", "Tìm cửa hàng VinFast Huy Hiệu", "Chính sách bảo hành pin"] }),
  async sendMessage(input: ChatTurnInput): Promise<ChatTurnResult> {
    const result = await requestProposedApi<ApiChatResponse>("/chat", {
      method: "POST",
      token: authApi.token() ?? input.sessionToken,
      body: chatRequestBody(input),
      timeoutMs: 120000,
    });
    return mapChatResult(result, input);
  },
  async *streamMessage(input: ChatTurnInput, signal: AbortSignal): AsyncIterable<ChatStreamEvent> {
    const base = process.env.NEXT_PUBLIC_API_BASE_URL;
    if (!base) throw new Error("Dịch vụ tư vấn tạm thời chưa sẵn sàng. Chị thử lại sau nhé.");
    const token = authApi.token() ?? input.sessionToken;
    const controller = new AbortController();
    const onAbort = () => controller.abort();
    signal.addEventListener("abort", onAbort, { once: true });
    const timeout = setTimeout(() => controller.abort(), 120000);
    let reader: ReadableStreamDefaultReader<Uint8Array> | undefined;
    let completed = false;
    let stage = "connection";
    try {
      const response = await fetch(new URL("/api/v1/chat/stream", base), {
        method: "POST",
        headers: {
          Accept: "text/event-stream",
          "Content-Type": "application/json",
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: JSON.stringify(chatRequestBody(input)),
        signal: controller.signal,
        cache: "no-store",
      });
      if (!response.ok) {
        if (response.status === 401) {
          const { sessionStore } = await import("@/services/session-store");
          sessionStore.reject(token, response.headers?.get("X-Session-Reason") === "idle" ? "idle" : "expired");
        }
        const payload = await response.json().catch(() => null) as { detail?: unknown } | null;
        throw streamServiceError(publicErrorMessage(response.status, payload?.detail));
      }
      if (!response.body) throw new Error("Chưa nhận được câu trả lời. Chị thử tải lại trang hoặc dùng trình duyệt khác nhé.");
      const stageStartedAt = new Map<ChatProgress["stage"], number>();

      const dispatch = async function* (block: string): AsyncGenerator<ChatStreamEvent> {
        const data = block.split(/\r?\n/)
          .filter(line => line.startsWith("data:"))
          .map(line => line.slice(5).trimStart())
          .join("\n");
        if (!data) return;
        const event = JSON.parse(data) as {
          type?: string;
          stage?: ChatProgress["stage"];
          status?: ChatProgress["status"];
          label?: string;
          data?: ApiChatResponse;
          message?: string;
        };
        if (event.type === "progress" && event.stage && event.status && event.label) {
          if (event.status === "running") {
            stageStartedAt.set(event.stage, performance.now());
          } else {
            const elapsed = performance.now() - (stageStartedAt.get(event.stage) ?? performance.now());
            const minimum = stageStartedAt.has(event.stage) ? stageMinimumMs[event.stage] : 300;
            await wait(Math.max(0, minimum - elapsed));
            stageStartedAt.delete(event.stage);
          }
          yield { type: "progress", stage: event.stage, status: event.status, label: event.label };
        } else if (event.type === "complete" && event.data) {
          clearTimeout(timeout);
          stage = "response";
          yield { type: "progress", stage: "response", status: "running", label: "Đang hoàn thiện câu trả lời và dữ liệu hiển thị…" };
          const result = await mapChatResult(event.data, input);
          yield { type: "progress", stage: "response", status: "complete", label: "Câu trả lời đã sẵn sàng." };
          completed = true;
          if (typeof window !== "undefined") window.dispatchEvent(new CustomEvent("dai:trial-event", {
            detail: { name: "chat_completed", token },
          }));
          yield { type: "complete", result };
        } else if (event.type === "error") {
          throw streamServiceError(publicErrorMessage(400, event.message));
        }
      };

      reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      while (true) {
        stage = "connection";
        const { value, done } = await reader.read();
        buffer += decoder.decode(value, { stream: !done });
        let boundary = /\r?\n\r?\n/.exec(buffer);
        while (boundary) {
          const block = buffer.slice(0, boundary.index);
          buffer = buffer.slice(boundary.index + boundary[0].length);
          stage = "parse";
          for await (const event of dispatch(block)) yield event;
          if (completed) return;
          boundary = /\r?\n\r?\n/.exec(buffer);
        }
        if (done) break;
      }
      if (buffer.trim()) {
        stage = "parse";
        for await (const event of dispatch(buffer)) yield event;
      }
      if (!completed) {
        const error = new Error("Kết nối kết thúc trước khi nhận đủ câu trả lời. Hội thoại vẫn được giữ; vui lòng thử lại sau.");
        error.name = "ChatStreamIncompleteError";
        throw error;
      }
    } catch (cause) {
      if (!completed && !signal.aborted && typeof window !== "undefined") window.dispatchEvent(new CustomEvent("dai:trial-event", {
        detail: { name: "chat_failed", token },
      }));
      if (cause instanceof Error && cause.name.startsWith("ChatStream")) throw cause;
      const error = new Error(controller.signal.aborted
        ? "Lượt tư vấn mất quá lâu hoặc kết nối đã dừng. Hội thoại vẫn được giữ; chưa thể xác nhận kết quả của lượt này."
        : stage === "parse" ? "Dữ liệu trả về chưa đọc được đầy đủ. Hội thoại vẫn được giữ; vui lòng thử lại sau."
        : stage === "response" ? "Chưa hiển thị được kết quả trả về. Hội thoại vẫn được giữ; vui lòng thử lại sau."
        : "Kết nối tới dịch vụ tư vấn bị gián đoạn. Hội thoại vẫn được giữ; chưa thể xác nhận kết quả của lượt này.");
      error.name = controller.signal.aborted ? "ChatStreamTimeoutError" : stage === "parse" ? "ChatStreamParseError"
        : stage === "response" ? "ChatStreamResponseError" : "ChatStreamConnectionError";
      throw error;
    } finally {
      if (reader) {
        void reader.cancel().catch(() => {});
        reader.releaseLock();
      }
      clearTimeout(timeout);
      signal.removeEventListener("abort", onAbort);
    }
  },
};
