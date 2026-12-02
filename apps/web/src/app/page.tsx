import { SiteFooter } from "@/components/layout/SiteFooter";
import { SiteHeader } from "@/components/layout/SiteHeader";
import { SectionHeading } from "@/components/ui/SectionHeading";
import { env } from "@/config/env";

const USER_GROUPS = [
  {
    role: "Students",
    accent: "border-orange-500/60",
    summary:
      "Connect repositories, projects, and certificates to build an evidence-backed competency trace instead of an unverified resume.",
    capabilities: [
      "Submit project & certificate artifacts",
      "Inspect AI-assisted skill-gap analysis",
      "Follow personalized upskilling paths",
      "Complete practical verification tasks",
    ],
  },
  {
    role: "Placement Officers & Faculty",
    accent: "border-violet-500/60",
    summary:
      "Automate drive coordination and candidate readiness tracking while keeping final eligibility and placement approvals strictly human-owned.",
    capabilities: [
      "Review evidence trails & AI rationale",
      "Approve or override eligibility shortlists",
      "Monitor cohort skill-readiness gaps",
      "Inspect tamper-evident audit records",
    ],
  },
  {
    role: "Recruiters",
    accent: "border-orange-500/60",
    summary:
      "Collaborate directly with campus placement teams using verified capability profiles matched against real role benchmarks.",
    capabilities: [
      "Define structured job skill profiles",
      "Review verified competency evidence",
      "Track drive progress & interview rounds",
      "Receive governance-checked shortlists",
    ],
  },
  {
    role: "Institution Administrators",
    accent: "border-violet-500/60",
    summary:
      "Govern multi-tenant institutional boundaries, role-based access controls, consent policies, and verifiable compliance logs.",
    capabilities: [
      "Isolate campus tenant data & memberships",
      "Enforce RBAC across roles and drives",
      "Audit AI recommendations & decisions",
      "Configure institutional verification policies",
    ],
  },
] as const;

const WORKFLOW_STEPS = [
  {
    step: "01",
    title: "Evidence Submission",
    detail:
      "Students link code repositories, academic projects, internships, and certifications into their institutional tenant profile.",
  },
  {
    step: "02",
    title: "Agentic Skill Analysis",
    detail:
      "Specialized LangGraph nodes analyze submitted artifacts against industry role standards to verify claims and surface skill gaps.",
  },
  {
    step: "03",
    title: "Learning & Practical Checks",
    detail:
      "Targeted learning roadmaps close missing skills; practical assessments validate hands-on capability inside isolated execution boundaries.",
  },
  {
    step: "04",
    title: "Human-Approved Placement",
    detail:
      "Placement officers review advisory shortlists and make the authoritative eligibility decision, recorded in an append-only audit trail.",
  },
] as const;

const ARCHITECTURE_MODULES = [
  {
    name: "apps/web",
    stack: "Next.js · TypeScript · Tailwind CSS",
    status: "Initialized",
    role: "Responsive portal for students, placement officers, recruiters, and administrators.",
  },
  {
    name: "apps/mobile",
    stack: "Flutter · Riverpod · GoRouter · Dio",
    status: "Initialized",
    role: "Mobile companion for evidence capture, competency tracking, and drive notifications.",
  },
  {
    name: "services/core-api",
    stack: "Django REST Framework · PostgreSQL",
    status: "Initialized",
    role: "Authoritative system of record for tenants, users, evidence, placements, and audit logs.",
  },
  {
    name: "services/agent-api",
    stack: "FastAPI · LangGraph",
    status: "Initialized",
    role: "Coordinated multi-agent orchestration for evidence intelligence, skill gaps, and governance.",
  },
  {
    name: "services/assessment-runner",
    stack: "Isolated Execution Contracts",
    status: "Planned",
    role: "Future sandboxed service for running untrusted practical coding assessments safely.",
  },
] as const;

export default function HomePage() {
  return (
    <div className="flex min-h-screen flex-col bg-[#0D1117] text-slate-100">
      <SiteHeader />

      <main className="flex-1">
        {/* Hero */}
        <section className="border-b border-slate-800/80 bg-[#0D1117]">
          <div className="mx-auto max-w-6xl px-6 py-20 sm:py-24">
            <div className="inline-flex items-center gap-2 rounded-md border border-orange-500/40 bg-[#131B29] px-3 py-1 text-xs font-semibold text-orange-400">
              <span>Quasar 5.0 · Problem Statement PS03</span>
              <span aria-hidden="true" className="text-slate-500">
                ·
              </span>
              <span className="text-violet-300">Team Chaos</span>
            </div>

            <h1 className="mt-6 max-w-3xl text-4xl font-bold tracking-tight text-slate-50 sm:text-5xl">
              From Claimed Skills to{" "}
              <span className="text-orange-400">Demonstrated Capabilities.</span>
            </h1>

            <p className="mt-6 max-w-2xl text-lg leading-relaxed text-slate-300">
              TalentTrace is an Agentic Placement Intelligence &amp; Verified
              Competency Platform that replaces self-reported resume claims with
              evidence-backed verification, personalized skill-gap closure, and
              human-approved campus placement governance.
            </p>

            <div className="mt-10 flex flex-wrap gap-4">
              <a
                href="#workflow"
                className="inline-flex items-center justify-center rounded-lg bg-orange-500 px-5 py-2.5 text-sm font-semibold text-slate-950 transition-colors hover:bg-orange-400 focus:outline-none focus-visible:ring-2 focus-visible:ring-orange-400"
              >
                Explore Main Workflow
              </a>
              <a
                href="#architecture"
                className="inline-flex items-center justify-center rounded-lg border border-violet-500/60 bg-[#131B29] px-5 py-2.5 text-sm font-semibold text-slate-100 transition-colors hover:border-violet-400 focus:outline-none focus-visible:ring-2 focus-visible:ring-violet-400"
              >
                View Platform Architecture
              </a>
            </div>
          </div>
        </section>

        {/* Purpose */}
        <section
          id="purpose"
          className="border-b border-slate-800/80 py-16 sm:py-20"
        >
          <div className="mx-auto max-w-6xl px-6">
            <SectionHeading
              eyebrow="Why TalentTrace"
              title="Closing the trust gap between campus learning and hiring."
              description="Traditional campus placements rely on static resumes and opaque shortlists. TalentTrace anchors every skill claim in inspectable evidence while keeping institutional human oversight in full control."
            />

            <div className="mt-10 grid gap-6 md:grid-cols-3">
              <article className="rounded-xl border border-slate-800 bg-[#131B29] p-6">
                <h3 className="text-base font-semibold text-slate-50">
                  Evidence-First Competency
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-300">
                  Repositories, project artifacts, certifications, and practical
                  assessments are linked directly to skill proficiency levels.
                </p>
              </article>

              <article className="rounded-xl border border-slate-800 bg-[#131B29] p-6">
                <h3 className="text-base font-semibold text-slate-50">
                  Advisory Agentic Intelligence
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-300">
                  A coordinated LangGraph workflow assists with evidence triage,
                  skill-gap analysis, and learning plans—without making
                  autonomous final placement decisions.
                </p>
              </article>

              <article className="rounded-xl border border-slate-800 bg-[#131B29] p-6">
                <h3 className="text-base font-semibold text-slate-50">
                  Multi-Tenant Auditability
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-300">
                  Every institution operates in an isolated tenant boundary with
                  role-based access control and tamper-evident decision logs.
                </p>
              </article>
            </div>
          </div>
        </section>

        {/* User Groups */}
        <section
          id="users"
          className="border-b border-slate-800/80 bg-[#0F1520] py-16 sm:py-20"
        >
          <div className="mx-auto max-w-6xl px-6">
            <SectionHeading
              eyebrow="Stakeholders"
              title="Designed for every participant in campus placement."
              description="Dedicated workflows serve students, placement officers, recruiters, and institutional administrators within one governed platform."
            />

            <div className="mt-10 grid gap-6 md:grid-cols-2">
              {USER_GROUPS.map((group) => (
                <article
                  key={group.role}
                  className={`rounded-xl border ${group.accent} bg-[#131B29] p-6`}
                >
                  <h3 className="text-lg font-semibold text-slate-50">
                    {group.role}
                  </h3>
                  <p className="mt-2 text-sm leading-relaxed text-slate-300">
                    {group.summary}
                  </p>
                  <ul className="mt-4 space-y-2 text-sm text-slate-300">
                    {group.capabilities.map((item) => (
                      <li key={item} className="flex items-start gap-2">
                        <span
                          aria-hidden="true"
                          className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-orange-400"
                        />
                        <span>{item}</span>
                      </li>
                    ))}
                  </ul>
                </article>
              ))}
            </div>
          </div>
        </section>

        {/* Workflow */}
        <section
          id="workflow"
          className="border-b border-slate-800/80 py-16 sm:py-20"
        >
          <div className="mx-auto max-w-6xl px-6">
            <SectionHeading
              eyebrow="Core Workflow"
              title="From raw project evidence to approved placement."
              description="Four structured stages ensure competency verification, fair upskilling, and accountable decision-making."
            />

            <ol className="mt-10 grid gap-6 md:grid-cols-2 lg:grid-cols-4">
              {WORKFLOW_STEPS.map((item) => (
                <li
                  key={item.step}
                  className="rounded-xl border border-slate-800 bg-[#131B29] p-6"
                >
                  <span className="font-mono text-xs font-bold text-orange-400">
                    STEP {item.step}
                  </span>
                  <h3 className="mt-2 text-base font-semibold text-slate-50">
                    {item.title}
                  </h3>
                  <p className="mt-2 text-sm leading-relaxed text-slate-300">
                    {item.detail}
                  </p>
                </li>
              ))}
            </ol>
          </div>
        </section>

        {/* Architecture */}
        <section id="architecture" className="py-16 sm:py-20">
          <div className="mx-auto max-w-6xl px-6">
            <SectionHeading
              eyebrow="Monorepo Foundation"
              title="Modular services with clear security boundaries."
              description="Each client and backend service runs independently in local development with explicit API integration boundaries."
            />

            <div className="mt-10 grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {ARCHITECTURE_MODULES.map((mod) => (
                <article
                  key={mod.name}
                  className="rounded-xl border border-slate-800 bg-[#131B29] p-5"
                >
                  <div className="flex items-center justify-between gap-2">
                    <h3 className="font-mono text-sm font-semibold text-slate-50">
                      {mod.name}
                    </h3>
                    <span
                      className={`rounded px-2 py-0.5 text-xs font-medium ${
                        mod.status === "Initialized"
                          ? "bg-orange-500/15 text-orange-300 border border-orange-500/40"
                          : "bg-violet-500/15 text-violet-300 border border-violet-500/40"
                      }`}
                    >
                      {mod.status}
                    </span>
                  </div>
                  <p className="mt-2 text-xs font-medium text-violet-300">
                    {mod.stack}
                  </p>
                  <p className="mt-2 text-sm leading-relaxed text-slate-300">
                    {mod.role}
                  </p>
                </article>
              ))}
            </div>

            <div className="mt-8 rounded-xl border border-slate-800 bg-[#131B29] p-5 text-xs text-slate-400">
              <p className="font-semibold text-slate-200">
                Configured API Endpoints (Environment-Driven)
              </p>
              <div className="mt-2 flex flex-col gap-1 font-mono sm:flex-row sm:gap-6">
                <span>Core API: {env.coreApiUrl}</span>
                <span>Agent API: {env.agentApiUrl}</span>
              </div>
            </div>
          </div>
        </section>
      </main>

      <SiteFooter />
    </div>
  );
}
