import type { NextConfig } from "next";

// Where the API runs. Online, the website passes every /api address on to it, so the browser
// only ever sees one website. On your own computer the browser talks to the API directly.
const apiAddress = process.env.API_ADDRESS?.replace(/\/$/, "");

const nextConfig: NextConfig = {
  experimental: {
    agentFeedback: true,
    // The API may need a minute to wake up
    proxyTimeout: 120_000,
  },
  poweredByHeader: false,
  async rewrites() {
    return apiAddress ? [{ source: "/api/:path*", destination: `${apiAddress}/:path*` }] : [];
  },
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          // Nobody can put our pages inside their own website to trick people into clicking
          { key: "X-Frame-Options", value: "DENY" },
          { key: "X-Content-Type-Options", value: "nosniff" },
          // Other websites never see the address you came from, because invite links are secret
          { key: "Referrer-Policy", value: "same-origin" },
        ],
      },
    ];
  },
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
