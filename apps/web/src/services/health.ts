import { apiRequest } from "@/lib/api-client";
import type { ServiceHealth } from "@/types/api";

export function fetchCoreHealth(): Promise<ServiceHealth> {
  return apiRequest<ServiceHealth>("/health/", { target: "core" });
}

export function fetchAgentHealth(): Promise<ServiceHealth> {
  return apiRequest<ServiceHealth>("/health", { target: "agent" });
}
