export const env = {
  appName: process.env.NEXT_PUBLIC_APP_NAME ?? "TalentTrace",
  coreApiUrl:
    process.env.NEXT_PUBLIC_CORE_API_URL ?? "http://localhost:8000/api/v1",
  agentApiUrl:
    process.env.NEXT_PUBLIC_AGENT_API_URL ?? "http://localhost:8001/api/v1",
} as const;
