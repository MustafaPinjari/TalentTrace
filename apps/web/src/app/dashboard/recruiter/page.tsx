"use client";

import { Suspense } from "react";

import { DashboardShell } from "@/components/layout/DashboardShell";
import { RecruiterDashboard } from "@/features/recruiter/RecruiterDashboard";

export default function RecruiterDashboardPage() {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-screen items-center justify-center bg-[#f7f7f5] text-sm font-medium text-[#4a4746]">
          Loading recruiter workspace...
        </div>
      }
    >
      <DashboardShell
        expectedRoute="recruiter"
        renderContent={(ctx) => <RecruiterDashboard {...ctx} />}
      />
    </Suspense>
  );
}
