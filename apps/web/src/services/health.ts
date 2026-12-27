import { ApiClientError, apiRequest } from "@/lib/api-client";
import type { ServiceHealth, ServiceHealthStatus } from "@/types/api";

const HEALTH_TIMEOUT_MS = 4_000;
const HEALTHY_POLL_MS = 10_000;
const RECOVERY_POLL_MS = 3_000;

export const CANONICAL_HEALTH_ENDPOINTS = {
  core: "/api/v1/health/",
  agent: "/api/agent/health",
  runner: "/api/runner/ready",
} as const;

export interface ServiceHealthSnapshot {
  coreStatus: ServiceHealthStatus;
  agentStatus: ServiceHealthStatus;
  runnerStatus: ServiceHealthStatus;
  lastCheckedAt: string | null;
  coreLatencyMs: number | null;
  coreDetail: string;
}

export function fetchCoreHealth(): Promise<ServiceHealth> {
  // Always targets canonical trailing-slash /api/v1/health/
  return apiRequest<ServiceHealth>("/health/", {
    target: "core",
    timeoutMs: HEALTH_TIMEOUT_MS,
  });
}

export function fetchAgentHealth(): Promise<ServiceHealth> {
  // FastAPI Agent API exposes GET /health (without trailing slash)
  return apiRequest<ServiceHealth>("/health", {
    target: "agent",
    timeoutMs: HEALTH_TIMEOUT_MS,
  });
}

export function fetchRunnerHealth(): Promise<ServiceHealth> {
  // FastAPI Assessment Runner exposes GET /ready (with GET /health fallback)
  return apiRequest<ServiceHealth>("/ready", {
    target: "runner",
    timeoutMs: HEALTH_TIMEOUT_MS,
  });
}

export function classifyHealthProbeFailure(
  err: unknown,
  previousStatus: ServiceHealthStatus,
): ServiceHealthStatus {
  if (err instanceof ApiClientError && err.category === "timeout") {
    return previousStatus === "online" || previousStatus === "checking"
      ? "degraded"
      : "offline";
  }
  return "offline";
}

type Listener = (snapshot: ServiceHealthSnapshot) => void;

let snapshot: ServiceHealthSnapshot = {
  coreStatus: "checking",
  agentStatus: "checking",
  runnerStatus: "checking",
  lastCheckedAt: null,
  coreLatencyMs: null,
  coreDetail: "",
};

const listeners = new Set<Listener>();
let timerId: number | undefined;
let inFlightProbe: Promise<ServiceHealthSnapshot> | null = null;
let focusBound = false;

function notifyListeners() {
  for (const listener of listeners) {
    listener(snapshot);
  }
}

export function getServiceHealthSnapshot(): ServiceHealthSnapshot {
  return snapshot;
}

export async function probeAllServices(): Promise<ServiceHealthSnapshot> {
  if (inFlightProbe) return inFlightProbe;

  inFlightProbe = (async () => {
    const t0 = typeof performance !== "undefined" ? performance.now() : Date.now();

    const corePromise = fetchCoreHealth()
      .then((res) => ({
        ok: res?.status === "ok",
        latencyMs: Math.round(
          (typeof performance !== "undefined" ? performance.now() : Date.now()) - t0,
        ),
        err: null as unknown,
      }))
      .catch((err) => ({ ok: false, latencyMs: null as number | null, err }));

    const agentPromise = fetchAgentHealth()
      .then((res) => ({ ok: res?.status === "ok", err: null as unknown }))
      .catch((err) => ({ ok: false, err }));

    const runnerPromise = fetchRunnerHealth()
      .then((res) => ({ ok: Boolean(res?.ready || res?.status === "ok"), err: null as unknown }))
      .catch((err) => ({ ok: false, err }));

    const [coreRes, agentRes, runnerRes] = await Promise.all([
      corePromise,
      agentPromise,
      runnerPromise,
    ]);

    const nextCore: ServiceHealthStatus = coreRes.ok
      ? "online"
      : classifyHealthProbeFailure(coreRes.err, snapshot.coreStatus);
    const nextAgent: ServiceHealthStatus = agentRes.ok
      ? "online"
      : classifyHealthProbeFailure(agentRes.err, snapshot.agentStatus);
    const nextRunner: ServiceHealthStatus = runnerRes.ok
      ? "online"
      : classifyHealthProbeFailure(runnerRes.err, snapshot.runnerStatus);

    snapshot = {
      coreStatus: nextCore,
      agentStatus: nextAgent,
      runnerStatus: nextRunner,
      lastCheckedAt: new Date().toISOString(),
      coreLatencyMs: coreRes.latencyMs,
      coreDetail: coreRes.ok
        ? "Core API HTTP 200 (/api/v1/health/)"
        : coreRes.err instanceof Error
          ? coreRes.err.message
          : "Core API unreachable",
    };

    notifyListeners();
    scheduleNextPoll();
    return snapshot;
  })().finally(() => {
    inFlightProbe = null;
  });

  return inFlightProbe;
}

function scheduleNextPoll() {
  if (typeof window === "undefined") return;
  if (timerId !== undefined) {
    window.clearTimeout(timerId);
    timerId = undefined;
  }
  if (listeners.size === 0) return;

  const healthy = snapshot.coreStatus === "online" && snapshot.agentStatus === "online";
  const delay = healthy ? HEALTHY_POLL_MS : RECOVERY_POLL_MS;
  timerId = window.setTimeout(() => {
    void probeAllServices();
  }, delay);
}

function handleWindowFocusOrOnline() {
  if (listeners.size === 0) return;
  void probeAllServices();
}

function handleWindowOffline() {
  if (listeners.size === 0) return;
  snapshot = {
    ...snapshot,
    coreStatus: "offline",
    agentStatus: "offline",
    runnerStatus: "offline",
    coreDetail: "Browser reported network offline.",
  };
  notifyListeners();
}

export function subscribeServiceHealth(listener: Listener): () => void {
  listeners.add(listener);
  listener(snapshot);

  if (typeof window !== "undefined" && !focusBound) {
    focusBound = true;
    window.addEventListener("focus", handleWindowFocusOrOnline);
    window.addEventListener("online", handleWindowFocusOrOnline);
    window.addEventListener("offline", handleWindowOffline);
  }

  if (listeners.size === 1) {
    void probeAllServices();
  }

  return () => {
    listeners.delete(listener);
    if (listeners.size === 0 && typeof window !== "undefined") {
      if (timerId !== undefined) {
        window.clearTimeout(timerId);
        timerId = undefined;
      }
      if (focusBound) {
        window.removeEventListener("focus", handleWindowFocusOrOnline);
        window.removeEventListener("online", handleWindowFocusOrOnline);
        window.removeEventListener("offline", handleWindowOffline);
        focusBound = false;
      }
    }
  };
}
