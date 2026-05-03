import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  allowedDevOrigins: ["151.145.83.151"],
  // Force the baked state JSON into the serverless function bundle on Vercel.
  outputFileTracingIncludes: {
    "/api/state": ["./app/api/state/state-bundle.json"],
  },
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          // NBA's Akamai serves a "Video Not Available" placeholder when it
          // sees a non-NBA Referer. Suppress Referer at the document level
          // (response header is authoritative even before meta is parsed).
          { key: "Referrer-Policy", value: "no-referrer" },
        ],
      },
    ];
  },
};

export default nextConfig;
