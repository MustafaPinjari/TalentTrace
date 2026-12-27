"use client";

import { useEffect, useState } from "react";

import {
  getServiceHealthSnapshot,
  probeAllServices,
  subscribeServiceHealth,
  type ServiceHealthSnapshot,
} from "@/services/health";
import type { ServiceHealthStatus } from "@/types/api";

export type HealthStatus = ServiceHealthStatus;

/** Authoritative singleton service-health hook shared across landing, login, footer, and chrome. */
export function useServiceHealth(enabled = true): ServiceHealthSnapshot & {
  refreshHealth: () => Promise<ServiceHealthSnapshot>;
} {
  const [state, setState] = useState<ServiceHealthSnapshot>(getServiceHealthSnapshot);

  useEffect(() => {
    if (!enabled) return;
    return subscribeServiceHealth(setState);
  }, [enabled]);

  return {
    ...state,
    refreshHealth: probeAllServices,
  };
}
