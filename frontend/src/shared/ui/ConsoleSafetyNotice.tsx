"use client";

import { useEffect } from "react";

let shown = false;

export function ConsoleSafetyNotice() {
  useEffect(() => {
    if (shown) return;
    shown = true;
    console.warn(
      "CẢNH BÁO BẢO MẬT — Không dán hoặc chạy mã lạ trong Console. " +
      "Kẻ xấu có thể dùng mã đó để lấy thông tin hoặc thao tác bằng tài khoản của bạn. " +
      "DaiDaiDi không yêu cầu bạn dán mã vào Console để nhận ưu đãi hoặc xác minh tài khoản.",
    );
  }, []);
  return null;
}
