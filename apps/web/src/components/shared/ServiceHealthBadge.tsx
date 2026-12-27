"use client";

import { Badge, type BadgeTone } from "@/components/ui/Primitives";
import type { ServiceHealthStatus } from "@/types/api";

const SERVICE_LABEL_MAP = {
  core: "CORE API",
  agent: "AGENT API",
  runner: "RUNNER",
} as const;

const STATUS_TEXT_MAP: Record<ServiceHealthStatus, string> = {
  online: "ONLINE",
  degraded: "DEGRADED",
  offline: "OFFLINE",
  checking: "CHECKING",
};

const TONE_MAP: Record<"core" | "agent" | "runner", Record<ServiceHealthStatus, BadgeTone>> = {
  core: {
    online: "success",
    degraded: "yellow",
    offline: "danger",
    checking: "neutral",
  },
  agent: {
    online: "lavender",
    degraded: "yellow",
    offline: "danger",
    checking: "neutral",
  },
  runner: {
    online: "info",
    degraded: "yellow",
    offline: "danger",
    checking: "neutral",
  },
};

const DOT_MAP: Record<ServiceHealthStatus, string> = {
  online: "bg-[#146c43]",
  degraded: "bg-[#9a6700]",
  offline: "bg-[#a61d14]",
  checking: "bg-[#6e6a68]",
};

export function ServiceHealthBadge({
  service,
  status,
  detail,
  className = "inline-flex",
}: {
  service: "core" | "agent" | "runner";
  status: ServiceHealthStatus;
  detail?: string;
  className?: string;
}) {
  return (
    <span
      title={detail || `${SERVICE_LABEL_MAP[service]} · ${STATUS_TEXT_MAP[status]}`}
      data-testid={`health-badge-${service}`}
      className={className}
    >
      <Badge tone={TONE_MAP[service][status]}>
        <span
          aria-hidden="true"
          className={`h-2 w-2 rounded-full ${DOT_MAP[status]}`}
        />
        <span>
          {SERVICE_LABEL_MAP[service]} · {STATUS_TEXT_MAP[status]}
        </span>
      </Badge>
    </span>
  );
}
