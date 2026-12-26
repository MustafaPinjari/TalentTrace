"use client";

import { Suspense } from "react";

import { DashboardShell } from "@/components/layout/DashboardShell";
import { TpoDashboard } from "@/features/placement/TpoDashboard";

export default function TpoDashboardPage() {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-screen items-center justify-center bg-[#0b0d14] text-sm text-[#7a8296]">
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
