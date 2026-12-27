"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { LandingPage } from "@/components/landing/LandingPage";
import { BrandMark } from "@/components/ui/BrandMark";
import { getDashboardPath } from "@/config/navigation";
import { ApiClientError, setActiveSessionHint } from "@/lib/api-client";
import { authService } from "@/services/talenttrace";
import type { UserProfile } from "@/types/domain";

export default function HomePage() {
  const router = useRouter();
  const [user, setUser] = useState<UserProfile | null>(null);
  const [checkingSession, setCheckingSession] = useState(true);
  const [authStatusLabel, setAuthStatusLabel] = useState<"NOT AUTHENTICATED" | "SESSION EXPIRED">(
    "NOT AUTHENTICATED",
  );
  const [sessionNotice, setSessionNotice] = useState<string | null>(null);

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
      .catch((err) => {
        setUser(null);
        setActiveSessionHint(false);
        if (err instanceof ApiClientError && err.category === "session_expired") {
          setAuthStatusLabel("SESSION EXPIRED");
          setSessionNotice("SESSION EXPIRED · Your previous session expired. Please sign in again.");
        } else {
          setAuthStatusLabel("NOT AUTHENTICATED");
        }
      })
      .finally(() => setCheckingSession(false));
  }, [router]);

  if (checkingSession) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center gap-3 bg-[#f7f7f5] text-base text-[#4a4746]">
        <BrandMark size={42} />
        <p className="font-semibold">Verifying TalentTrace session...</p>
      </div>
    );
  }

  if (!user) {
    return (
      <LandingPage
        authStatusLabel={authStatusLabel}
        sessionNotice={sessionNotice}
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
    <div className="flex min-h-screen flex-col items-center justify-center gap-3 bg-[#f7f7f5] p-6 text-base text-[#4a4746]">
      <BrandMark size={40} />
      <p className="font-semibold text-[#151313]">Signed in as {user.email}.</p>
      {user.memberships.length === 0 ? (
        <p className="rounded-xl border border-[#f59d96] bg-[#fee4e2] px-4 py-2 text-[#a61d14]">
          No active institution membership found. Contact your university administrator.
        </p>
      ) : (
        <p>Opening your role workspace...</p>
      )}
    </div>
  );
}
