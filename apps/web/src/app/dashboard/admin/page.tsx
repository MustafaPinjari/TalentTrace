"use client";

import { Suspense } from "react";

import { DashboardShell } from "@/components/layout/DashboardShell";
import { AdminDashboard } from "@/features/administration/AdminDashboard";

export default function AdminDashboardPage() {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-screen items-center justify-center bg-[#0b0d14] text-sm text-[#7a8296]">
          Loading university administration workspace...
        </div>
      }
    >
      <DashboardShell
        expectedRoute="admin"
        renderContent={(ctx) => <AdminDashboard {...ctx} />}
      />
    </Suspense>
  );
}
