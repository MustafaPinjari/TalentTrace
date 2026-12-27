import type { NextConfig } from "next";

const coreProxyTarget =
  process.env.CORE_API_PROXY_TARGET ?? "http://127.0.0.1:8000";
const agentProxyTarget =
  process.env.AGENT_API_PROXY_TARGET ?? "http://127.0.0.1:8001";
const runnerProxyTarget =
  process.env.ASSESSMENT_RUNNER_PROXY_TARGET ?? "http://127.0.0.1:8002";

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
      // Canonical health & readiness endpoints (normalize with or without trailing slash cleanly to Django)
      {
        source: "/api/v1/health",
        destination: `${coreProxyTarget}/api/v1/health/`,
      },
      {
        source: "/api/v1/health/",
        destination: `${coreProxyTarget}/api/v1/health/`,
      },
      {
        source: "/api/v1/health/ready",
        destination: `${coreProxyTarget}/api/v1/health/ready/`,
      },
      {
        source: "/api/v1/health/ready/",
        destination: `${coreProxyTarget}/api/v1/health/ready/`,
      },
      // Canonical Core API /api/v1/* proxy
      {
        source: "/api/v1/:path*/",
        destination: `${coreProxyTarget}/api/v1/:path*/`,
      },
      {
        source: "/api/v1/:path*",
        destination: `${coreProxyTarget}/api/v1/:path*`,
      },
      // Backwards-compatible /api/core/* proxy
      {
        source: "/api/core/v1/health",
        destination: `${coreProxyTarget}/api/v1/health/`,
      },
      {
        source: "/api/core/:path*/",
        destination: `${coreProxyTarget}/api/:path*/`,
      },
      {
        source: "/api/core/:path*",
        destination: `${coreProxyTarget}/api/:path*`,
      },
      // Agent API & Assessment Runner proxies
      {
        source: "/api/agent/:path*",
        destination: `${agentProxyTarget}/:path*`,
      },
      {
        source: "/api/runner/:path*",
        destination: `${runnerProxyTarget}/:path*`,
      },
    ];
  },
};

export default nextConfig;
