"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { authApi, type UserAccount } from "@/services/auth-api";
import { ReturnToLink } from "./ReturnToLink";

function initials(name: string) {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length > 1) return `${parts[0][0]}${parts[parts.length - 1][0]}`.toLocaleUpperCase();
  return (parts[0]?.slice(0, 2) || "U").toLocaleUpperCase();
}

function resetNavigationScroll() {
  window.scrollTo({ top: 0, left: 0, behavior: "instant" });
}

function ProfileLink({ user, mobile = false }: { user: UserAccount; mobile?: boolean }) {
  const name = user.full_name?.trim() || user.email;
  return <Link className={`header-profile${mobile ? " header-profile--mobile" : ""}`} href="/account" title={name} scroll={false} onNavigate={resetNavigationScroll}>
    <span className="header-profile-avatar" aria-hidden="true">{initials(name)}</span>
    <span className="header-profile-name">{name}</span>
  </Link>;
}

export function AccountLink({ mobile = false }: { mobile?: boolean }) {
  const [user, setUser] = useState<UserAccount | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    function loadCustomer() {
      if (!authApi.token()) { setUser(null); setReady(true); return; }
      void authApi.me().then(setUser).catch(() => { setUser(null); }).finally(() => setReady(true));
    }
    function handleStorage(event: StorageEvent) {
      if (event.storageArea === window.localStorage && (event.key === null || event.key.startsWith("xe-x-"))) loadCustomer();
    }
    loadCustomer();
    window.addEventListener("storage", handleStorage);
    return () => window.removeEventListener("storage", handleStorage);
  }, []);

  if (!ready) return <span className={mobile ? "mobile-account-links" : "header-auth-actions"} aria-hidden="true" />;

  if (user) return mobile
    ? <div className="mobile-account-links"><ProfileLink user={user} mobile /></div>
    : <div className="header-auth-actions"><ProfileLink user={user} /></div>;

  return mobile
    ? <div className="mobile-account-links"><ReturnToLink>Đăng nhập</ReturnToLink><ReturnToLink register>Đăng ký</ReturnToLink></div>
    : <div className="header-auth-actions"><ReturnToLink className="header-login">Đăng nhập</ReturnToLink><ReturnToLink register className="button button-primary header-cta">Đăng Ký</ReturnToLink></div>;
}
