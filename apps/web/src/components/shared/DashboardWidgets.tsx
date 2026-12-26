"use client";

import type { ReactNode } from "react";

import type { ModuleStatusItem } from "@/types/domain";

export function StatCard({
  label,
  value,
  hint,
  accent = false,
}: {
  label: string;
  value: string | number;
  hint?: string;
  accent?: boolean;
}) {
  return (
    <div className="rounded-xl border border-[rgba(238,240,245,0.08)] bg-[#11141c] p-5">
      <p className="text-xs font-medium text-[#7a8296]">{label}</p>
      <p
        className={`mt-2 text-2xl font-semibold tracking-tight ${
          accent ? "text-[#fb923c]" : "text-[#eef0f5]"
        }`}
      >
        {value}
      </p>
      {hint ? <p className="mt-1 text-xs text-[#a3a9b8]">{hint}</p> : null}
    </div>
  );
}

export function StatusBadge({
  children,
  tone = "neutral",
}: {
  children: ReactNode;
  tone?: "neutral" | "accent" | "success" | "danger" | "warning";
}) {
  const tones = {
    neutral: "border-[rgba(238,240,245,0.12)] bg-[#1a1e28] text-[#a3a9b8]",
    accent: "border-[rgba(249,115,22,0.28)] bg-[rgba(249,115,22,0.10)] text-[#fb923c]",
    success: "border-[rgba(34,197,94,0.28)] bg-[rgba(34,197,94,0.10)] text-[#4ade80]",
    danger: "border-[rgba(248,113,113,0.28)] bg-[rgba(248,113,113,0.10)] text-[#fca5a5]",
    warning: "border-[rgba(250,204,21,0.28)] bg-[rgba(250,204,21,0.10)] text-[#fde047]",
  };
  return (
    <span
      className={`inline-flex items-center rounded border px-2 py-0.5 font-mono text-[11px] ${tones[tone]}`}
    >
      {children}
    </span>
  );
}

export function Panel({
  title,
  subtitle,
  action,
  children,
}: {
  title: string;
  subtitle?: string;
  action?: ReactNode;
  children: ReactNode;
}) {
  return (
    <section className="rounded-xl border border-[rgba(238,240,245,0.08)] bg-[#11141c] p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-base font-medium text-[#eef0f5]">{title}</h2>
          {subtitle ? <p className="mt-1 text-sm text-[#a3a9b8]">{subtitle}</p> : null}
        </div>
        {action}
      </div>
      <div className="mt-4">{children}</div>
    </section>
  );
}

export function ModuleStatusList({ items }: { items: ModuleStatusItem[] }) {
  if (!items.length) return null;
  return (
    <Panel
      title="Module Development Status"
      subtitle="Honest implementation state reported directly by Core API."
    >
      <div className="grid gap-3 sm:grid-cols-2">
        {items.map((item) => (
          <div
            key={item.key}
            className="flex items-center justify-between gap-3 rounded-lg border border-[rgba(238,240,245,0.08)] bg-[#0b0d14] px-3.5 py-2.5"
          >
            <span className="text-sm text-[#eef0f5]">{item.label}</span>
            <StatusBadge tone="neutral">{item.status}</StatusBadge>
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
      subtitle="This module is intentionally not simulated with synthetic records."
      action={<StatusBadge tone="warning">{status}</StatusBadge>}
    >
      <p className="text-sm leading-6 text-[#a3a9b8]">{description}</p>
      <div className="mt-4 rounded-lg border border-[rgba(238,240,245,0.08)] bg-[#0b0d14] p-4">
        <p className="text-xs font-medium text-[#eef0f5]">Required Engineering Prerequisites</p>
        <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-[#a3a9b8]">
          {dependencies.map((dep) => (
            <li key={dep}>{dep}</li>
          ))}
        </ul>
      </div>
    </Panel>
  );
}
