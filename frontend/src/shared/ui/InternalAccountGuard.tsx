"use client";

import { useEffect, useState, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { authApi } from "@/services/auth-api";

export function InternalAccountGuard({ children, role, token, pathname }: {
  children: ReactNode; role: "staff" | "admin"; token: string; pathname: string;
}) {
  const router = useRouter();
  const [checkedPath, setCheckedPath] = useState("");
  const [error, setError] = useState(false);
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    let cancelled = false;
    setError(false);
    authApi.meWithToken(token).then(user => {
      if (cancelled) return;
      if (user.must_change_password && pathname !== `/${role}/account`) router.replace(`/${role}/account`);
      else setCheckedPath(pathname);
    }).catch(() => { if (!cancelled) setError(true); });
    return () => { cancelled = true; };
  }, [token, role, pathname, router, retry]);
  if (error) return <div className="container staff-account-page"><p role="alert">Chưa tải được tài khoản. Vui lòng thử lại.</p><button className="button button-secondary" onClick={() => setRetry(v => v + 1)}>Thử lại</button></div>;
  if (checkedPath !== pathname) return <p role="status">Đang kiểm tra tài khoản…</p>;
  return children;
}
