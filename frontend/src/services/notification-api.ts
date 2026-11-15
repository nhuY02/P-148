import { requestProposedApi } from "@/services/proposed-api";
import { authApi } from "@/services/auth-api";

export interface NotificationItem {
  id: string;
  user_id: string;
  lead_id?: string | null;
  title: string;
  message: string;
  kind: string;
  link?: string | null;
  is_read: boolean;
  created_at: string;
}

export interface NotificationListResult {
  items: NotificationItem[];
  total: number;
  unread_count: number;
}

export const notificationApi = {
  list: () =>
    requestProposedApi<NotificationListResult>("/notifications", {
      token: authApi.token(),
    }),

  markRead: (id: string) =>
    requestProposedApi<{ status: string; unread_count: number }>(
      `/notifications/${encodeURIComponent(id)}/read`,
      {
        method: "PATCH",
        token: authApi.token(),
      }
    ),

  markAllRead: () =>
    requestProposedApi<{ status: string; unread_count: number }>(
      "/notifications/read-all",
      {
        method: "PATCH",
        token: authApi.token(),
      }
    ),
};

export interface WsNotificationMessage {
  type: "notification" | "connected";
  data?: NotificationItem;
  unread_count?: number;
}

/**
 * Connect to backend WebSocket for real-time notification pushes.
 * Returns an unsubscribe / cleanup function.
 */
export function connectNotificationsWs(
  token: string,
  onNotification: (notif: NotificationItem, unreadCount: number) => void,
  onConnected?: (unreadCount: number) => void
): () => void {
  if (typeof window === "undefined" || !token) {
    return () => {};
  }

  const base = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";
  const wsUrl = new URL("/api/v1/notifications/ws", base);
  wsUrl.protocol = wsUrl.protocol === "https:" ? "wss:" : "ws:";

  let socket: WebSocket | null = null;
  let heartbeatTimer: NodeJS.Timeout | null = null;
  let reconnectTimer: NodeJS.Timeout | null = null;
  let isClosedManually = false;

  function initSocket() {
    if (isClosedManually) return;

    try {
      socket = new WebSocket(wsUrl.toString());

      socket.onopen = () => {
        socket?.send(JSON.stringify({ type: "authenticate", token }));
      };

      const startHeartbeat = () => {
        if (heartbeatTimer) clearInterval(heartbeatTimer);
        // Send heartbeat ping every 25 seconds to keep connection alive
        heartbeatTimer = setInterval(() => {
          if (socket && socket.readyState === WebSocket.OPEN) {
            socket.send("ping");
          }
        }, 25000);
      };

      socket.onmessage = (event) => {
        try {
          if (event.data === "pong") return;
          const msg = JSON.parse(event.data) as WsNotificationMessage;
          if (msg.type === "connected" && typeof msg.unread_count === "number") {
            startHeartbeat();
            onConnected?.(msg.unread_count);
          } else if (msg.type === "notification" && msg.data) {
            onNotification(msg.data, msg.unread_count ?? 1);
          }
        } catch {
          // ignore non-json messages
        }
      };

      socket.onclose = (event) => {
        if (heartbeatTimer) clearInterval(heartbeatTimer);
        if (!isClosedManually && event.code !== 1008) {
          // Auto-reconnect after 3 seconds
          reconnectTimer = setTimeout(initSocket, 3000);
        }
      };

      socket.onerror = () => {
        try {
          socket?.close();
        } catch {
          // ignore
        }
      };
    } catch {
      if (!isClosedManually) {
        reconnectTimer = setTimeout(initSocket, 5000);
      }
    }
  }

  initSocket();

  return () => {
    isClosedManually = true;
    if (heartbeatTimer) clearInterval(heartbeatTimer);
    if (reconnectTimer) clearTimeout(reconnectTimer);
    if (socket) {
      try {
        socket.close();
      } catch {
        // ignore
      }
    }
  };
}
