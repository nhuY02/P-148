import Link from "next/link";
import type { ReactNode } from "react";
import { BrandMark } from "@/shared/ui/BrandMark";
import { AccountLink } from "@/shared/ui/AccountLink";
import { NavLinks, MobileNavLinks } from "@/shared/ui/NavLinks";
import { NotificationBell } from "@/shared/ui/NotificationBell";
import { TrialParticipation } from "@/shared/ui/TrialParticipation";

const footerLeft = [
  ["Bảo hành", "/#bao-hanh"],
  ["Hỗ trợ", "/#ho-tro"],
  ["Câu hỏi thường gặp", "/#cau-hoi-thuong-gap"],
  ["Điều khoản sử dụng", "/terms"],
] as const;

const footerLeft2 = [
  ["Chính sách bảo mật", "/"],
  ["Chính sách dữ liệu", "/"],
] as const;

export function PublicLayout({ children }: { children: ReactNode }) {
  return (
    <div className="public-site">
      <header className="site-header">
        <div className="container header-inner">
          <BrandMark />

          <NavLinks />

          <div className="header-actions">
            <NotificationBell />
            <AccountLink />
            {/* Mobile hamburger */}
            <details className="mobile-nav">
              <summary aria-label="Mở menu điều hướng">
                <span className="menu-bars" aria-hidden="true"><span /><span /><span /></span>
              </summary>
              <MobileNavLinks><AccountLink mobile /></MobileNavLinks>
            </details>
          </div>
        </div>
      </header>

      <TrialParticipation />
      <main>{children}</main>

      <footer className="site-footer">
        <div className="container footer-inner">
          <div className="footer-links-row">
            <div className="footer-links-group">
              {footerLeft.map(([label, href]) => (
                <Link key={label} href={href}>{label}</Link>
              ))}
            </div>
            <div className="footer-links-group">
              {footerLeft2.map(([label, href]) => (
                <Link key={label} href={href}>{label}</Link>
              ))}
            </div>
            <div className="footer-contact">
              <span>CSKH Vinfast (24/7): <strong>1900 23 23 89</strong></span>
              <span>Đội ngũ kỹ thuật (DaiDaiDi): <strong>+84 899533812</strong></span>
            </div>
          </div>
          <div className="footer-copy-wrap">
            <p className="footer-copy">© 2026 DaiDaiDi. All rights reserved. · Nền tảng tra cứu &amp; tư vấn xe máy điện VinFast.</p>
            <p className="footer-copy-note">Thông số kỹ thuật, giá bán và chính sách pin được cập nhật và đối chiếu từ nguồn chính thức của VinFast Auto.</p>
          </div>
        </div>
      </footer>
    </div>
  );
}
