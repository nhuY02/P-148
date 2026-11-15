"use client";

import { Fragment, useEffect, useSyncExternalStore, type ReactNode } from "react";
import { usePathname, useRouter } from "next/navigation";
import { pageSessionRole, sessionLoginPath, sessionStore } from "@/services/session-store";
import { watchIdleSession } from "@/services/idle-session";
import { InternalAccountGuard } from "@/shared/ui/InternalAccountGuard";
import { authPageHref, currentPage } from "@/services/login-return";

export function SessionRoleGuard({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const role = pageSessionRole(pathname);
  const token = useSyncExternalStore<string | undefined | null>(sessionStore.subscribe, () => sessionStore.token(role), () => null);
  const login = sessionLoginPath(pathname);

  useEffect(() => {
    if (token) return watchIdleSession(role, token);
  }, [role, token]);

  useEffect(() => {
    sessionStore.expire();
    const timer = window.setInterval(sessionStore.expire, 15000);
    window.addEventListener("focus", sessionStore.expire);
    return () => {
      window.clearInterval(timer);
      window.removeEventListener("focus", sessionStore.expire);
    };
  }, []);

  useEffect(() => {
    if (login && token === undefined) router.replace(authPageHref(login, currentPage()));
  }, [login, token, router, pathname]);

  if (login && !token) return <p role="status">Đang chuyển đến trang đăng nhập…</p>;
  // Discard account data and active connections when this area's identity changes.
  return <Fragment key={`${role}:${token ?? "guest"}`}>{login && token && (role === "staff" || role === "admin")
    ? <InternalAccountGuard role={role} token={token} pathname={pathname}>{children}</InternalAccountGuard> : children}</Fragment>;
}
