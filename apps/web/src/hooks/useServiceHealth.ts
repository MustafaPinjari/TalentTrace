"use client";

import { useEffect, useState } from "react";

import { fetchAgentHealth, fetchCoreHealth } from "@/services/health";

export type HealthStatus = "checking" | "online" | "offline";

/** Polls Core API and Agent API health endpoints so startup ordering resolves automatically. */
export function useServiceHealth(enabled = true): {
  coreStatus: HealthStatus;
  agentStatus: HealthStatus;
} {
  const [coreStatus, setCoreStatus] = useState<HealthStatus>("checking");
  const [agentStatus, setAgentStatus] = useState<HealthStatus>("checking");

  useEffect(() => {
    if (!enabled) return;
    let active = true;
    let timerId: number | undefined;

    const probe = async () => {
      const [coreOk, agentOk] = await Promise.all([
        fetchCoreHealth()
          .then(() => true)
          .catch(() => false),
        fetchAgentHealth()
          .then(() => true)
          .catch(() => false),
      ]);

      if (!active) return;
      setCoreStatus(coreOk ? "online" : "offline");
      setAgentStatus(agentOk ? "online" : "offline");

      // Retry quickly during startup, then switch to a quiet 30s heartbeat once both are up.
      const nextDelayMs = coreOk && agentOk ? 30_000 : 3_000;
      timerId = window.setTimeout(probe, nextDelayMs);
    };

    void probe();
    const handleFocus = () => {
      if (timerId !== undefined) window.clearTimeout(timerId);
      void probe();
    };
    window.addEventListener("focus", handleFocus);

    return () => {
      active = false;
      if (timerId !== undefined) window.clearTimeout(timerId);
      window.removeEventListener("focus", handleFocus);
    };
  }, [enabled]);

  return { coreStatus, agentStatus };
}
