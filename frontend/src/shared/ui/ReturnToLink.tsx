"use client";

import Link from "next/link";
import { usePathname, useSearchParams } from "next/navigation";
import type { ComponentProps } from "react";
import { authPageHref } from "@/services/login-return";

export function ReturnToLink({ register = false, ...props }: Omit<ComponentProps<typeof Link>, "href"> & { register?: boolean }) {
  const pathname = usePathname();
  const search = useSearchParams().toString();
  return <Link {...props} href={authPageHref(register ? "/register" : "/login", pathname + (search ? `?${search}` : ""))} />;
}
