import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Building makes finished pages in web/out. Online, api/app/online.py gives them out.
  output: "export",
  experimental: {
    agentFeedback: true,
  },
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
