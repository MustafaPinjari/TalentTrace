"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { getDashboardPath } from "@/config/navigation";
import { LoginScreen } from "@/features/authentication/LoginScreen";
import { authService } from "@/services/talenttrace";
import type { UserProfile } from "@/types/domain";

export default function HomePage() {
  const router = useRouter();
  const [user, setUser] = useState<UserProfile | null>(null);
  const [checkingSession, setCheckingSession] = useState(true);

  useEffect(() => {
    authService
      .me()
      .then((profile) => {
        setUser(profile);
        const first = profile.memberships[0];
        if (first) {
          router.replace(getDashboardPath(first.role, first.institution_id));
        }
      })
      .catch(() => setUser(null))
      .finally(() => setCheckingSession(false));
  }, [router]);

  if (checkingSession) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#0b0d14] text-sm text-[#7a8296]">
        Loading TalentTrace session...
      </div>
    );
  }

  if (!user) {
    return (
      <LoginScreen
        onAuthenticated={(loggedInUser) => {
          setUser(loggedInUser);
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

  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-3 bg-[#0b0d14] p-6 text-sm text-[#a3a9b8]">
      <p>Signed in as {user.email}.</p>
      {user.memberships.length === 0 ? (
        <p className="text-[#fca5a5]">
          No active institution membership found. Contact your university administrator.
        </p>
      ) : (
        <p>Redirecting to your role workspace...</p>
      )}
    </div>
  );
}
