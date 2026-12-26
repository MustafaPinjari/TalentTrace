"use client";

import { Suspense } from "react";

import { DashboardShell } from "@/components/layout/DashboardShell";
import { StudentDashboard } from "@/features/student/StudentDashboard";

export default function StudentDashboardPage() {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-screen items-center justify-center bg-[#0b0d14] text-sm text-[#7a8296]">
          Loading student workspace...
        </div>
      }
    >
      <DashboardShell
        expectedRoute="student"
        renderContent={(ctx) => <StudentDashboard {...ctx} />}
      />
    </Suspense>
  );
}
