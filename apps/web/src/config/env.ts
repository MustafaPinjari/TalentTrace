export const env = {
  appName: process.env.NEXT_PUBLIC_APP_NAME ?? "TalentTrace",
  // Same-origin Next.js rewrite paths ensure session & CSRF cookies work seamlessly.
  coreApiUrl: "/api/core/v1",
  agentApiUrl: "/api/agent",
  directCoreApiUrl:
    process.env.NEXT_PUBLIC_CORE_API_URL ?? "http://localhost:8000/api/v1",
  directAgentApiUrl:
    process.env.NEXT_PUBLIC_AGENT_API_URL ?? "http://localhost:8001/api/v1",
} as const;
