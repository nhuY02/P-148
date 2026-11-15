"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { authApi, type UserAccount } from "@/services/auth-api";
import { BrandMark } from "@/shared/ui/BrandMark";
import { pageSessionRole } from "@/services/session-store";

export function StaffLayout({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [isAdmin, setIsAdmin] = useState(false);
  const [account, setAccount] = useState<UserAccount>();
  const [logoutError, setLogoutError] = useState("");
  const [signingOut, setSigningOut] = useState(false);
  const isAdminArea = pathname.startsWith("/admin");
  const role = pageSessionRole(pathname);
  async function logout() {
    setSigningOut(true); setLogoutError("");
    try { await authApi.logout(role); router.push(role === "admin" ? "/admin/login" : "/staff/login"); }
    catch { setLogoutError("Chưa kết nối được để đăng xuất. Vui lòng thử lại."); }
    finally { setSigningOut(false); }
  }
  useEffect(() => {
    let cancelled = false;
    const token = role === "admin" ? authApi.adminToken() : authApi.staffToken();
    if (!token) return;
    authApi.meWithToken(token).then(user => { if (!cancelled) { setIsAdmin(user.role === "admin"); setAccount(user); } }).catch(() => { if (!cancelled) { setIsAdmin(false); setAccount(undefined); } });
    return () => { cancelled = true; };
  }, [role]);
  return <div className="staff-site">
    <header className="staff-header"><div className="container staff-header-inner">
      <div className="staff-brand"><BrandMark href={isAdminArea ? "/admin" : "/staff"} /><span className="staff-header-label">{isAdminArea ? "Quản trị hệ thống" : "Khu vực nhân viên"}</span></div>
      <nav aria-label="Điều hướng nhân viên" className="staff-header-actions">
        {account && <Link className="staff-identity" href={isAdminArea ? "/admin/account" : "/staff/account"}><strong>Tài khoản</strong></Link>}
        {pathname.endsWith("/account") && <Link href={isAdminArea ? "/admin" : "/staff"}>Về khu vực làm việc</Link>}
        <Link href="/">Về trang khách</Link>
        {!isAdminArea && pathname !== "/report-bug" && <Link href="/report-bug">Báo lỗi</Link>}
        {isAdmin && !isAdminArea && <Link href="/admin">Trang Admin</Link>}
        {pathname !== "/staff/login" && pathname !== "/admin/login" && <button className="button button-secondary" type="button" disabled={signingOut} onClick={() => void logout()}>{signingOut ? "Đang đăng xuất…" : "Đăng xuất"}</button>}
      </nav>
    </div></header>
    <main className="staff-main">{logoutError && <p role="alert">{logoutError}</p>}{children}</main>
    <footer className="staff-footer"><div className="container"><div>© 2026 DaiDaiDi. All rights reserved.</div><small>{isAdminArea ? "Khu vực quản trị · DaiDaiDi" : "Khu vực nhân viên · Xử lý yêu cầu khách hàng"}</small></div></footer>
  </div>;
}
