"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { BrandMark } from "@/components/ui/BrandMark";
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
    <div className="flex min-h-screen flex-col items-center justify-center gap-3 bg-[#f7f7f5] text-sm text-[#4a4746]">
      <BrandMark size={36} />
      <p className="font-medium">Resolving verified institutional workspace...</p>
    </div>
  );
}
