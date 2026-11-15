"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef } from "react";
import type { ReactNode } from "react";

const primaryLinks = [
  ["Trang Chủ", "/"],
  ["Tư vấn AI", "/advisor"],
  ["Mẫu Xe", "/vehicles"],
  ["Chi Phí", "/cost"],
  ["Trả góp", "/installment"],
] as const;

const moreLinks = [
  ["Cửa hàng", "/stores"],
  ["So sánh xe", "/compare"],
  ["Lịch sử", "/history"],
  ["Liên hệ mua xe", "/deposit"],
] as const;

function isActive(pathname: string, href: string): boolean {
  if (href === "/") return pathname === "/";
  return pathname === href || pathname.startsWith(href + "/");
}

function resetNavigationScroll() {
  window.scrollTo({ top: 0, left: 0, behavior: "instant" });
}

export function NavLinks() {
  const pathname = usePathname();
  const moreRef = useRef<HTMLDetailsElement>(null);
  const hoverCloseTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const cancelHoverClose = () => {
    if (hoverCloseTimer.current) {
      clearTimeout(hoverCloseTimer.current);
      hoverCloseTimer.current = null;
    }
  };
  const closeAfterPointerLeaves = () => {
    cancelHoverClose();
    hoverCloseTimer.current = setTimeout(() => {
      if (moreRef.current) moreRef.current.open = false;
      hoverCloseTimer.current = null;
    }, 350);
  };

  useEffect(() => {
    const closeOnOutsideClick = (event: PointerEvent) => {
      if (moreRef.current?.open && !moreRef.current.contains(event.target as Node)) {
        cancelHoverClose();
        moreRef.current.open = false;
      }
    };
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape" && moreRef.current?.open) {
        cancelHoverClose();
        moreRef.current.open = false;
      }
    };
    document.addEventListener("pointerdown", closeOnOutsideClick);
    document.addEventListener("keydown", closeOnEscape);
    return () => {
      document.removeEventListener("pointerdown", closeOnOutsideClick);
      document.removeEventListener("keydown", closeOnEscape);
    };
  }, []);

  useEffect(() => {
    cancelHoverClose();
    if (moreRef.current) moreRef.current.open = false;
  }, [pathname]);

  return (
    <nav className="desktop-nav" aria-label="Điều hướng chính">
      {primaryLinks.map(([label, href]) => (
        <Link
          key={href}
          href={href}
          scroll={false}
          onNavigate={resetNavigationScroll}
          className={isActive(pathname, href) ? "nav-link nav-link--active" : "nav-link"}
          aria-current={isActive(pathname, href) ? "page" : undefined}
        >
          {label}
        </Link>
      ))}

      <details ref={moreRef} className="nav-more" onMouseEnter={cancelHoverClose} onMouseLeave={closeAfterPointerLeaves}>
        <summary>Khác</summary>
        <div className="nav-popover">
          {moreLinks.map(([label, href]) => (
            <Link
              key={href}
              href={href}
              scroll={false}
              onNavigate={resetNavigationScroll}
              className={isActive(pathname, href) ? "nav-link nav-link--active" : "nav-link"}
              aria-current={isActive(pathname, href) ? "page" : undefined}
            >
              {label}
            </Link>
          ))}
        </div>
      </details>
    </nav>
  );
}

export function MobileNavLinks({ children }: { children?: ReactNode }) {
  const pathname = usePathname();

  return (
    <nav aria-label="Điều hướng điện thoại">
      {primaryLinks.map(([label, href]) => (
        <Link
          key={href}
          href={href}
          scroll={false}
          onNavigate={resetNavigationScroll}
          className={isActive(pathname, href) ? "nav-link nav-link--active" : "nav-link"}
          aria-current={isActive(pathname, href) ? "page" : undefined}
        >
          {label}
        </Link>
      ))}
      {moreLinks.map(([label, href]) => (
        <Link
          key={href}
          href={href}
          scroll={false}
          onNavigate={resetNavigationScroll}
          className={isActive(pathname, href) ? "nav-link nav-link--active" : "nav-link"}
          aria-current={isActive(pathname, href) ? "page" : undefined}
        >
          {label}
        </Link>
      ))}
      {children}
    </nav>
  );
}
