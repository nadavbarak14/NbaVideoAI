import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  allowedDevOrigins: ["151.145.83.151"],
  // Force the baked state JSON into the serverless function bundle on Vercel.
  outputFileTracingIncludes: {
    "/api/state": ["./app/api/state/state-bundle.json"],
  },
};

export default nextConfig;
