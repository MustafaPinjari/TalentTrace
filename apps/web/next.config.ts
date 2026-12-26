import type { NextConfig } from "next";

const coreProxyTarget =
  process.env.CORE_API_PROXY_TARGET ?? "http://127.0.0.1:8000";
const agentProxyTarget =
  process.env.AGENT_API_PROXY_TARGET ?? "http://127.0.0.1:8001";

const nextConfig: NextConfig = {
  skipTrailingSlashRedirect: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  async rewrites() {
    return [
      {
        source: "/api/core/:path*/",
        destination: `${coreProxyTarget}/api/:path*/`,
      },
      {
        source: "/api/core/:path*",
        destination: `${coreProxyTarget}/api/:path*`,
      },
      {
        source: "/api/agent/:path*",
        destination: `${agentProxyTarget}/:path*`,
      },
    ];
  },
};

export default nextConfig;
