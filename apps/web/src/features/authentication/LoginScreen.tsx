"use client";

import { useEffect, useState } from "react";

import { ArrowRightIcon, ShieldCheckIcon } from "@/components/ui/Icons";
import { apiRequest, ApiClientError } from "@/lib/api-client";
import { authService } from "@/services/talenttrace";
import type { UserProfile } from "@/types/domain";

const DEMO_ACCOUNTS = [
  {
    label: "Student",
    email: "student@quasar.edu",
    roleHint: "Submit evidence, run skill-gap analysis, apply to drives",
  },
  {
    label: "T&P Officer",
    email: "officer@quasar.edu",
    roleHint: "Verify evidence, review assessments, approve eligibility",
  },
  {
    label: "Recruiter",
    email: "recruiter@quasar.edu",
    roleHint: "Publish drives, inspect consented & approved dossiers",
  },
  {
    label: "University Admin",
    email: "admin@quasar.edu",
    roleHint: "Manage institutional memberships & inspect audit ledger",
  },
] as const;

interface LoginScreenProps {
  onAuthenticated: (user: UserProfile) => void;
}

export function LoginScreen({ onAuthenticated }: LoginScreenProps) {
  const [email, setEmail] = useState("student@quasar.edu");
  const [password, setPassword] = useState("DemoPassword!2026");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [coreStatus, setCoreStatus] = useState<"checking" | "online" | "offline">("checking");
  const [agentStatus, setAgentStatus] = useState<"checking" | "online" | "offline">("checking");

  useEffect(() => {
    apiRequest("/health/", { target: "core" })
      .then(() => setCoreStatus("online"))
      .catch(() => setCoreStatus("offline"));
    apiRequest("/health", { target: "agent" })
      .then(() => setAgentStatus("online"))
      .catch(() => setAgentStatus("offline"));
  }, []);

  async function handleLogin(targetEmail: string, targetPassword: string) {
    setSubmitting(true);
    setError(null);
    try {
      const user = await authService.login(targetEmail, targetPassword);
      onAuthenticated(user);
    } catch (err) {
      if (err instanceof ApiClientError) {
        setError(err.message);
      } else {
        setError("Could not reach Core API. Verify services/core-api is running on port 8000.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-[#0b0d14] text-[#eef0f5]">
      <header className="border-b border-[rgba(238,240,245,0.08)]">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-6">
          <div className="flex items-center gap-2.5">
            <span
              aria-hidden="true"
              className="flex h-7 w-7 items-center justify-center rounded-md border border-[rgba(238,240,245,0.12)] bg-[#11141c]"
            >
              <span className="h-2 w-2 rounded-full bg-[#f97316]" />
            </span>
            <span className="text-[17px] font-semibold tracking-[-0.01em]">
              TalentTrace
            </span>
          </div>

          <div className="flex items-center gap-4 font-mono text-xs text-[#a3a9b8]">
            <span className="flex items-center gap-1.5">
              <span
                className={`h-2 w-2 rounded-full ${
                  coreStatus === "online"
                    ? "bg-[#4cc38a]"
                    : coreStatus === "offline"
                      ? "bg-[#e5484d]"
                      : "bg-[#7a8296]"
                }`}
              />
              Core API ({coreStatus})
            </span>
            <span className="flex items-center gap-1.5">
              <span
                className={`h-2 w-2 rounded-full ${
                  agentStatus === "online"
                    ? "bg-[#4cc38a]"
                    : agentStatus === "offline"
                      ? "bg-[#e5484d]"
                      : "bg-[#7a8296]"
                }`}
              />
              Agent API ({agentStatus})
            </span>
          </div>
        </div>
      </header>

      <main className="mx-auto grid w-full max-w-6xl flex-1 items-center gap-12 px-6 py-12 lg:grid-cols-12">
        <section className="lg:col-span-6">
          <p className="text-[13px] font-medium text-[#fb923c]">
            Campus placement workspace
          </p>
          <h1 className="mt-2 text-3xl font-medium tracking-[-0.02em] text-[#eef0f5] sm:text-4xl">
            Sign in to TalentTrace
          </h1>
          <p className="mt-3 max-w-md text-[15px] leading-[1.6] text-[#a3a9b8]">
            Multi-tenant placement intelligence connecting student project
            evidence, skill verification, and human-approved hiring decisions.
          </p>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              void handleLogin(email, password);
            }}
            className="mt-8 space-y-4 rounded-xl border border-[rgba(238,240,245,0.08)] bg-[#11141c] p-6"
          >
            <div>
              <label
                htmlFor="login-email"
                className="block text-[13px] font-medium text-[#a3a9b8]"
              >
                Institutional email
              </label>
              <input
                id="login-email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="mt-1.5 h-10 w-full rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#07080d] px-3 text-sm text-[#eef0f5] focus:border-[#f97316] focus:outline-none"
              />
            </div>

            <div>
              <label
                htmlFor="login-password"
                className="block text-[13px] font-medium text-[#a3a9b8]"
              >
                Password
              </label>
              <input
                id="login-password"
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="mt-1.5 h-10 w-full rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#07080d] px-3 text-sm text-[#eef0f5] focus:border-[#f97316] focus:outline-none"
              />
            </div>

            {error && (
              <p
                role="alert"
                className="rounded-lg border border-[rgba(229,72,77,0.35)] bg-[#1a1216] px-3 py-2 text-xs text-[#f28b8d]"
              >
                {error}
              </p>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="inline-flex h-11 w-full items-center justify-center gap-2 rounded-lg bg-[#eef0f5] px-4 text-sm font-medium text-[#0b0d14] transition-colors duration-150 hover:bg-white disabled:opacity-60"
            >
              <span>{submitting ? "Signing in..." : "Sign in"}</span>
              <ArrowRightIcon />
            </button>
          </form>
        </section>

        <section className="lg:col-span-6">
          <div className="rounded-2xl border border-[rgba(238,240,245,0.08)] bg-[#07080d] p-2">
            <div className="rounded-xl border border-[rgba(238,240,245,0.08)] bg-[#11141c] p-6">
              <div className="flex items-center justify-between border-b border-[rgba(238,240,245,0.08)] pb-4">
                <div>
                  <h2 className="text-base font-medium text-[#eef0f5]">
                    Seeded demo accounts
                  </h2>
                  <p className="mt-1 text-xs text-[#7a8296]">
                    Quasar Institute of Technology · Password: DemoPassword!2026
                  </p>
                </div>
                <ShieldCheckIcon className="h-4 w-4 text-[#fb923c]" />
              </div>

              <div className="mt-4 divide-y divide-[rgba(238,240,245,0.06)]">
                {DEMO_ACCOUNTS.map((acct) => (
                  <div
                    key={acct.email}
                    className="flex items-center justify-between gap-4 py-3.5 first:pt-1 last:pb-1"
                  >
                    <div className="min-w-0">
                      <p className="text-sm font-medium text-[#eef0f5]">
                        {acct.label}
                      </p>
                      <p className="font-mono text-xs text-[#a3a9b8]">
                        {acct.email}
                      </p>
                      <p className="mt-0.5 text-xs text-[#7a8296]">
                        {acct.roleHint}
                      </p>
                    </div>
                    <button
                      type="button"
                      disabled={submitting}
                      onClick={() => {
                        setEmail(acct.email);
                        setPassword("DemoPassword!2026");
                        void handleLogin(acct.email, "DemoPassword!2026");
                      }}
                      className="shrink-0 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#1a1e28] px-3 py-1.5 text-xs font-medium text-[#eef0f5] transition-colors duration-150 hover:bg-[#222734] disabled:opacity-50"
                    >
                      Enter as {acct.label}
                    </button>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </section>
      </main>
    </div>
  );
}
