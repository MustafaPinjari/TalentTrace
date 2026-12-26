"use client";

import { Suspense } from "react";

import { DashboardShell } from "@/components/layout/DashboardShell";
import { TpoDashboard } from "@/features/placement/TpoDashboard";

export default function TpoDashboardPage() {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-screen items-center justify-center bg-[#f7f7f5] text-sm font-medium text-[#4a4746]">
          Loading T&amp;P Officer workspace...
        </div>
      }
    >
      <DashboardShell
        expectedRoute="tpo"
        renderContent={(ctx) => <TpoDashboard {...ctx} />}
      />
    </Suspense>
  );
}
