"use client";

import { Suspense } from "react";

import { DashboardShell } from "@/components/layout/DashboardShell";
import { StudentDashboard } from "@/features/student/StudentDashboard";

export default function StudentDigitalIdDashboardRoute() {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-screen items-center justify-center bg-[#f7f7f5] text-sm font-medium text-[#4a4746]">
          Loading Student Digital Identity Card...
        </div>
      }
    >
      <DashboardShell
        expectedRoute="student"
        initialTab="digital_id"
        renderContent={(ctx) => <StudentDashboard {...ctx} />}
      />
    </Suspense>
  );
}
