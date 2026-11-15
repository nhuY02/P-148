import type { ReactNode } from "react";
import { BrandMark } from "@/shared/ui/BrandMark";

export function AuthLayout({ children }: { children: ReactNode }) {
  return <div className="auth-layout">
    <header className="auth-layout-header"><div className="container"><BrandMark /></div></header>
    <main className="auth-layout-main">
      <div className="auth-frame">
        <aside className="auth-visual" aria-label="DaiDaiDi đồng hành cùng bạn tìm hiểu xe điện">
          <div className="auth-visual-copy">
            <span className="auth-visual-kicker">DAIDAIDI · XE ĐIỆN</span>
            <h2>Hành trình mới, bắt đầu từ lựa chọn phù hợp.</h2>
            <p>Đăng nhập hoặc tạo tài khoản để tiếp tục khám phá xe điện VinFast cùng DaiDaiDi.</p>
          </div>
          <div className="auth-visual-orb auth-visual-orb-one" aria-hidden="true" />
          <div className="auth-visual-orb auth-visual-orb-two" aria-hidden="true" />
          <svg className="auth-visual-scooter" viewBox="0 0 520 300" fill="none" aria-hidden="true">
            <circle cx="128" cy="225" r="48" stroke="currentColor" strokeWidth="8" />
            <circle cx="403" cy="225" r="48" stroke="currentColor" strokeWidth="8" />
            <circle cx="128" cy="225" r="8" fill="currentColor" />
            <circle cx="403" cy="225" r="8" fill="currentColor" />
            <path d="M128 225h80l58-6 47 6h90l-36-119h-31m31 119-36-119-33 93m33-93h-58l-28 28h-64l-17-18h-53m117 109-37-51m-80-58 40 14m123 2 19-19h45" stroke="currentColor" strokeWidth="9" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M157 139h105l35 25-20 19h-86l-34-44Zm132 14 25-32h41l18 20" fill="currentColor" fillOpacity=".16" stroke="currentColor" strokeWidth="7" strokeLinejoin="round" />
            <path d="M191 138v-15h78m104-17h28" stroke="currentColor" strokeWidth="8" strokeLinecap="round" />
          </svg>
        </aside>
        <div className="auth-card-form">{children}</div>
      </div>
    </main>
  </div>;
}
