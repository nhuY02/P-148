import type { Metadata } from "next";
import { TermsView } from "@/features/legal/TermsView";

export const metadata: Metadata = {
  title: "Điều khoản sử dụng | DaiDaiDi",
  description: "Điều khoản sử dụng nền tảng tra cứu và tư vấn xe máy điện DaiDaiDi.",
};

export default function TermsRoute() {
  return <TermsView />;
}
