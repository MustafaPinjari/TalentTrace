"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { BrandMark } from "@/components/ui/BrandMark";
import { getDashboardPath } from "@/config/navigation";
import { LoginScreen } from "@/features/authentication/LoginScreen";
import { authService } from "@/services/talenttrace";

export default function LoginPage() {
  const router = useRouter();
  const [checking, setChecking] = useState(true);

  useEffect(() => {
    authService
      .me()
      .then((profile) => {
        const first = profile.memberships[0];
        if (first) {
          router.replace(getDashboardPath(first.role, first.institution_id));
        } else {
          router.replace("/dashboard");
        }
      })
      .catch(() => setChecking(false));
  }, [router]);

  if (checking) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center gap-3 bg-[#f7f7f5] text-base text-[#4a4746]">
        <BrandMark size={40} />
        <p className="font-semibold">Loading TalentTrace sign-in...</p>
      </div>
    );
  }

  return (
    <LoginScreen
      onAuthenticated={(loggedInUser) => {
        const first = loggedInUser.memberships[0];
        if (first) {
          router.replace(getDashboardPath(first.role, first.institution_id));
        } else {
          router.replace("/dashboard");
        }
      }}
    />
  );
}
