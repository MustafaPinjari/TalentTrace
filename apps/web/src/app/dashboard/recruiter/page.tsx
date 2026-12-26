"use client";

import { Suspense } from "react";

import { DashboardShell } from "@/components/layout/DashboardShell";
import { RecruiterDashboard } from "@/features/recruiter/RecruiterDashboard";

export default function RecruiterDashboardPage() {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-screen items-center justify-center bg-[#0b0d14] text-sm text-[#7a8296]">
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
