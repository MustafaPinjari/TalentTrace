"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { getDashboardPath } from "@/config/navigation";
import { authService } from "@/services/talenttrace";

export default function DashboardRedirectPage() {
  const router = useRouter();

  useEffect(() => {
    authService
      .me()
      .then((profile) => {
        const storedInst =
          typeof window !== "undefined"
            ? window.sessionStorage.getItem("talenttrace.activeInstitutionId")
            : null;
        const active =
          profile.memberships.find((m) => m.institution_id === storedInst) ??
          profile.memberships[0];
        if (active) {
          router.replace(getDashboardPath(active.role, active.institution_id));
        } else {
          router.replace("/");
        }
      })
      .catch(() => router.replace("/"));
  }, [router]);

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#0b0d14] text-sm text-[#7a8296]">
      Resolving verified institutional workspace...
    </div>
  );
}
