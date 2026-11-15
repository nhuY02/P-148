"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { authApi } from "@/services/auth-api";
import { invalidateAccountData } from "@/features/history/account-data-cache";
import { authPageHref, currentPage } from "@/services/login-return";
import {
  connectNotificationsWs,
  notificationApi,
  type NotificationItem,
} from "@/services/notification-api";

function formatRelativeTime(dateString: string): string {
  try {
    const date = new Date(dateString);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffSec = Math.floor(diffMs / 1000);
    const diffMin = Math.floor(diffSec / 60);
    const diffHours = Math.floor(diffMin / 60);
    const diffDays = Math.floor(diffHours / 24);

    if (diffSec < 45) return "Vừa xong";
    if (diffMin < 60) return `${diffMin} phút trước`;
    if (diffHours < 24) return `${diffHours} giờ trước`;
    if (diffDays === 1) return "Hôm qua";
    if (diffDays < 7) return `${diffDays} ngày trước`;
    return date.toLocaleDateString("vi-VN", {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
    });
  } catch {
    return dateString;
  }
}

export function NotificationBell() {
  const router = useRouter();
  const [isOpen, setIsOpen] = useState(false);
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [pulse, setPulse] = useState(false);
  const [token, setToken] = useState<string | undefined>(undefined);
  const containerRef = useRef<HTMLDivElement>(null);

  // Sync token from localStorage
  useEffect(() => {
    const currentToken = authApi.token();
    setToken(currentToken);

    const onStorage = () => {
      setToken(authApi.token());
    };
    window.addEventListener("storage", onStorage);
    return () => window.removeEventListener("storage", onStorage);
  }, []);

  // Fetch initial notifications & establish WebSocket when token exists
  useEffect(() => {
    if (!token) {
      setItems([]);
      setUnreadCount(0);
      return;
    }

    // 1. Initial REST fetch
    notificationApi
      .list()
      .then((res) => {
        setItems(res.items);
        setUnreadCount(res.unread_count);
      })
      .catch(() => {
        // user might not be logged in or network error
      });

    // 2. Real-time WebSocket connection
    const cleanupWs = connectNotificationsWs(
      token,
      (newNotif, count) => {
        setItems((prev) => [newNotif, ...prev.filter((i) => i.id !== newNotif.id)]);
        setUnreadCount(count);
        setPulse(true);
        setTimeout(() => setPulse(false), 2000);
      },
      (initialCount) => {
        setUnreadCount(initialCount);
      }
    );

    return () => {
      cleanupWs();
    };
  }, [token]);

  // Click outside to close popover
  useEffect(() => {
    if (!isOpen) return;

    function handleClickOutside(event: MouseEvent) {
      if (
        containerRef.current &&
        !containerRef.current.contains(event.target as Node)
      ) {
        setIsOpen(false);
      }
    }

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setIsOpen(false);
      }
    }

    document.addEventListener("mousedown", handleClickOutside);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [isOpen]);

  const handleToggle = () => {
    if (!token) {
      // If not logged in, navigate to login
      router.push(authPageHref("/login", currentPage()));
      return;
    }
    setIsOpen((prev) => !prev);
  };

  const handleMarkAllRead = async () => {
    try {
      await notificationApi.markAllRead();
      setItems((prev) => prev.map((item) => ({ ...item, is_read: true })));
      setUnreadCount(0);
    } catch {
      // ignore
    }
  };

  const handleItemClick = async (item: NotificationItem) => {
    if (!item.is_read) {
      try {
        await notificationApi.markRead(item.id);
        setItems((prev) =>
          prev.map((i) => (i.id === item.id ? { ...i, is_read: true } : i))
        );
        setUnreadCount((prev) => Math.max(0, prev - 1));
      } catch {
        // ignore
      }
    }
    setIsOpen(false);
    if (item.link || item.lead_id) {
      invalidateAccountData();
      const destination = item.link || "/history";
      const historyDestination = destination.startsWith("/history") ? "/history?tab=feedback" : destination;
      router.push(historyDestination);
      window.dispatchEvent(new CustomEvent("dai:show-history-tab", { detail: { tab: "feedback" } }));
    }
  };

  return (
    <div className="notif-wrapper" ref={containerRef}>
      <button
        className={`header-icon-btn notif-bell-btn${pulse ? " notif-bell-btn--pulse" : ""}`}
        type="button"
        aria-label={
          unreadCount > 0
            ? `Thông báo: có ${unreadCount} thông báo chưa đọc`
            : "Thông báo"
        }
        aria-haspopup="true"
        aria-expanded={isOpen}
        onClick={handleToggle}
        title={unreadCount > 0 ? `${unreadCount} thông báo mới` : "Thông báo"}
      >
        <svg
          width="20"
          height="20"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9" />
          <path d="M13.73 21a2 2 0 0 1-3.46 0" />
        </svg>

        {unreadCount > 0 && (
          <span className="notif-badge" aria-hidden="true">
            {unreadCount > 9 ? "9+" : unreadCount}
          </span>
        )}
      </button>

      {isOpen && (
        <div className="notif-popover" role="dialog" aria-label="Danh sách thông báo">
          <div className="notif-popover-header">
            <div className="notif-popover-title">
              <strong>Thông báo</strong>
              {unreadCount > 0 && (
                <span className="notif-pill-count">{unreadCount} mới</span>
              )}
            </div>
            {unreadCount > 0 && (
              <button
                type="button"
                className="notif-mark-all-btn"
                onClick={handleMarkAllRead}
              >
                Đánh dấu đã đọc
              </button>
            )}
          </div>

          <div className="notif-popover-body">
            {!items.length ? (
              <div className="notif-empty">
                <span className="notif-empty-icon" aria-hidden="true">
                  🔔
                </span>
                <p>Chưa có thông báo nào.</p>
                <small>Khi nhân viên duyệt yêu cầu, thông báo sẽ hiển thị tại đây.</small>
              </div>
            ) : (
              <div className="notif-list">
                {items.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    className={`notif-card ${!item.is_read ? "notif-card--unread" : ""}`}
                    onClick={() => handleItemClick(item)}
                  >
                    <div className="notif-card-icon" aria-hidden="true">
                      {item.title.includes("duyệt") || item.title.includes("xác nhận") ? (
                        <span className="notif-icon-status notif-icon-status--approved">✓</span>
                      ) : item.title.includes("từ chối") ? (
                        <span className="notif-icon-status notif-icon-status--rejected">✕</span>
                      ) : (
                        <span className="notif-icon-status notif-icon-status--info">ℹ</span>
                      )}
                    </div>
                    <div className="notif-card-content">
                      <div className="notif-card-head">
                        <strong className="notif-card-title">{item.title}</strong>
                        {!item.is_read && <span className="notif-unread-dot" aria-label="Chưa đọc" />}
                      </div>
                      <p className="notif-card-desc">{item.message}</p>
                      <time className="notif-card-time">{formatRelativeTime(item.created_at)}</time>
                    </div>
                  </button>
                ))}
              </div>
            )}
          </div>

          <div className="notif-popover-footer">
            <Link
              href="/history?tab=requested"
              className="notif-view-all-link"
              onClick={() => {
                setIsOpen(false);
                invalidateAccountData();
                window.dispatchEvent(new CustomEvent("dai:show-history-tab", { detail: { tab: "requested" } }));
              }}
            >
              Xem lịch sử yêu cầu của tôi →
            </Link>
          </div>
        </div>
      )}
    </div>
  );
}
