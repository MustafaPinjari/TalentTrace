"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  ArrowRight,
  Award,
  Briefcase,
  CheckCircle2,
  Database,
  FileCheck2,
  Fingerprint,
  Lock,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

import {
  AuthStoryIllustration,
  CareerGrowthIllustration,
} from "@/components/illustrations/EditorialArtwork";
import { BrandFooter } from "@/components/layout/BrandFooter";
import { BrandMark } from "@/components/ui/BrandMark";
import { Badge, Button } from "@/components/ui/Primitives";
import { LoginScreen } from "@/features/authentication/LoginScreen";
import { apiRequest } from "@/lib/api-client";
import type { UserProfile } from "@/types/domain";

const STAKEHOLDER_CARDS = [
  {
    role: "Students",
    email: "student@quasar.edu",
    badgeTone: "lavender" as const,
    cardSurface: "bg-white",
    icon: Award,
    title: "Demonstrate real engineering proof",
    points: [
      "Upload PDFs, screenshots, ZIPs & repo metadata with SHA-256 versioning",
      "Discover skill gaps against target roles before campus drives",
      "Control explicit consent before recruiters inspect your dossier",
    ],
  },
  {
    role: "T&P Officers",
    email: "officer@quasar.edu",
    badgeTone: "yellow" as const,
    cardSurface: "bg-[#f2eafe]",
    icon: FileCheck2,
    title: "Audit & approve campus cohorts",
    points: [
      "Verify or flag evidence submissions with revision traceability",
      "Import student rosters cleanly via dry-run validated CSV",
      "Issue final human-in-the-loop placement eligibility sign-offs",
    ],
  },
  {
    role: "Recruiters",
    email: "recruiter@quasar.edu",
    badgeTone: "accent" as const,
    cardSurface: "bg-[#fef5d4]",
    icon: Briefcase,
    title: "Hire with verified confidence",
    points: [
      "Inspect only consented candidates with officer-verified artifacts",
      "Download immutable proof attachments directly from the platform",
      "Normalize job skills & review T&P-approved shortlists",
    ],
  },
  {
    role: "University Admins",
    email: "admin@quasar.edu",
    badgeTone: "neutral" as const,
    cardSurface: "bg-white",
    icon: ShieldCheck,
    title: "Govern tenants & tamper-evident logs",
    points: [
      "Enforce strict multi-institution separation & RBAC matrices",
      "Audit every role & eligibility mutation on a SHA-256 hash chain",
      "Keep governance oversight isolated from operational approvals",
    ],
  },
] as const;

const PIPELINE_STEPS = [
  {
    step: "01",
    title: "Evidence Submission",
    detail: "Projects, repositories, certificates, and ZIP archives hashed on ingestion.",
    tone: "bg-white",
  },
  {
    step: "02",
    title: "Advisory Skill Analysis",
    detail: "Skill claims and artifact signals mapped transparently without auto-approving.",
    tone: "bg-[#f2eafe]",
  },
  {
    step: "03",
    title: "Officer Verification",
    detail: "T&P officers inspect attachments, flag revisions, or confirm competency proof.",
    tone: "bg-white",
  },
  {
    step: "04",
    title: "Practical Assessment",
    detail: "Role-aligned evaluations benchmark hands-on implementation quality.",
    tone: "bg-[#fef5d4]",
  },
  {
    step: "05",
    title: "Consent-Gated Discovery",
    detail: "Students control when verified dossiers become visible to campus recruiters.",
    tone: "bg-white",
  },
  {
    step: "06",
    title: "Human Approval Gate",
    detail: "Final placement eligibility decisions remain accountable and audit-logged.",
    tone: "bg-[#ffe8e2]",
  },
] as const;

export function LandingPage({
  onAuthenticated,
}: {
  onAuthenticated: (user: UserProfile) => void;
}) {
  const [selectedEmail, setSelectedEmail] = useState<string>("");
  const [coreStatus, setCoreStatus] = useState<"checking" | "online" | "offline">("checking");
  const [agentStatus, setAgentStatus] = useState<"checking" | "online" | "offline">("checking");

  useEffect(() => {
    let active = true;
    apiRequest("/health/", { target: "core" })
      .then(() => {
        if (active) setCoreStatus("online");
      })
      .catch(() => {
        if (active) setCoreStatus("offline");
      });
    apiRequest("/health", { target: "agent" })
      .then(() => {
        if (active) setAgentStatus("online");
      })
      .catch(() => {
        if (active) setAgentStatus("offline");
      });
    return () => {
      active = false;
    };
  }, []);

  const scrollToSignIn = (emailHint?: string) => {
    if (emailHint) setSelectedEmail(emailHint);
    const el = document.getElementById("signin");
    if (el) el.scrollIntoView({ behavior: "smooth" });
  };

  return (
    <div id="top" className="flex min-h-screen flex-col overflow-x-clip text-[#151313]">
      {/* Top Editorial Navigation */}
      <header className="sticky top-0 z-30 border-b border-[#d8d4ca] bg-[#f7f7f5]/95 backdrop-blur-sm">
        <div className="mx-auto flex h-20 max-w-7xl items-center justify-between gap-3 px-4 sm:px-8">
          <Link href="/" className="flex shrink-0 items-center whitespace-nowrap">
            <BrandMark size={40} showWordmark />
          </Link>

          <nav aria-label="Landing navigation" className="hidden items-center gap-7 whitespace-nowrap text-[15px] font-medium text-[#4a4746] lg:flex">
            <a href="#signin" className="hover:text-[#151313]">
              Sign In
            </a>
            <a href="#stakeholders" className="hover:text-[#151313]">
              Stakeholders
            </a>
            <a href="#workflow" className="hover:text-[#151313]">
              Workflow
            </a>
            <a href="#architecture" className="hover:text-[#151313]">
              Security
            </a>
          </nav>

          <div className="flex shrink-0 items-center gap-2.5 whitespace-nowrap sm:gap-3">
            <Badge
              tone={coreStatus === "online" ? "success" : coreStatus === "offline" ? "danger" : "neutral"}
              className="hidden sm:inline-flex"
            >
              Core API · {coreStatus}
            </Badge>
            <Link
              href="/login"
              className="hidden h-10 items-center rounded-xl border-[1.5px] border-[#d6d3cb] bg-white px-4 text-sm font-semibold text-[#151313] shadow-[0_3px_0_rgba(21,19,19,0.08)] transition-colors hover:border-[#151313] md:inline-flex"
            >
              Dedicated Login
            </Link>
            <Button variant="primary" size="sm" onClick={() => scrollToSignIn()} className="sm:min-h-11 sm:px-5 sm:text-[15px]">
              <span className="sm:hidden">Sign in</span>
              <span className="hidden sm:inline">Enter Workspace</span>
              <ArrowRight className="h-4 w-4" />
            </Button>
          </div>
        </div>
      </header>

      <main className="flex-1 overflow-x-clip">
        {/* Hero Section */}
        <section className="mx-auto grid max-w-7xl items-center gap-12 px-5 py-14 sm:px-8 lg:grid-cols-12 lg:py-20">
          <div className="min-w-0 lg:col-span-6">
            <Badge tone="yellow" className="mb-5">
              <Sparkles className="h-4 w-4" />
              Agentic Placement Intelligence &amp; Verified Competency
            </Badge>

            <h1 className="text-4xl font-bold leading-[1.08] tracking-tight text-[#151313] sm:text-5xl lg:text-[58px]">
              From claimed skills to{" "}
              <span className="text-[#ff5734]">verified</span> campus capabilities.
            </h1>

            <p className="mt-5 max-w-xl text-lg leading-relaxed text-[#4a4746]">
              TalentTrace replaces resume guesswork with evidence-backed dossiers,
              multi-tenant university governance, and human-approved placement workflows.
            </p>

            <div className="mt-8 flex flex-wrap items-center gap-4">
              <Button variant="primary" size="lg" onClick={() => scrollToSignIn()}>
                Sign in to Workspace
                <ArrowRight className="h-5 w-5" />
              </Button>
              <a
                href="#workflow"
                className="inline-flex h-12 items-center gap-2 rounded-2xl border-[1.5px] border-[#151313] bg-white px-6 text-base font-semibold text-[#151313] shadow-[0_4px_0_#151313] transition-transform hover:-translate-y-0.5"
              >
                Explore 6-stage flow
              </a>
            </div>

            {/* 3 Architecture Proof Cards (inspired by Learnify focal triad, zero fake counts) */}
            <div className="mt-10 grid gap-4 sm:grid-cols-3">
              <div className="rounded-2xl border-2 border-[#151313] bg-white p-5 shadow-[0_5px_0_#151313]">
                <Badge tone="lavender">Cryptographic</Badge>
                <p className="tt-tabular mt-3 text-2xl font-bold text-[#151313]">SHA-256</p>
                <p className="mt-1 text-xs font-medium text-[#4a4746]">
                  Versioned evidence &amp; audit ledger
                </p>
              </div>
              <div className="rounded-2xl border-2 border-[#151313] bg-[#be94f5] p-5 shadow-[0_5px_0_#151313]">
                <Badge tone="yellow">Multi-Tenant</Badge>
                <p className="tt-tabular mt-3 text-2xl font-bold text-[#151313]">4 Roles</p>
                <p className="mt-1 text-xs font-medium text-[#151313]">
                  PostgreSQL RLS tenant isolation
                </p>
              </div>
              <div className="rounded-2xl border-2 border-[#151313] bg-[#fccc42] p-5 shadow-[0_5px_0_#151313]">
                <Badge tone="neutral">Accountable</Badge>
                <p className="tt-tabular mt-3 text-2xl font-bold text-[#151313]">Human Gate</p>
                <p className="mt-1 text-xs font-medium text-[#151313]">
                  AI advises; T&amp;P officers decide
                </p>
              </div>
            </div>
          </div>

          <div className="min-w-0 lg:col-span-6">
            <div className="rounded-3xl border-2 border-[#151313] bg-[#f2eafe] p-6 sm:p-8 shadow-[0_10px_0_#151313]">
              <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
                <Badge tone="lavender">Interactive Verification Trace</Badge>
                <span className="font-mono text-xs font-semibold text-[#5a3494]">
                  {agentStatus === "online" ? "Agent API Connected" : "Core API Ready"}
                </span>
              </div>
              <div className="rounded-2xl border-2 border-[#151313] bg-[#f7f7f5] p-5 shadow-[0_4px_0_rgba(21,19,19,0.12)]">
                <AuthStoryIllustration />
              </div>
              <div className="mt-5 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#151313] bg-white px-5 py-4 shadow-[0_3px_0_#151313]">
                <div>
                  <p className="text-sm font-bold text-[#151313]">
                    Live Role-Scoped Platform
                  </p>
                  <p className="text-xs text-[#4a4746]">
                    Backed by Django Core API, PostgreSQL 16 RLS &amp; FastAPI orchestration
                  </p>
                </div>
                <CheckCircle2 className="h-6 w-6 shrink-0 text-[#146c43]" />
              </div>
            </div>
          </div>
        </section>

        {/* Embedded Institutional Sign In Section */}
        <section
          id="signin"
          className="border-y border-[#d8d4ca] bg-white/80 py-14 sm:py-16"
        >
          <div className="mx-auto max-w-7xl px-5 sm:px-8">
            <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
              <div>
                <Badge tone="accent">Authenticated Access</Badge>
                <h2 className="mt-3 text-3xl font-bold tracking-tight text-[#151313] sm:text-4xl">
                  Sign in to your <span className="text-[#ff5734]">institutional</span> workspace
                </h2>
              </div>
              <p className="max-w-md text-[15px] text-[#4a4746]">
                Choose a perspective to prefill a sample institutional email or enter your own
                verified university credentials.
              </p>
            </div>

            <LoginScreen
              embedded
              preselectedEmail={selectedEmail}
              onAuthenticated={onAuthenticated}
            />
          </div>
        </section>

        {/* Stakeholder Cards Section */}
        <section id="stakeholders" className="mx-auto max-w-7xl px-5 py-16 sm:px-8 lg:py-20">
          <div className="mb-10 flex flex-wrap items-end justify-between gap-4">
            <div>
              <Badge tone="yellow">Role-Based Workspaces</Badge>
              <h2 className="mt-3 text-3xl font-bold tracking-tight text-[#151313] sm:text-4xl">
                Built for every campus placement <span className="text-[#ff5734]">stakeholder</span>
              </h2>
            </div>
            <p className="max-w-md text-[15px] text-[#4a4746]">
              Strict server-side RBAC separation ensures every role sees only permitted records.
            </p>
          </div>

          <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-4">
            {STAKEHOLDER_CARDS.map((card) => {
              const Icon = card.icon;
              return (
                <div
                  key={card.role}
                  className={`flex flex-col justify-between rounded-3xl border-2 border-[#151313] p-6 shadow-[0_7px_0_#151313] transition-transform duration-150 hover:-translate-y-1 ${card.cardSurface}`}
                >
                  <div>
                    <div className="flex items-center justify-between gap-2">
                      <Badge tone={card.badgeTone}>{card.role}</Badge>
                      <span className="flex h-10 w-10 items-center justify-center rounded-xl border border-[#151313] bg-white">
                        <Icon className="h-5 w-5 text-[#ff5734]" />
                      </span>
                    </div>
                    <h3 className="mt-4 text-xl font-bold text-[#151313]">{card.title}</h3>
                    <ul className="mt-4 space-y-2.5 text-sm text-[#4a4746]">
                      {card.points.map((pt) => (
                        <li key={pt} className="flex items-start gap-2">
                          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#146c43]" />
                          <span>{pt}</span>
                        </li>
                      ))}
                    </ul>
                  </div>

                  <Button
                    variant="primary"
                    size="md"
                    className="mt-6 w-full"
                    onClick={() => scrollToSignIn(card.email)}
                  >
                    Sign in as {card.role.replace(/s$/, "")}
                  </Button>
                </div>
              );
            })}
          </div>
        </section>

        {/* Yellow Spotlight Banner + Verification Pipeline */}
        <section id="workflow" className="mx-auto max-w-7xl px-5 pb-16 sm:px-8">
          <div className="rounded-3xl border-2 border-[#151313] bg-[#fccc42] p-7 sm:p-10 shadow-[0_9px_0_#151313]">
            <div className="grid items-center gap-8 lg:grid-cols-12">
              <div className="lg:col-span-8">
                <Badge tone="neutral">End-to-End Lifecycle</Badge>
                <h2 className="mt-3 text-3xl font-bold text-[#151313] sm:text-4xl">
                  Every placement shortlist traces back to verified student proof.
                </h2>
                <p className="mt-3 max-w-2xl text-base text-[#151313]/85">
                  Instead of opaque resume scores, TalentTrace enforces a transparent six-stage
                  verification flow with student consent and human sign-off at the center.
                </p>
              </div>
              <div className="flex justify-center lg:col-span-4">
                <div className="rounded-2xl border-2 border-[#151313] bg-white p-5 shadow-[0_5px_0_#151313]">
                  <CareerGrowthIllustration className="h-28 w-36" />
                </div>
              </div>
            </div>

            <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {PIPELINE_STEPS.map((item) => (
                <div
                  key={item.step}
                  className={`rounded-2xl border-2 border-[#151313] p-5 shadow-[0_4px_0_#151313] ${item.tone}`}
                >
                  <span className="font-mono text-xs font-bold text-[#ff5734]">
                    STEP {item.step}
                  </span>
                  <h3 className="mt-1.5 text-lg font-bold text-[#151313]">{item.title}</h3>
                  <p className="mt-1.5 text-sm leading-relaxed text-[#4a4746]">{item.detail}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Architecture & Security Trust Bar */}
        <section id="architecture" className="mx-auto max-w-7xl px-5 pb-16 sm:px-8">
          <div className="grid gap-5 rounded-3xl border-2 border-[#151313] bg-white p-7 shadow-[0_6px_0_#151313] md:grid-cols-3">
            <div className="flex items-start gap-3.5">
              <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-[#151313] bg-[#f2eafe]">
                <Database className="h-5 w-5 text-[#5a3494]" />
              </div>
              <div>
                <h3 className="text-base font-bold text-[#151313]">PostgreSQL 16 RLS</h3>
                <p className="mt-1 text-sm text-[#4a4746]">
                  18 tenant-scoped tables protected by FORCE ROW LEVEL SECURITY and HMAC-signed
                  transaction context.
                </p>
              </div>
            </div>
            <div className="flex items-start gap-3.5">
              <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-[#151313] bg-[#fef5d4]">
                <Fingerprint className="h-5 w-5 text-[#151313]" />
              </div>
              <div>
                <h3 className="text-base font-bold text-[#151313]">Immutable Evidence &amp; Audit</h3>
                <p className="mt-1 text-sm text-[#4a4746]">
                  Append-only revision snapshots and SHA-256 hash-chained audit logs guarded by
                  database triggers.
                </p>
              </div>
            </div>
            <div className="flex items-start gap-3.5">
              <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-[#151313] bg-[#ffe8e2]">
                <Lock className="h-5 w-5 text-[#ff5734]" />
              </div>
              <div>
                <h3 className="text-base font-bold text-[#151313]">Privacy &amp; Consent First</h3>
                <p className="mt-1 text-sm text-[#4a4746]">
                  Recruiters only see students who explicitly enable visibility and T&amp;P-verified
                  evidence artifacts.
                </p>
              </div>
            </div>
          </div>
        </section>
      </main>

      <BrandFooter systemStatus={coreStatus} />
    </div>
  );
}
