"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { VehicleCard } from "@/features/vehicles/VehicleCard";
import type { ChatService, ChatTurnResult, ChatTurnInput } from "@/services/chat-service";
import { backendChatService } from "@/services/backend-chat-service";
import { authApi } from "@/services/auth-api";
import { readConsultationSession, writeConsultationSession, type ChatMessage } from "./consultation-session";

export function ConsultationExperience({ chatService = backendChatService }: { chatService?: ChatService }) {
  const [messages, setMessages] = useState<ChatMessage[]>([
    { id: 1, role: "assistant", text: chatService.getWelcomeMessage() },
  ]);
  const [draft, setDraft] = useState("");
  const [sending, setSending] = useState(false);
  const sendingRef = useRef(false);
  const nextId = useRef(2);
  const conversation = useRef<{ conversationId?: string; sessionToken?: string }>({});
  const transcriptRef = useRef<HTMLDivElement>(null);
  const latestReplyRef = useRef<HTMLDivElement>(null);
  const latestReply = messages.findLast(message => message.role === "assistant");
  const [restored, setRestored] = useState(false);
  const sessionOwner = useRef<string | undefined>(undefined);

  useEffect(() => {
    sessionOwner.current = authApi.token();
    const saved = readConsultationSession(sessionOwner.current);
    if (saved) {
      setMessages(saved.messages);
      setDraft(saved.draft);
      conversation.current = saved.conversation;
      nextId.current = saved.nextId;
    }
    setRestored(true);
  }, []);

  useEffect(() => {
    if (restored && !sending) writeConsultationSession({ messages, draft, conversation: conversation.current, nextId: nextId.current }, sessionOwner.current);
  }, [messages, draft, sending, restored]);

  useEffect(() => {
    const transcript = transcriptRef.current;
    const reply = latestReplyRef.current;
    if (!restored || !transcript || !reply) return;
    // Reveal the beginning of the reply, including when cards make it tall.
    // Progress updates keep the same id/pending state and do not pull the reader.
    transcript.scrollTop = Math.max(0, transcript.scrollTop + reply.getBoundingClientRect().top
      - transcript.getBoundingClientRect().top - 12);
  }, [latestReply?.id, latestReply?.pending, restored]);

  const send = async (raw: string, actionId?: string) => {
    const text = raw.trim();
    if (!text || sendingRef.current) return;
    sendingRef.current = true;
    setSending(true);
    setDraft("");

    const history = messages.slice(1).filter(message => !message.pending && !message.failed)
      .slice(-20).map(message => ({ role: message.role, content: message.text }));
    const userId = nextId.current++;
    const pendingId = nextId.current++;
    setMessages(current => [
      ...current,
      { id: userId, role: "user", text },
      { id: pendingId, role: "assistant", text: "Mình đang xử lý câu trả lời…", pending: true, progress: [] },
    ]);

    try {
      const input: ChatTurnInput = {
        message: text,
        history,
        profile: {},
        vehicles: [],
        ...conversation.current,
        actionId: actionId === "finance-assisted" || actionId === "finance-retry" ? actionId : undefined,
      };
      let turn: ChatTurnResult | undefined;
      if (chatService.streamMessage) {
        const controller = new AbortController();
        for await (const event of chatService.streamMessage(input, controller.signal)) {
          if (event.type === "progress") {
            const progressEvent = event;
            setMessages(current => current.map(message => {
              if (message.id !== pendingId) return message;
              const progress = [...(message.progress ?? [])];
              const index = progress.findIndex(item => item.stage === progressEvent.stage);
              if (index >= 0) progress[index] = progressEvent;
              else progress.push(progressEvent);
              return { ...message, progress };
            }));
          } else if (event.type === "complete") {
            turn = event.result;
            break;
          }
        }
      } else {
        turn = await chatService.sendMessage(input);
      }
      if (!turn) throw new Error("Luồng chat kết thúc mà không có câu trả lời.");
      if (!turn.replies.length) throw new Error("Chưa nhận được câu trả lời. Chị thử gửi lại sau nhé.");
      conversation.current = { conversationId: turn.conversationId, sessionToken: turn.sessionToken };
      const replies: ChatMessage[] = turn.replies.map((reply, index) => ({
        id: index === 0 ? pendingId : nextId.current++,
        role: "assistant",
        ...reply,
      }));
      setMessages(current => current.flatMap(message => message.id === pendingId ? replies : [message]));
    } catch (cause) {
      console.warn("chat_turn_failed", { errorType: cause instanceof Error ? cause.name : "UnknownError" });
      const failureText = cause instanceof Error && cause.name.startsWith("ChatStream")
        ? cause.message : "Chưa hiển thị được câu trả lời. Hội thoại vẫn được giữ; bạn có thể thử lại sau.";
      setMessages(current => current.map(message => message.id === userId ? { ...message, failed: true } : message.id === pendingId
        ? { ...message, text: failureText, pending: false, failed: true }
        : message));
      setDraft(text);
    } finally {
      sendingRef.current = false;
      setSending(false);
    }
  };

  const onSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    void send(draft);
  };
  const starterSuggestions = messages.length === 1 ? chatService.getComposerState({}).options : [];

  return (
    <div className="chat-layout">
      <section className="chat-panel" aria-label="Hội thoại tư vấn">
        <div className="chat-head">
          <div><span className="eyebrow">Trợ lý tư vấn</span><h1>Hỏi về xe điện VinFast</h1></div>
          <span className="badge">Tư vấn bằng AI</span>
        </div>
        <div className="chat-transcript" ref={transcriptRef} role="log" aria-label="Tin nhắn tư vấn" aria-live="polite" aria-relevant="additions text">
          {messages.map(message => (
            <div
              key={message.id}
              ref={message.id === latestReply?.id ? latestReplyRef : undefined}
              className={`chat-message chat-message--${message.role} ${message.recommendations?.length ? "chat-message--wide" : ""} ${message.pending ? "chat-message--pending" : ""}`}
            >
              <span className="chat-speaker">{message.role === "assistant" ? "Trợ lý" : "Bạn"}</span>
              <p role={message.pending ? "status" : message.failed ? "alert" : undefined}>{message.text}</p>
              {message.pending ? (
                <>
                  <span className="chat-typing" aria-hidden="true"><span /><span /><span /></span>
                  {message.progress?.length ? (
                    <ol className="chat-progress" aria-label="Các bước xử lý câu hỏi">
                      {message.progress.map(step => (
                        <li key={step.stage} className={`chat-progress--${step.status}`}>
                          <span aria-hidden="true">{step.status === "complete" ? "✓" : step.status === "running" ? "◌" : step.status === "error" ? "!" : "·"}</span>
                          {step.label}
                        </li>
                      ))}
                    </ol>
                  ) : null}
                </>
              ) : null}

              {message.sources?.length ? (
                <section className="chat-sources" aria-label="Nguồn của câu trả lời">
                  <h2>Nguồn</h2>
                  <ul>
                    {message.sources.map(source => (
                      <li key={source.sourceId}>
                        {source.url ? (
                          <a href={source.url} target="_blank" rel="noopener noreferrer">{source.title}</a>
                        ) : <span>{source.title}</span>}
                      </li>
                    ))}
                  </ul>
                </section>
              ) : null}

              {message.suggestedActions?.length && message.id === messages[messages.length - 1]?.id ? (
                <div className="chat-followups" aria-label="Lựa chọn tiếp theo">
                  <span className="chat-followups-label">Bạn có thể chọn</span>
                  <div className="chat-suggestions">
                    {message.suggestedActions.map(action => action.actionType === "open_url" ? (
                      <Link className="chat-chip" key={action.actionId} href={action.href}>{action.label}</Link>
                    ) : (
                      <button
                        className="chat-chip"
                        type="button"
                        key={action.actionId}
                        onClick={() => void send(action.prompt, action.actionId)}
                        disabled={sending}
                      >{action.label}</button>
                    ))}
                  </div>
                </div>
              ) : null}

              {message.recommendations?.length ? (
                <div className="recommendation-grid">
                  {message.recommendations.map(({ vehicle, reasons }) => (
                    <VehicleCard key={vehicle.id} vehicle={vehicle} reasons={reasons} />
                  ))}
                </div>
              ) : null}
              {message.links?.map(link => <Link key={link.href} className="button button-secondary" href={link.href}>{link.label}</Link>)}
              {(message.action === "cost" || message.recommendations?.length) && (
                <div className="cluster chat-next-actions">
                  <Link className="button button-secondary" href="/cost">Chi phí</Link>
                  <Link className="button button-secondary" href="/compare">So sánh</Link>
                  <Link className="button button-secondary" href="/installment">Trả góp</Link>
                  <Link className="button button-secondary" href="/stores">Cửa hàng</Link>
                </div>
              )}
            </div>
          ))}
        </div>
        <div className="chat-controls">
          <form className="chat-composer" onSubmit={onSubmit}>
            <label className="sr-only" htmlFor="chat-input">Tin nhắn của bạn</label>
            <input
              id="chat-input"
              className="input"
              value={draft}
              onChange={event => setDraft(event.target.value)}
              placeholder={chatService.getComposerState({}).placeholder}
              maxLength={5000}
              disabled={sending || !restored}
            />
            <button className="button button-primary" type="submit" disabled={!draft.trim() || sending}>
              {sending ? "Đang xử lý…" : "Gửi"}
            </button>
          </form>
          {starterSuggestions.length ? (
            <div className="chat-suggestions" aria-label="Câu hỏi gợi ý ban đầu">
              {starterSuggestions.map(option => (
                <button className="chat-chip" type="button" key={option} onClick={() => void send(option)} disabled={sending}>
                  {option}
                </button>
              ))}
            </div>
          ) : null}
        </div>
      </section>
      <aside className="panel chat-sidebar">
        <span className="eyebrow">Thông tin</span>
        <h2>Dữ liệu có nguồn</h2>
        <p>Trợ lý tra cứu danh mục xe và tài liệu chính hãng. Với tư vấn xe, hãy nêu rõ ngân sách, quãng đường mỗi ngày và điều kiện sạc.</p>
        <p className="microcopy">Các ước tính là tham khảo và có thể cần nhân viên xác nhận. Thông tin nguồn hiển thị trong phản hồi khi có.</p>
        <button
          className="button button-secondary"
          type="button"
          onClick={() => {
            conversation.current = {};
            setMessages([{ id: nextId.current++, role: "assistant", text: chatService.getWelcomeMessage() }]);
            setDraft("");
          }}
          disabled={sending}
        >Xóa hội thoại</button>
      </aside>
    </div>
  );
}
