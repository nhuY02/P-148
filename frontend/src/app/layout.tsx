import type { Metadata } from "next";
import type { ReactNode } from "react";
import { Inter, Plus_Jakarta_Sans } from "next/font/google";
import "./globals.css";
import { SessionRoleGuard } from "@/shared/ui/SessionRoleGuard";
import { ConsoleSafetyNotice } from "@/shared/ui/ConsoleSafetyNotice";

// Every HTML response needs the fresh nonce supplied by middleware.
export const dynamic = "force-dynamic";

const inter = Inter({
  subsets: ["latin", "vietnamese"],
  weight: ["400", "500", "600", "700", "800"],
  variable: "--font-inter",
  display: "swap",
});

const plusJakartaSans = Plus_Jakarta_Sans({
  subsets: ["latin", "vietnamese"],
  weight: ["500", "600", "700", "800"],
  variable: "--font-heading",
  display: "swap",
});

export const metadata: Metadata = {
  title: "DaiDaiDi — Tư vấn xe điện VinFast",
  description: "Tra cứu danh mục xe máy điện, chương trình và điểm bán từ dữ liệu có nguồn.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="vi" className={`${inter.variable} ${plusJakartaSans.variable}`}>
      <body><ConsoleSafetyNotice /><SessionRoleGuard>{children}</SessionRoleGuard></body>
    </html>
  );
}
