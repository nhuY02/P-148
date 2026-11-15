import Link from "next/link";
import Image from "next/image";

export function BrandMark({ compact = false, href = "/" }: { compact?: boolean; href?: string }) {
  return (
    <Link className="brand" href={href} aria-label={href === "/admin" ? "DaiDaiDi — về trang quản trị" : href === "/staff" ? "DaiDaiDi — về khu vực nhân viên" : "DaiDaiDi — về trang chủ"}>
      <Image
        src="/logonhom.png"
        alt="DaiDaiDi logo"
        height={42}
        width={36}
        className="brand-logo-img"
        priority
      />
      {!compact && (
        <span>
          <strong>DaiDaiDi</strong>
          <small>Tư vấn xe điện uy tín</small>
        </span>
      )}
    </Link>
  );
}
