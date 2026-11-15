import type { NextConfig } from "next";
import { PHASE_DEVELOPMENT_SERVER } from "next/constants";

const nextConfig = (phase: string): NextConfig => ({
  reactStrictMode: true,
  poweredByHeader: false,
  async headers() {
    return [{
      source: "/:path*",
      headers: [
        { key: "X-Content-Type-Options", value: "nosniff" },
        { key: "X-Frame-Options", value: "DENY" },
        { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
        { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=(self)" },
        // CSP is generated per request in src/middleware.ts for nonce support.
        ...(phase === PHASE_DEVELOPMENT_SERVER ? [] : [
          { key: "Strict-Transport-Security", value: "max-age=31536000" },
        ]),
      ],
    }];
  },
  distDir: phase === PHASE_DEVELOPMENT_SERVER ? ".next-dev" : ".next",
  ...(phase === PHASE_DEVELOPMENT_SERVER ? {
    experimental: { staleTimes: { dynamic: 600, static: 600 } },
  } : {}),
  onDemandEntries: {
    maxInactiveAge: 10 * 60 * 1000,
    pagesBufferLength: 12,
  },
});

export default nextConfig;
