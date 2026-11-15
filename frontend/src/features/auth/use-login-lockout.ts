"use client";

import { useEffect, useState } from "react";
import { ApiRequestError } from "@/services/proposed-api";

export const normalizeLoginEmail = (email: string) => email.trim().toLowerCase();
export const formatLoginWait = (seconds: number) =>
  `${Math.floor(seconds / 60).toString().padStart(2, "0")}:${(seconds % 60).toString().padStart(2, "0")}`;

export function useLoginLockout(email: string) {
  const [deadlines, setDeadlines] = useState<Record<string, number>>({});
  const [now, setNow] = useState(0);
  const deadline = deadlines[normalizeLoginEmail(email)] ?? 0;
  const remaining = Math.max(0, Math.ceil((deadline - now) / 1000));
  useEffect(() => {
    if (!deadline) return;
    const update = () => setNow(Date.now());
    update();
    if (deadline <= Date.now()) return;
    const timer = window.setInterval(() => {
      update();
      if (Date.now() >= deadline) window.clearInterval(timer);
    }, 250);
    window.addEventListener("focus", update);
    return () => { window.clearInterval(timer); window.removeEventListener("focus", update); };
  }, [deadline]);

  function recordLock(cause: unknown, attemptedEmail: string) {
    if (!(cause instanceof ApiRequestError) || cause.status !== 429 || cause.retry?.code !== "account_locked") return false;
    const receivedAt = Date.now();
    setNow(receivedAt);
    setDeadlines(previous => ({ ...previous,
      [normalizeLoginEmail(attemptedEmail)]: receivedAt + cause.retry!.afterSeconds * 1000,
    }));
    return true;
  }

  return { locked: remaining > 0, remaining, recordLock };
}
