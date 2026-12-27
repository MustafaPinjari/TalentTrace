"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  ArrowRight,
  Award,
  Briefcase,
  CheckCircle2,
  Eye,
  EyeOff,
  FileCheck2,
  ShieldCheck,
  Sparkles,
  Users,
} from "lucide-react";

import { AuthStoryIllustration } from "@/components/illustrations/EditorialArtwork";
import { BrandFooter } from "@/components/layout/BrandFooter";
import { ServiceHealthBadge } from "@/components/shared/ServiceHealthBadge";
import { BrandMark } from "@/components/ui/BrandMark";
import { Badge, Button, InlineAlert, Input } from "@/components/ui/Primitives";
import { useServiceHealth } from "@/hooks/useServiceHealth";
import { ApiClientError } from "@/lib/api-client";
import { authService } from "@/services/talenttrace";
import type { MembershipRole, UserProfile } from "@/types/domain";

export const ROLE_EXPERIENCES = [
  {
    key: "student",
    label: "Student",
    sampleEmail: "student@quasar.edu",
    icon: Award,
    pillTone: "lavender" as const,
    headline: "Turn code & projects into verified skill proof.",
    summary:
      "Submit SHA-256 stamped evidence, inspect personalized skill-gap paths, and control recruiter visibility.",
  },
  {
    key: "tp_officer",
    label: "T&P Officer",
    sampleEmail: "officer@quasar.edu",
    icon: FileCheck2,
    pillTone: "yellow" as const,
    headline: "Verify campus dossiers & approve placements.",
    summary:
      "Review student evidence revisions, manage institutional cohorts, and issue human-approved eligibility decisions.",
  },
  {
    key: "recruiter",
    label: "Recruiter",
    sampleEmail: "recruiter@quasar.edu",
    icon: Briefcase,
    pillTone: "accent" as const,
    headline: "Discover consented, evidence-backed talent.",
    summary:
      "Filter verified candidate dossiers, download approved proof bundles, and track campus hiring drives.",
  },
  {
    key: "university_admin",
    label: "University Admin",
    sampleEmail: "admin@quasar.edu",
    icon: ShieldCheck,
    pillTone: "neutral" as const,
    headline: "Govern multi-tenant roles & immutable audits.",
    summary:
      "Manage institution memberships, inspect the RBAC permission matrix, and verify SHA-256 audit chains.",
  },
] as const;

interface LoginScreenProps {
  onAuthenticated: (user: UserProfile) => void;
  embedded?: boolean;
  preselectedEmail?: string;
  initialNotice?: string | null;
}

export function LoginScreen({
  onAuthenticated,
  embedded = false,
  preselectedEmail,
  initialNotice = null,
}: LoginScreenProps) {
  const [selectedRoleKey, setSelectedRoleKey] = useState<string>("student");
  const [trackedPreselect, setTrackedPreselect] = useState<string>("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [sessionStateLabel, setSessionStateLabel] = useState<string>(
    initialNotice ? "SESSION EXPIRED" : "NOT AUTHENTICATED",
  );
  const [noticeBanner, setNoticeBanner] = useState<string | null>(initialNotice);
  const { coreStatus, agentStatus, runnerStatus, coreDetail, refreshHealth } =
    useServiceHealth(!embedded);

  useEffect(() => {
    if (typeof window === "undefined") return;
    let active = true;
    const reason = new URLSearchParams(window.location.search).get("reason");
    if (reason === "session_expired") {
      Promise.resolve().then(() => {
        if (!active) return;
        setSessionStateLabel("SESSION EXPIRED");
        setNoticeBanner("SESSION EXPIRED · Your previous session expired. Sign in again.");
      });
    }
    return () => {
      active = false;
    };
  }, []);

  if (preselectedEmail && preselectedEmail !== trackedPreselect) {
    setTrackedPreselect(preselectedEmail);
    setEmail(preselectedEmail);
    const matched = ROLE_EXPERIENCES.find((r) => r.sampleEmail === preselectedEmail);
    if (matched) setSelectedRoleKey(matched.key);
  }

  async function handleLogin(targetEmail: string, targetPassword: string) {
    setSubmitting(true);
    setError(null);
    setNoticeBanner(null);
    try {
      const user = await authService.login(targetEmail, targetPassword);
      onAuthenticated(user);
    } catch (err) {
      if (err instanceof ApiClientError) {
        if (err.category === "authentication_failed") {
          setSessionStateLabel("AUTHENTICATION FAILED");
          setError(`AUTHENTICATION FAILED · ${err.message}`);
        } else if (err.category === "access_denied") {
          setSessionStateLabel("ACCESS DENIED");
          setError(`ACCESS DENIED · ${err.message}`);
        } else if (err.category === "offline" || err.category === "timeout") {
          void refreshHealth();
          setError(`${err.statusLabel} · ${err.message}`);
        } else {
          setError(err.message);
        }
      } else {
        void refreshHealth();
        setError("OFFLINE · Could not reach Core API on http://127.0.0.1:8000.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  async function handleDemoLogin(roleKey: MembershipRole) {
    setSubmitting(true);
    setError(null);
    setNoticeBanner(null);
    try {
      const user = await authService.demoLogin(roleKey);
      onAuthenticated(user);
    } catch (err) {
      if (err instanceof ApiClientError) {
        if (err.category === "offline" || err.category === "timeout") {
          void refreshHealth();
        }
        setError(`${err.statusLabel} · ${err.message}`);
      } else {
        void refreshHealth();
        setError("OFFLINE · Could not reach Core API on http://127.0.0.1:8000.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  const demoDisabled = process.env.NEXT_PUBLIC_DISABLE_DEMO_LOGIN === "true";

  const activeRole =
    ROLE_EXPERIENCES.find((r) => r.key === selectedRoleKey) ?? ROLE_EXPERIENCES[0];

  const formCard = (
    <div className="space-y-5">
      <div>
        <p className="mb-2.5 text-sm font-semibold text-[#4a4746]">
          Select workspace perspective
        </p>
        <div className="flex flex-wrap gap-2.5">
          {ROLE_EXPERIENCES.map((role) => {
            const Icon = role.icon;
            const isSelected = role.key === selectedRoleKey;
            return (
              <button
                key={role.key}
                type="button"
                onClick={() => {
                  setSelectedRoleKey(role.key);
                  if (!email || ROLE_EXPERIENCES.some((r) => r.sampleEmail === email)) {
                    setEmail(role.sampleEmail);
                  }
                }}
                className={`flex h-11 items-center gap-2 rounded-xl border-[1.5px] px-4 text-left text-[13px] font-semibold whitespace-nowrap transition-all cursor-pointer ${
                  isSelected
                    ? "border-[#151313] bg-[#f2eafe] text-[#151313] shadow-[0_3px_0_#151313]"
                    : "border-[#d6d3cb] bg-white text-[#4a4746] hover:border-[#151313]"
                }`}
              >
                <Icon className="h-4 w-4 shrink-0 text-[#ff5734]" />
                <span>{role.label}</span>
              </button>
            );
          })}
        </div>
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          void handleLogin(email.trim(), password);
        }}
        className="space-y-5 rounded-3xl border-2 border-[#151313] bg-white p-7 sm:p-8 shadow-[0_8px_0_#151313]"
      >
        <div>
          <label
            htmlFor="login-email"
            className="mb-2 block text-[15px] font-semibold text-[#151313]"
          >
            Institutional email
          </label>
          <Input
            id="login-email"
            type="email"
            autoComplete="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="you@institution.edu"
            className="h-12 text-base"
          />
        </div>

        <div>
          <label
            htmlFor="login-password"
            className="mb-2 block text-[15px] font-semibold text-[#151313]"
          >
            Password
          </label>
          <div className="relative">
            <Input
              id="login-password"
              type={showPassword ? "text" : "password"}
              autoComplete="current-password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter your institutional password"
              className="h-12 pr-11 text-base"
            />
            <button
              type="button"
              onClick={() => setShowPassword((prev) => !prev)}
              aria-label={showPassword ? "Hide password" : "Show password"}
              className="absolute right-3 top-1/2 -translate-y-1/2 rounded-lg p-1.5 text-[#6e6a68] hover:text-[#151313]"
            >
              {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
            </button>
          </div>
        </div>

        {noticeBanner ? <InlineAlert tone="info" message={noticeBanner} /> : null}
        {error ? <InlineAlert tone="error" message={error} /> : null}

        <Button
          type="submit"
          variant="primary"
          size="lg"
          disabled={submitting}
          className="h-12 w-full text-base"
        >
          <span>{submitting ? "Signing in..." : "Sign in"}</span>
          <ArrowRight className="h-4 w-4" />
        </Button>

        {!demoDisabled ? (
          <Button
            type="button"
            variant="lavender"
            size="lg"
            disabled={submitting}
            data-testid="dummy-login-button"
            onClick={() => void handleDemoLogin(activeRole.key as MembershipRole)}
            className="h-11 w-full text-sm"
          >
            <Sparkles className="h-4 w-4" />
            <span>Dummy Login · {activeRole.label}</span>
          </Button>
        ) : null}

        <p className="text-center text-xs text-[#6e6a68]">
          Session-authenticated &amp; CSRF-protected · Dummy Login connects using the
          selected role perspective without typing a password.
        </p>
      </form>
    </div>
  );

  if (embedded) {
    return (
      <div className="grid items-center gap-10 lg:grid-cols-12">
        <div className="lg:col-span-6">{formCard}</div>
        <div className="lg:col-span-6">
          <div className="rounded-3xl border-2 border-[#151313] bg-[#f2eafe] p-7 sm:p-8 shadow-[0_8px_0_#151313]">
            <div className="flex flex-wrap items-center justify-between gap-2 pb-4">
              <div>
                <Badge tone={activeRole.pillTone}>{activeRole.label} Perspective</Badge>
                <h3 className="mt-2.5 text-xl font-bold text-[#151313]">
                  {activeRole.headline}
                </h3>
              </div>
              <Users className="h-6 w-6 text-[#5a3494]" />
            </div>
            <p className="mb-5 text-[15px] leading-relaxed text-[#4a4746]">{activeRole.summary}</p>
            <div className="grid gap-3.5 sm:grid-cols-3">
              <div className="rounded-2xl border border-[#151313] bg-white p-4 shadow-[0_3px_0_#151313]">
                <p className="text-xs font-semibold text-[#6e6a68]">Stage 01</p>
                <p className="mt-1 text-sm font-bold text-[#151313]">Evidence Vault</p>
                <p className="mt-1 text-xs text-[#4a4746]">SHA-256 artifact versioning</p>
              </div>
              <div className="rounded-2xl border border-[#151313] bg-[#be94f5] p-4 shadow-[0_3px_0_#151313]">
                <p className="text-xs font-semibold text-[#151313]">Stage 02</p>
                <p className="mt-1 text-sm font-bold text-[#151313]">TPO Verification</p>
                <p className="mt-1 text-xs text-[#151313]">Faculty-reviewed proof &amp; rubrics</p>
              </div>
              <div className="rounded-2xl border border-[#151313] bg-[#fccc42] p-4 shadow-[0_3px_0_#151313]">
                <div className="flex items-center justify-between">
                  <p className="text-xs font-semibold text-[#151313]">Stage 03</p>
                  <CheckCircle2 className="h-4 w-4 text-[#151313]" />
                </div>
                <p className="mt-1 text-sm font-bold text-[#151313]">Trusted Hiring</p>
                <p className="mt-1 text-xs text-[#151313]">Consent-gated recruiter view</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex min-h-screen flex-col text-[#151313]">
      <header className="sticky top-0 z-20 border-b border-[#d8d4ca] bg-[#f7f7f5]/95 backdrop-blur-sm">
        <div className="mx-auto flex h-20 max-w-7xl items-center justify-between gap-4 px-5 sm:px-8">
          <Link href="/" className="flex items-center">
            <BrandMark size={42} showWordmark />
          </Link>

          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span data-testid="auth-state-badge" className="inline-flex">
              <Badge tone="neutral">{sessionStateLabel}</Badge>
            </span>
            <ServiceHealthBadge service="core" status={coreStatus} detail={coreDetail} />
            <ServiceHealthBadge
              service="agent"
              status={agentStatus}
              className="hidden sm:inline-flex"
            />
            <ServiceHealthBadge
              service="runner"
              status={runnerStatus}
              className="hidden md:inline-flex"
            />
          </div>
        </div>
      </header>

      <main className="mx-auto grid w-full max-w-7xl flex-1 items-center gap-12 px-5 py-12 sm:px-8 lg:grid-cols-12 lg:py-16">
        <section className="lg:col-span-6">
          <Badge tone="yellow" className="mb-4">
            <Sparkles className="h-3.5 w-3.5" />
            Verified Competency &amp; Placement Platform
          </Badge>

          <h1 className="text-4xl font-bold leading-[1.12] tracking-tight text-[#151313] sm:text-5xl">
            From claimed skills to{" "}
            <span className="text-[#ff5734]">verified</span> capabilities.
          </h1>

          <p className="mt-4 max-w-xl text-base leading-relaxed text-[#4a4746]">
            Sign in with your verified institutional account to access your multi-tenant
            workspace, evidence ledger, and human-approved placement workflows.
          </p>

          <div className="mt-7">{formCard}</div>
        </section>

        <section className="lg:col-span-6">
          <div className="rounded-3xl border-2 border-[#151313] bg-[#f2eafe] p-6 sm:p-8 shadow-[0_10px_0_#151313]">
            <div className="flex flex-wrap items-center justify-between gap-2 pb-4">
              <div>
                <Badge tone={activeRole.pillTone}>{activeRole.label} Perspective</Badge>
                <h2 className="mt-2.5 text-xl font-bold text-[#151313]">
                  {activeRole.headline}
                </h2>
              </div>
              <Users className="h-6 w-6 text-[#5a3494]" />
            </div>

            <p className="mb-5 text-[15px] text-[#4a4746]">{activeRole.summary}</p>

            <div className="rounded-2xl border-2 border-[#151313] bg-[#f7f7f5] p-4 shadow-[0_4px_0_rgba(21,19,19,0.12)]">
              <AuthStoryIllustration />
            </div>

            <div className="mt-5 grid gap-3.5 sm:grid-cols-3">
              <div className="rounded-2xl border border-[#151313] bg-white p-4 shadow-[0_3px_0_#151313]">
                <p className="text-xs font-semibold text-[#6e6a68]">Stage 01</p>
                <p className="mt-1 text-sm font-bold text-[#151313]">Evidence Vault</p>
                <p className="mt-1 text-xs text-[#4a4746]">SHA-256 artifact versioning</p>
              </div>
              <div className="rounded-2xl border border-[#151313] bg-[#be94f5] p-4 shadow-[0_3px_0_#151313]">
                <p className="text-xs font-semibold text-[#151313]">Stage 02</p>
                <p className="mt-1 text-sm font-bold text-[#151313]">TPO Verification</p>
                <p className="mt-1 text-xs text-[#151313]">Faculty-reviewed proof &amp; rubrics</p>
              </div>
              <div className="rounded-2xl border border-[#151313] bg-[#fccc42] p-4 shadow-[0_3px_0_#151313]">
                <div className="flex items-center justify-between">
                  <p className="text-xs font-semibold text-[#151313]">Stage 03</p>
                  <CheckCircle2 className="h-4 w-4 text-[#151313]" />
                </div>
                <p className="mt-1 text-sm font-bold text-[#151313]">Trusted Hiring</p>
                <p className="mt-1 text-xs text-[#151313]">Consent-gated recruiter view</p>
              </div>
            </div>
          </div>
        </section>
      </main>

      <BrandFooter systemStatus={coreStatus} />
    </div>
  );
}
