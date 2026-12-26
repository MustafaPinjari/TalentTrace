"use client";

import type { ReactNode } from "react";

import { Badge, type BadgeTone, Card } from "@/components/ui/Primitives";
import type { ModuleStatusItem } from "@/types/domain";

export function StatCard({
  label,
  value,
  hint,
  accent = false,
  tone,
  icon,
}: {
  label: string;
  value: string | number;
  hint?: string;
  accent?: boolean;
  tone?: "default" | "lavender" | "yellow" | "coral";
  icon?: ReactNode;
}) {
  const resolvedTone = tone ?? (accent ? "yellow" : "default");
  const toneClasses = {
    default:
      "border-[1.5px] border-[#d8d4ca] bg-white shadow-[0_6px_20px_rgba(21,19,19,0.06),0_3px_0_rgba(21,19,19,0.08)]",
    lavender: "border-2 border-[#151313] bg-[#f2eafe] shadow-[0_5px_0_#151313]",
    yellow: "border-2 border-[#151313] bg-[#fccc42] shadow-[0_5px_0_#151313]",
    coral: "border-2 border-[#151313] bg-[#ffe8e2] shadow-[0_5px_0_#151313]",
  };

  return (
    <div className={`rounded-2xl p-6 transition-transform duration-150 hover:-translate-y-0.5 ${toneClasses[resolvedTone]}`}>
      <div className="flex items-center justify-between gap-2">
        <p className="text-sm font-semibold text-[#4a4746]">{label}</p>
        {icon ? <span className="text-[#151313]">{icon}</span> : null}
      </div>
      <p className="tt-tabular mt-2.5 text-3xl font-bold tracking-tight text-[#151313] sm:text-[34px]">
        {value}
      </p>
      {hint ? <p className="mt-2 text-xs font-medium text-[#4a4746]">{hint}</p> : null}
    </div>
  );
}

export function StatusBadge({
  children,
  tone = "neutral",
}: {
  children: ReactNode;
  tone?: BadgeTone;
}) {
  return <Badge tone={tone}>{children}</Badge>;
}

export function Panel({
  title,
  subtitle,
  action,
  highlight = "none",
  children,
}: {
  title: string;
  subtitle?: string;
  action?: ReactNode;
  highlight?: "none" | "ink" | "lavender" | "yellow";
  children: ReactNode;
}) {
  return (
    <Card highlight={highlight}>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-[#151313] sm:text-xl">{title}</h2>
          {subtitle ? <p className="mt-1 text-sm text-[#4a4746]">{subtitle}</p> : null}
        </div>
        {action}
      </div>
      <div className="mt-5">{children}</div>
    </Card>
  );
}

const MODULE_TONE_MAP: Record<ModuleStatusItem["status"], BadgeTone> = {
  IMPLEMENTED_AND_TESTED: "success",
  IMPLEMENTED_NOT_FULLY_VERIFIED: "info",
  SCAFFOLDED: "lavender",
  DOCUMENTED_NOT_IMPLEMENTED: "warning",
  PLANNED: "neutral",
};

export function ModuleStatusList({ items }: { items: ModuleStatusItem[] }) {
  if (!items.length) return null;
  return (
    <Panel
      title="Platform Capability Status"
      subtitle="Live verification transparency reported directly by Django Core API."
    >
      <div className="grid gap-3.5 sm:grid-cols-2">
        {items.map((item) => (
          <div
            key={item.key}
            className="flex items-center justify-between gap-3 rounded-xl border border-[#d8d4ca] bg-[#f7f7f5] px-4 py-3.5 shadow-[0_2px_0_rgba(21,19,19,0.05)]"
          >
            <span className="text-[15px] font-medium text-[#151313]">{item.label}</span>
            <StatusBadge tone={MODULE_TONE_MAP[item.status] ?? "neutral"}>
              {item.status.replaceAll("_", " ")}
            </StatusBadge>
          </div>
        ))}
      </div>
    </Panel>
  );
}

export function UnimplementedCapabilityNotice({
  title,
  status,
  description,
  dependencies,
}: {
  title: string;
  status: string;
  description: string;
  dependencies: string[];
}) {
  return (
    <Panel
      title={title}
      subtitle="Module specification documented — not simulated with fabricated records."
      action={<StatusBadge tone="warning">{status}</StatusBadge>}
      highlight="lavender"
    >
      <p className="text-[15px] leading-relaxed text-[#4a4746]">{description}</p>
      <div className="mt-5 rounded-xl border border-[#151313] bg-white p-5 shadow-[0_3px_0_#151313]">
        <p className="text-sm font-bold text-[#151313]">Required Engineering Prerequisites</p>
        <ul className="mt-2.5 list-disc space-y-1.5 pl-5 text-sm text-[#4a4746]">
          {dependencies.map((dep) => (
            <li key={dep}>{dep}</li>
          ))}
        </ul>
      </div>
    </Panel>
  );
}
