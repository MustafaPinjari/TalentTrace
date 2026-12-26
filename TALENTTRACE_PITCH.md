# TALENTTRACE — MASTER PROJECT PITCH

---

## 01. Cover

# TalentTrace

### *From Claimed Skills to Demonstrated Capabilities.*

**Category:** EdTech / HRTech  
**Positioning:** Agentic Placement Intelligence & Verified Competency Platform

> TalentTrace transforms campus recruitment from resume-based screening into evidence-driven competency verification, skill-gap closure, and human-approved placement workflows.

| Attribute | Details |
|---|---|
| **Event** | Quasar 5.0 |
| **Team** | Team Chaos |
| **Team Members** | Mustafa Pinjari · Shriram Mange · Danish Siddiqui · Nikhil Mistari |
| **Primary Stack** | Django REST Framework · FastAPI + LangGraph · Next.js · Flutter · PostgreSQL |

---

## 02. The Problem

Campus hiring runs on a broken signal: **a static, self-reported PDF resume.**

- **Resume-Based Screening:** Recruiters filter thousands of candidates using keyword matching rather than verifiable engineering or domain output.
- **Unvalidated Skill Claims:** Listing "Django", "PostgreSQL", or "System Design" on a resume reveals nothing about actual depth, code quality, or problem-solving ability.
- **Fragmented Student Evidence:** Real proof of capability sits scattered across GitHub repositories, capstone reports, internship letters, and coding submissions with no unified trace.
- **Poor Skill-Gap Visibility:** Students often learn what a job requires only after failing a placement interview, with no structured path linking missing skills to practical proof.
- **Manual, Unauditable Placement Operations:** Training and Placement (T&P) cells juggle spreadsheets, eligibility criteria, and recruiter coordination manually—leaving little audit trail for institutional decisions.
- **Education-to-Industry Disconnect:** Academic transcripts measure course attendance and exam grades, not role-aligned industry readiness.

> **The result:** Capable students with real projects get filtered out by resume heuristics, while recruiters spend expensive engineering hours re-screening unverified applicants.

---

## 03. Why Existing Solutions Are Insufficient

| Solution Category | Primary Focus | Structural Gap Addressed by TalentTrace |
|---|---|---|
| **Professional Networks & Job Portals** | Broad job discovery, self-declared profiles, social endorsements | Rely heavily on unverified self-attested skills and lack campus-specific tenant governance or faculty/TPO oversight. |
| **Competition & Challenge Platforms** | Hackathons, coding contests, employer branding | Measure isolated contest performance rather than unifying multi-source academic projects, repositories, and institutional placement workflows. |
| **Internship Aggregators** | Entry-level job listings and application tracking | Optimize for application volume rather than evidence-backed competency verification or structured institutional skill-gap closure. |
| **Legacy Campus Placement Portals** | Forms, notices, CGPA cutoffs, spreadsheet exports | Act as administrative bulletin boards without evidence verification, AI-assisted skill-gap diagnostics, or tamper-evident decision auditability. |

**What TalentTrace solves differently:** Rather than replacing institutional placement cells or acting as another job board, TalentTrace establishes a **multi-tenant verification and placement intelligence layer** owned by the institution and trusted by recruiters.

---

## 04. Our Solution

TalentTrace shifts campus placement from **claimed keywords** to **inspectable, verifiable proof**—while keeping humans in final control of every hiring decision.

```mermaid
flowchart LR
  A["Claimed Skills"] --> B["Evidence Collection"]
  B --> C["Verification"]
  C --> D["Competency Mapping"]
  D --> E["Skill-Gap Analysis"]
  E --> F["Placement Intelligence"]
```

### Core Value Pillars

1. **Evidence-First Profiles:** Every skill claim links to concrete artifacts—code repositories, projects, certificates, internship records, and practical assessments.
2. **Coordinated Advisory Intelligence:** Specialized LangGraph workflow nodes assist with evidence triage, industry skill-gap mapping, learning recommendations, and candidate fit explanations.
3. **Human-Approved Governance:** AI never auto-approves or auto-rejects students. T&P officers hold exclusive final decision authority, backed by institutional audit logs.
4. **Multi-Tenant Institutional Isolation:** Each university or college operates inside a strict tenant boundary with role-based access control and student consent controls.

---

## 05. Product Experience

> **Implementation Honesty Note:** User authentication, multi-institution memberships, and role-scoped backend APIs are implemented in `services/core-api` (`accounts` and `tenants`). Full end-to-end student, evidence, competency, learning, and placement workflows described below include both **local prototype endpoints/UI** and **proposed product capabilities** scheduled across P0–P6.

### Students
- **Current / Prototype:** Email sign-in, student profile & recruiter-consent toggle, artifact submission with SHA-256 fingerprinting, skill claims, assessment attempt submission, and drive applications.
- **Proposed Full Experience:** Connect GitHub repositories automatically, track real-time verification badges, view role-specific skill gaps, follow personalized learning roadmaps, and monitor placement drive status on web and Flutter mobile.

### T&P Officers and Faculty
- **Current / Prototype:** Institutional read visibility across student rosters and memberships, evidence verify/flag controls, advisory shortlist trigger, and authoritative approve/reject decision endpoint with mandatory rationale.
- **Proposed Full Experience:** Manage multi-round campus drives, configure institutional eligibility rules, inspect cohort readiness heatmaps, and approve or override AI-ranked shortlists in one review queue.

### Recruiters
- **Current / Prototype:** Create campus placement drives and view only explicitly consented, officer-approved candidate dossiers (`is_recruiter_visible=True` and `human_decision="approved"`).
- **Proposed Full Experience:** Publish structured competency rubrics, discover verified talent across partnered campuses, inspect evidence provenance, and track interview-to-offer conversions.

### Institution Administrators
- **Current / Prototype:** Manage institutional memberships and role assignments (`student`, `tp_officer`, `recruiter`, `university_admin`) and inspect the institution's SHA-256 hash-chained audit ledger.
- **Proposed Full Experience:** Govern multi-campus tenant policies, SSO/MFA security settings, consent rules, and compliance audit exports.

---

## 06. Core Workflow

| Stage | Input | Processing | Output |
|---|---|---|---|
| **1. Evidence Submission** | Student project repo URL, project summary, certificate, or internship record | Computes deterministic SHA-256 artifact fingerprint; links artifact to student profile & tenant | Immutable artifact record (`submitted`) linked to claimed skills |
| **2. Skill and Gap Analysis** | Student skill profile + recruiter job/role skill benchmark | LangGraph Industry & Verification nodes normalize requirements and compare against student skills | Matched skills, missing skill gaps, and readiness percentage |
| **3. Competency Verification** | Evidence artifact metadata, signal extraction, and practical check outcomes | Advisory AI signal extraction followed by T&P officer or faculty verification review | Verified skill competency record (`claimed` → `verified`) |
| **4. Learning & Practical Assessment** | Identified missing skills + institutional challenge rubric | Learning Path node suggests targeted milestones; student completes practical verification challenge | Updated competency confidence score and verified attempt record |
| **5. Placement Matching** | Verified student competencies + academic criteria + drive requirements | Placement Operations & Governance nodes compute explainable advisory fit score | Ranked advisory candidate list (`human_decision` remains `pending`) |
| **6. Human Approval** | Advisory shortlist + linked evidence dossier | T&P officer reviews evidence trace, approves or rejects eligibility, and enters rationale | Authoritative eligibility decision + hash-chained audit log entry |

---

## 07. Technical Architecture

TalentTrace uses a **modular monorepo architecture** designed for clear security boundaries, independent service scaling, and zero container-lock-in during local development.

```mermaid
flowchart TB
  Web["apps/web<br/>Next.js 16 · TypeScript · Tailwind CSS<br/>(Scaffolded + Local Prototype UI)"]
  Mobile["apps/mobile<br/>Flutter 3.47 · Riverpod · GoRouter · Dio<br/>(Scaffolded Overview Shell)"]
  Core["services/core-api<br/>Django 6.1 · DRF · drf-spectacular<br/>(Phase 2.1 Implemented + Prototype Domain Apps)"]
  Agent["services/agent-api<br/>FastAPI · LangGraph StateGraph<br/>(6-Node Topology + Heuristic Orchestration)"]
  Runner["services/assessment-runner<br/>Isolated Execution Sandbox<br/>(Documented Contracts Only)"]

  PG[("PostgreSQL 16<br/>(Configured; Live Integration Pending)")]
  Redis[("Redis<br/>(Planned Cache & Checkpoints)")]
  RMQ(["RabbitMQ<br/>(Planned Async Event Bus)"])

  Web -->|Session Auth & REST via Proxy| Core
  Mobile -.->|Dio REST - Planned| Core
  Core -->|Advisory HTTP Calls| Agent
  Core -.->|Signed Job Envelopes - Planned| Runner
  Core --> PG
  Agent -.->|Checkpoints - Planned| Redis
  Core -.->|Domain Events - Planned| RMQ
  RMQ -.->|Async Tasks - Planned| Agent
```

### Component Breakdown (Actual Repository vs. Planned)

| Component | Repository Path | Current Status |
|---|---|---|
| **Web Portal** | `apps/web` | **Scaffolded / Local Prototype:** Next.js App Router, TypeScript, Tailwind CSS. *(Note: local prototype UI added in `WorkspaceApp.tsx` currently has 1 ESLint `react-hooks/set-state-in-effect` error pending cleanup.)* |
| **Mobile App** | `apps/mobile` | **Scaffolded:** **Flutter** (not Expo) with Riverpod, Dio, and GoRouter; static overview screen verified via `flutter analyze` and 1 widget test. |
| **Core API** | `services/core-api` | **Phase 2.1 Implemented & Tested (`accounts`, `tenants`) + Prototype Domain Apps:** Email-first auth, multi-tenancy, DRF permissions, OpenAPI (`drf-spectacular`), plus local domain prototypes (`students`, `evidence`, `competencies`, `assessments`, `placements`, `audit`) passing `16` tests on SQLite test settings. |
| **Agent API** | `services/agent-api` | **Scaffolded + Deterministic Graph Endpoints:** FastAPI + compiled 6-node LangGraph `StateGraph` passing `5` tests using deterministic keyword/rule logic; live LLM calls are **Planned**. |
| **PostgreSQL 16** | Local Host Service | **Implemented, Not Fully Verified:** Configured via env vars in `config/settings.py`; live migration & integration tests on PostgreSQL 16 remain pending host role/DB provisioning. |
| **Assessment Runner** | `services/assessment-runner` | **Documented, Not Implemented:** Threat model and JSON schemas (`assessment-job.schema.json`, `assessment-result.schema.json`) only; zero untrusted code execution exists yet. |
| **Redis & RabbitMQ** | Infrastructure | **Planned:** Env placeholders only; synchronous HTTP is used today. |

### Why Modular Service Boundaries Matter
- **Database Isolation:** Only `services/core-api` holds database credentials; `services/agent-api` and the future `assessment-runner` never write directly to PostgreSQL.
- **Untrusted Code Containment:** Separating `assessment-runner` prevents untrusted student code from reaching institutional data, LLM keys, or internal networks.
- **Replaceable AI Layer:** Isolating LangGraph inside `services/agent-api` lets models, prompts, and evaluations evolve independently of core business governance.

---

## 08. Agentic AI Architecture

> **Maturity Statement:** `services/agent-api` currently implements a **compiled six-node LangGraph `StateGraph` using deterministic structural/heuristic logic** (`5` passing unit/endpoint tests). **Live LLM inference, prompt engineering, repository ingestion tools, and semantic competency scoring are future development (`Planned`).**

```mermaid
flowchart LR
  Start(["Core API Dispatch"]) --> E["Evidence Intelligence"]
  E --> I["Industry Intelligence"]
  I --> C["Competency Verification"]
  C --> L["Learning Path"]
  L --> P["Placement Operations"]
  P --> G["Governance Node"]
  G --> Gate["Human Placement Officer Approval Gate"]
```

### Node Responsibilities

1. **Evidence Intelligence:** Extracts technical signals from artifact metadata, repository summaries, and source URIs.
2. **Industry Intelligence:** Normalizes target job descriptions, required skills, and baseline academic criteria.
3. **Competency Verification:** Cross-checks claimed skills against verified artifacts and assessment outcomes with transparent confidence rationale.
4. **Skill-Gap Analysis & Learning Path:** Identifies missing capabilities against target roles and sequences practical upskilling milestones.
5. **Placement Operations:** Computes explainable advisory fit scores across drive applicants.
6. **Governance Node:** Audits outputs for policy flags and hard-codes `requires_human_approval = True` and `final_decision_authority = "human_placement_officer"`.

### Architectural Guarantees
- **Single Shared Typed State:** All six nodes operate over `AgentOrchestrationState` (`TypedDict`) inside one orchestrated graph—not six disconnected LLM apps.
- **Structured, Traceable Outputs:** Pydantic schemas enforce structured JSON outputs citing concrete skills and evidence rather than free-form chat text.
- **Human-in-the-Loop Enforcement:** Advisory scores never mutate `human_decision` in `DriveApplication`; only an authenticated `tp_officer` or `university_admin` can approve or reject eligibility.

---

## 09. Security and Trust

TalentTrace treats institutional trust, privacy, and human accountability as foundational architecture—not post-hackathon add-ons.

### Implemented & Tested Controls (Phase 2.1 Baseline)
- **Multi-Tenant Architecture:** Institutions (`tenants.Institution`) isolate all memberships and downstream domain records via `TenantScopedModel` and `TenantScopedQuerySet`.
- **Server-Side Membership Verification:** `resolve_verified_membership()` never trusts client-supplied tenant IDs as authorization claims; URL or header selectors are verified against active `InstitutionMembership` records in the database.
- **Role-Based Access Control (RBAC):** Reusable DRF permission classes (`IsActiveTenantMember`, `IsUniversityAdmin`, `IsTPOfficerOrUniversityAdmin`, `IsStudentSelfOrInstitutionStaff`, `IsScopedRecruiterOrInstitutionStaff`, `DenyCrossTenantAccess`) enforce both role rights and object-level `institution_id` equality.
- **Student Consent & Scoped Recruiter Access:** Recruiters see only dossiers where the student explicitly opted in (`is_recruiter_visible=True`) and, for drives, where a T&P officer approved eligibility.
- **Evidence Provenance & Invitation Hashing:** Submitted evidence stores a deterministic `sha256_fingerprint`, and pending `InstitutionInvitation` tokens are stored exclusively as SHA-256 `token_hash` digests with expiration timestamps.
- **Prototype Audit Hash-Chaining:** `audit.AuditEvent` computes SHA-256 `prev_event_hash → event_hash` chains with `verify_chain()` detection against retrospective row tampering.

### Pending Production Security Controls (`Planned`)
The current repository is a **local development baseline**, not production-hardened. Pending controls include:
- Stateless **JWT / token authentication** with rotation and revocation (currently Django `SessionAuthentication` only).
- **Multi-Factor Authentication (MFA)** and institutional **SSO (OIDC / SAML)**.
- **API rate limiting / throttling** and brute-force lockout.
- **Production TLS, HSTS, and secure cookie / CSRF hardening** (`DEBUG=False`).
- **PostgreSQL Row-Level Security (RLS)** at the database engine layer.
- **Service-to-service authentication** (`core-api` ↔ `agent-api`) and **isolated sandbox execution** (`assessment-runner`).

---

## 10. Competitive Differentiation

*Comparison reflects category-level positioning using qualified statements; no unsupported competitor metrics are claimed.*

| Dimension | LinkedIn | Unstop | Internshala | Legacy Campus Placement Systems | **TalentTrace (Proposed / In Build)** |
|---|---|---|---|---|---|
| **Evidence-Backed Competency** | Self-declared skills; optional links | Contest/hackathon submissions | Resume & basic assessments | Static resume uploads | **Artifact-to-skill trace** linking repos, projects, certs & checks |
| **Skill Verification** | Peer endorsements / limited quizzes | Competition leaderboards | Platform-specific tests | None or manual faculty review | **Multi-signal verification** combining AI triage, practical checks & officer sign-off |
| **Skill-Gap Intelligence** | Generic job match hints | Role-contest suggestions | Course upsell prompts | Not typically included | **Role-aligned gap matrix** connected directly to campus drives & learning paths |
| **Institutional Governance** | Consumer-centric, non-tenant | Event/campus outreach | Marketplace-centric | Single-college admin tool | **Multi-tenant RBAC**, consent controls & hash-chained audit ledger |
| **Placement Workflow** | Direct recruiter apply | Hiring challenges | Internship/fresher portal | Manual cutoffs & spreadsheets | **End-to-end campus workflow** with mandatory human officer approval gate |

---

## 11. Business Model

TalentTrace follows a **B2B2C institutional SaaS and hiring-network model** where institutions govern student readiness and recruiters pay for high-signal, verified candidate discovery.

> **Disclaimer:** All pricing tiers below are **proposed pricing hypotheses in INR** for validation—not actual revenue or contracted rates.

### Proposed Revenue Streams (Hypotheses)

| Stream | Target Buyer | Proposed Pricing Hypothesis (INR) | Value Proposition |
|---|---|---|---|
| **1. Institutional SaaS Subscription** | Universities & Engineering Colleges | **₹1,50,000 – ₹4,00,000 / campus / year** *(tiered by graduating cohort size)* | Multi-tenant placement workspace, evidence verification workflows, cohort gap analytics, and audit ledger |
| **2. Recruiter Access Plans** | Campus-hiring companies & GCCs | **₹25,000 – ₹1,00,000 / recruiter seat / year** *(or per-drive pass)* | Search consented, verified competency dossiers and pre-screened campus cohorts |
| **3. Practical Assessment Add-On** | Institutions & Recruiters | **₹150 – ₹400 / assessed candidate** *(usage-based)* | Sandboxed hands-on skill verification runs once `assessment-runner` launches |
| **4. Enterprise ERP / LMS Integrations** | Large university groups | **Custom annual implementation fee** | Syncing academic records, SSO/SAML, and placement reporting exports |
| **5. Premium Institutional Analytics** | University leadership / accreditation cells | **Bundled in Enterprise tier** | Department-level skill-gap benchmarks and NAAC/NBA outcome evidence reports |

**Distribution Flywheel:** Institutions onboard entire cohorts (zero per-student acquisition cost) → verified student dossiers attract campus recruiters → recruiter skill benchmarks inform campus learning paths.

---

## 12. Market Opportunity

### Target Ecosystem Stakeholders
- **Universities & Autonomous Colleges:** Academic institutions seeking higher placement conversion and accreditation-ready skill outcomes.
- **Training & Placement (T&P) Departments:** Placement officers coordinating multi-company drives across hundreds or thousands of final-year students.
- **Campus Recruiters:** Technology firms, startups, and enterprises hiring graduates and interns who face high screening noise.
- **Students:** Undergraduate and postgraduate learners needing verifiable proof beyond marksheets.

### Bottom-Up Market-Sizing Methodology *(Transparent Hypothesis Framework)*

Rather than citing unverified third-party TAM/SAM/SOM headline figures, TalentTrace uses an auditable bottom-up formula ready for primary validation:

- **TAM (India Higher-Education Placement Market):**  
  `Total degree-granting & technical institutions with placement cells × Proposed average annual institutional SaaS ACV` + `Active campus-hiring employers × Proposed annual recruiter plan`.
- **SAM (Digitally Active Engineering, Management & Tech Campuses):**  
  Subset of accredited technical/STEM institutions running structured annual placement drives with 200+ graduating students per cohort.
- **SOM (Initial 12–24 Month Go-To-Market Beachhead):**  
  `Target pilot campuses (e.g., 15–30 regional engineering colleges)` × `Proposed ₹2,00,000/year pilot ACV` = **₹30 Lakh – ₹60 Lakh** illustrative initial ARR target, paired with 10–20 partner campus recruiters.

---

## 13. Feasibility and Scalability

| Dimension | Current Foundation (`Observed`) | Future Scalability Path (`Planned`) |
|---|---|---|
| **Technical Feasibility** | Core identity, multi-tenancy, RBAC, and domain prototypes run natively on Django 6.1, FastAPI/LangGraph, Next.js 16, and Flutter 3.47 with `21` total backend tests passing (`16` Core API + `5` Agent API). | Complete live PostgreSQL 16 verification, swap heuristic LangGraph nodes for structured LLM + GitHub tools, and add Redis caching + RabbitMQ async queues. |
| **Multi-Tenant Scalability** | Shared-database, `institution_id`-scoped schema with composite DB indexes (`idx_membership_user_active`, `idx_membership_inst_role`, `idx_audit_inst_created`). | Add PostgreSQL Row-Level Security (RLS), read replicas, and per-tenant rate quotas. |
| **Operational Feasibility** | Zero Docker/Kubernetes required for local setup; single-command `.bat` launchers and `seed_demo` enable instant campus demos. | Managed reverse proxy, stateless Gunicorn/Uvicorn workers, and isolated sandbox nodes for `assessment-runner`. |
| **Economic Feasibility** | Deterministic pre-filtering and heuristic checks minimize unnecessary LLM calls; LLM reasoning runs only on targeted verification/gap events. | Tiered caching (Redis) and small/fast models for signal extraction keep per-student AI compute costs predictable. |

---

## 14. Implementation Progress

### Actual Repository Verification Snapshot

| Component / Feature | Status | Verified Evidence in Repository | Remaining Gaps |
|---|---|---|---|
| **Custom Email-First User & Auth API** | `IMPLEMENTED_AND_TESTED` | `services/core-api/accounts/` (`User`, `UserManager`, `/login/`, `/logout/`, `/me/`, `/csrf/`) | `5` tests PASS (SQLite); JWT, MFA & SSO `PLANNED` |
| **Multi-Tenant Institutions, Memberships & RBAC** | `IMPLEMENTED_AND_TESTED` | `services/core-api/tenants/` (`Institution`, `InstitutionMembership`, `InstitutionInvitation`, `scoping.py`, `permissions.py`) | `9` tests PASS (SQLite); PostgreSQL RLS `PLANNED` |
| **Domain Workflow & Audit Ledger Prototypes** | `IMPLEMENTED_AND_TESTED` | `students`, `evidence`, `competencies`, `assessments`, `placements`, `audit` models/APIs + `seed_demo` | `2` integration/tamper tests PASS (SQLite); comprehensive per-app unit suites `PLANNED` |
| **PostgreSQL 16 Configuration** | `IMPLEMENTED_NOT_FULLY_VERIFIED` | Configured via env vars in `config/settings.py`; `manage.py check` PASS | Host `talenttrace` role/DB provisioning & live PostgreSQL test run pending |
| **Agent API (`FastAPI + LangGraph`)** | `SCAFFOLDED` | 6-node `StateGraph` + `/health`, `/orchestration/graph`, `/analyze-evidence`, `/skill-gap`, `/advisory-shortlist` (`5` tests PASS) | Deterministic rule/keyword logic only; live LLM prompts, tools & semantic scoring `PLANNED` |
| **Web Portal (`apps/web`, Next.js)** | `SCAFFOLDED` | Interactive prototype (`LoginScreen.tsx`, `WorkspaceApp.tsx`) + proxy rewrites | `1` ESLint `set-state-in-effect` error in `WorkspaceApp.tsx`; production build & E2E tests pending |
| **Mobile Companion (`apps/mobile`, Flutter)** | `SCAFFOLDED` | Flutter (`Riverpod`, `Dio`, `GoRouter`) shell + overview screen (`flutter analyze` & `1` widget test PASS at repo init) | Not Expo; auth & domain mobile screens `PLANNED` |
| **Assessment Runner & Contracts** | `DOCUMENTED_NOT_IMPLEMENTED` | `services/assessment-runner/` threat model + JSON schemas; `packages/contracts/` README | Zero sandbox execution code implemented |
| **Redis, RabbitMQ & Production Security** | `PLANNED` | `.env.example` placeholders only | Not integrated |

---

## 15. Roadmap

| Phase | Milestone | Key Dependencies | Measurable Completion Criteria |
|---|---|---|---|
| **P0: PostgreSQL Integration & Infrastructure** | Provision PostgreSQL 16 role/DB, validate full migrations, fix web ESLint hook warning, establish CI | Local PostgreSQL 16 (`5433`/`5432`) | `manage.py migrate` & all `16+` tests pass on PostgreSQL 16; `npm run lint && npm run build` pass |
| **P1: Student Management** | Harden `StudentProfile` APIs, academic cohort import, consent audit events, student web & Flutter screens | P0 | Full student onboarding CRUD + negative consent/isolation tests passing |
| **P2: Evidence Management** | GitHub metadata/commit ingestion, certificate upload validation, SHA-256 provenance verification | P1 | End-to-end evidence submission, officer verification, and regression test suite |
| **P3: Competency Verification** | Standardized skill taxonomy, rubric-backed verification states, Flutter & Web competency views | P2 | Verified skill profile API + multi-evidence confidence scoring tests |
| **P4: Agentic Intelligence** | Connect live LLM provider + structured LangGraph prompts/tools in `services/agent-api` | P2, P3, LLM API key | Deterministic mocked-LLM tests + schema-validated AI outputs with human-approval lock |
| **P5: Skill-Gap Analysis & Personalized Learning** | Live role-benchmark normalization, gap matrix persistence, milestone tracking | P3, P4 | Students generate & complete learning paths tied to new evidence submissions |
| **P6: Placement Management** | Full drive lifecycle, recruiter dossier portal, isolated `assessment-runner` MVP, JWT/MFA/RLS hardening | P3, P4, P5 | Pilot campus drive executed end-to-end with verified audit chain & security checklist |

---

## 16. Expected Impact

> **Note:** The targets below are **validation hypotheses** to be measured during campus pilots, not claimed historical results.

- **For Students:**
  - Replace resume guesswork with a portable, evidence-backed competency portfolio.
  - *Target Hypothesis:* Reduce unaddressed skill gaps before placement season through early role-aligned roadmaps.
- **For Institutions & T&P Cells:**
  - Cut manual eligibility spreadsheet overhead while keeping 100% human sign-off authority and auditability.
  - *Target Hypothesis:* Faster shortlist preparation with clear, defensible eligibility records.
- **For Recruiters:**
  - Review pre-verified project proof and practical assessment signals before interviews.
  - *Target Hypothesis:* Higher signal-to-noise ratio in campus shortlists and stronger early-round conversion.
- **For Education-to-Employment Alignment:**
  - Create a feedback loop showing colleges exactly which skills local employers require vs. what graduating cohorts can demonstrate.

---

## 17. Risks and Mitigation

| Risk | Potential Failure Mode | Mitigation Strategy |
|---|---|---|
| **AI Bias** | Ranking models unfairly penalize non-traditional backgrounds or formatting | Governance node checks outputs; AI is strictly advisory; human officers can override any ranking with logged reasons |
| **Evidence Authenticity** | Students submit forked repos or unoriginal project claims | Cross-check authorship metadata, link practical verification challenges (`assessments`), and require faculty/officer sign-off |
| **LLM Hallucinations** | Agent fabricates skills not supported by submitted proof | Strict Pydantic structured outputs requiring explicit citation to `EvidenceArtifact` IDs; deterministic checks as baseline |
| **Data Privacy & Consent** | Student profiles exposed to unauthorized recruiters | Default `is_recruiter_visible=False`; recruiters see only consented + officer-approved candidates; PII minimized in AI payloads |
| **Security & Cross-Tenant Leaks** | Client spoofs `tenant_id` or accesses another college's records | Server-side `resolve_verified_membership()`, object-level `institution_id` checks, plus planned PostgreSQL RLS & JWT/MFA |
| **Integration Complexity** | Tight coupling between web, Django, LangGraph, and sandbox runner | Clean REST/OpenAPI contracts, separate Python `.venv`s, and stateless `agent-api` design |
| **Institutional Adoption Barriers** | T&P cells hesitant to replace existing spreadsheets | Zero-disruption pilot onboarding (`seed_demo`), CSV cohort import (planned), and human-first workflow design |
| **Infrastructure & LLM Cost** | Unbounded LLM token spend across large student cohorts | Cache normalized job benchmarks, run heuristic pre-checks before LLM calls, and use fast/tier-appropriate models |

---

## 18. Closing Pitch

> **"TalentTrace is not another placement portal. It is an evidence infrastructure for demonstrating what talent can actually do."**

Campus talent deserves to be judged by **what it has built and proven**, not by how well a PDF is formatted. Recruiters deserve **verifiable capability signals**, and institutions deserve **governed, auditable automation** where humans always hold the final decision.

### Call to Action
- **Universities & T&P Cells:** Partner with Team Chaos for a single-cohort pilot to map cohort readiness and verify placement workflows.
- **Recruiters:** Define one campus hiring role rubric and evaluate evidence-backed student dossiers alongside traditional resumes.
- **Collaborators & Mentors:** Help us take TalentTrace from our verified multi-tenant foundation to live PostgreSQL deployment, LLM-grounded verification, and sandboxed practical assessments.

---
---

# APPENDIX A — 7-MINUTE PITCH SCRIPT

**Recommended 4-Person Team Split (Team Chaos):**
- **Mustafa Pinjari:** Introduction, Problem & Architecture (`0:00–0:45` and `3:00–4:15`)
- **Shriram Mange:** Solution & Core Workflow (`0:45–3:00`)
- **Danish Siddiqui:** Feasibility, Security & Demo Walkthrough (`4:15–5:00`)
- **Nikhil Mistari:** Business Model, Impact & Closing (`5:00–7:00`)

| Segment | Speaker | Time |
|---|---|---:|
| Introduction and Problem | Mustafa Pinjari | 45s |
| Solution | Shriram Mange | 60s |
| Workflow | Shriram Mange | 75s |
| Architecture | Mustafa Pinjari | 75s |
| Feasibility and Security | Danish Siddiqui | 45s |
| Business Model and Impact | Nikhil Mistari | 60s |
| Closing | Nikhil Mistari | 60s |
| **Total** | **Team Chaos** | **7m 00s** |

---

### 1. Introduction and Problem (0:00 – 0:45 · 45 seconds — Mustafa)

> "Good morning judges. We are Team Chaos presenting **TalentTrace**—from claimed skills to demonstrated capabilities.  
> Every placement season, thousands of capable students are filtered out because campus hiring still runs on a single broken artifact: a self-reported PDF resume. A student writes 'Django' or 'PostgreSQL' on a resume, and recruiters have no reliable way to know whether they built a production-style system or copied a tutorial. Meanwhile, students get no clear visibility into their skill gaps until after an interview rejection, and Training & Placement cells manage eligibility manually in spreadsheets with zero audit trail.  
> TalentTrace replaces resume guesswork with an evidence-driven competency and placement intelligence platform."

### 2. Solution (0:45 – 1:45 · 60 seconds — Shriram)

> "Our core proposition is simple: **turn fragmented student work into verified capability traces, while keeping humans in charge of hiring decisions.**  
> Instead of trusting unverified bullet points, TalentTrace connects four stakeholders—students, T&P officers, recruiters, and university administrators—on one shared, multi-tenant platform.  
> Students connect repositories, projects, internships, and certificates. Our platform maps that evidence to structured competencies, compares them against real industry role benchmarks to surface skill gaps, and generates targeted learning and practical assessment paths.  
> Crucially, unlike black-box AI screening tools, TalentTrace never lets an AI reject or place a student automatically. AI is strictly advisory—final eligibility decisions always belong to human placement officers."

### 3. Workflow (1:45 – 3:00 · 75 seconds — Shriram)

> "Let's walk through the six-stage TalentTrace lifecycle.  
> First, **Evidence Submission**: a student submits a repository or project artifact, and our backend records a deterministic SHA-256 fingerprint linked to claimed skills.  
> Second, **Skill and Gap Analysis**: our orchestration service compares the student's current competencies against an open placement drive's skill rubric, calculating readiness and missing skills.  
> Third, **Competency Verification**: evidence signals and faculty or T&P officer review promote claimed skills to verified status.  
> Fourth, **Learning and Practical Assessment**: for any remaining gaps, the student gets actionable milestones and practical challenges—designed to run in an isolated execution environment as that service comes online.  
> Fifth, **Placement Matching**: our placement node produces an explainable advisory score for each applicant—leaving the final decision strictly `pending`.  
> Sixth, **Human Approval**: a T&P officer reviews the linked evidence trace, approves or rejects eligibility with a mandatory rationale, and only then can consented recruiters see the approved candidate—with every action recorded in a hash-chained audit ledger."

### 4. Architecture (3:00 – 4:15 · 75 seconds — Mustafa)

> "Let's be completely transparent about our engineering architecture and what is built today versus planned next.  
> TalentTrace is a modular monorepo with strict service boundaries: a Next.js web portal, a Flutter mobile companion, a Django REST Framework Core API as the single PostgreSQL system of record, a FastAPI + LangGraph Agent API, and a documented specification for a future isolated assessment runner.  
> Today, our **Phase 2.1 identity and multi-tenancy foundation** is implemented and tested: custom email-first authentication, institution and membership management, server-side tenant resolution, seven reusable DRF permission classes, and prototype domain apps with 16 passing Core API tests on SQLite test settings—while live PostgreSQL 16 integration is configured and ready for local role provisioning.  
> On the AI side, our six-node LangGraph `StateGraph` is compiled and tested with 5 passing tests using deterministic signal and governance logic—including the hard guardrail enforcing `requires_human_approval = True`. Live LLM calls, Redis, RabbitMQ, and sandboxed code execution are explicitly mapped on our P0–P6 roadmap."

### 5. Feasibility and Security (4:15 – 5:00 · 45 seconds — Danish)

> "In multi-tenant campus software, trust is everything. You cannot trust a `tenant_id` sent by a browser. In TalentTrace, `resolve_verified_membership()` verifies every request server-side against active database memberships and enforces object-level `institution_id` checks, rejecting cross-tenant access with `403 Forbidden`.  
> Recruiters only see profiles where the student explicitly opted in (`is_recruiter_visible=True`) and an officer approved the application. Invitation tokens are stored as SHA-256 hashes, and our audit prototype uses SHA-256 hash chaining (`prev_event_hash` to `event_hash`) to detect retrospective tampering.  
> Before production deployment, we have clearly scoped our next security milestones: JWT rotation, MFA/SSO, rate limiting, TLS hardening, and PostgreSQL Row-Level Security."

### 6. Business Model and Impact (5:00 – 6:00 · 60 seconds — Nikhil)

> "TalentTrace operates a B2B2C institutional SaaS and hiring-network model.  
> Our primary customers are universities and autonomous colleges, with a proposed subscription hypothesis of ₹1.5 to ₹4 lakh per campus per year based on cohort size—giving institutions a full multi-tenant placement and audit platform while onboarding students at zero per-student acquisition cost.  
> As campuses verify cohorts, recruiters pay for high-signal access plans—proposed at ₹25,000 to ₹1 lakh per year—plus usage-based practical assessment services once our sandbox runner launches.  
> Bottom-up, starting with a 15-to-30 college regional beachhead gives us a clear path to validate placement conversion, officer time savings, and recruiter shortlist quality."

### 7. Closing (6:00 – 7:00 · 60 seconds — Nikhil)

> "To close: we aren't building another resume upload portal or another coding contest leaderboard.  
> We built a real, modular foundation—multi-tenant governance, server-side RBAC, human-approved placement gating, and an orchestrated LangGraph topology—designed from day one for institutional trust.  
> Over P0 through P6, we are taking this baseline from PostgreSQL live verification to LLM-grounded evidence analysis and isolated practical assessments.  
> **TalentTrace is not another placement portal. It is an evidence infrastructure for demonstrating what talent can actually do.**  
> We invite institutions, recruiters, and mentors to partner with us on our first campus pilot. Thank you—we're ready for your questions."

---
---

# APPENDIX B — JUDGES' QUESTION PREPARATION (25 Q&As)

### Architecture & Tech Stack
1. **Q: Why separate Django (`core-api`) and FastAPI (`agent-api`) instead of putting everything in one backend?**  
   **A:** Django DRF excels at relational system-of-record persistence, auth, migrations, and RBAC, while FastAPI + LangGraph isolates AI orchestration, state graphs, and future async LLM calls. Only Django holds database credentials, preventing AI code from directly mutating core records.

2. **Q: Why did you choose Flutter for mobile instead of React Native or Expo?**  
   **A:** Our mobile app (`apps/mobile`) is scaffolded in **Flutter** (with Riverpod, GoRouter, and Dio) to provide a single compiled codebase for Android/iOS with strong typing and clean API client abstraction. It is currently a scaffolded overview shell ready for P1–P6 screens.

3. **Q: Why are Redis and RabbitMQ in the architecture if they aren't running yet?**  
   **A:** Synchronous HTTP keeps the current baseline simple and testable. Redis (for LangGraph checkpoints and caching) and RabbitMQ (for long-running evidence ingestion and assessment callbacks) are intentionally deferred until async workload volume justifies them.

4. **Q: What is the current status of the web frontend (`apps/web`)?**  
   **A:** `apps/web` is built with Next.js 16, TypeScript, and Tailwind CSS. It includes an interactive local workspace prototype (`LoginScreen` + `WorkspaceApp`) proxying to Django/FastAPI, though `WorkspaceApp.tsx` currently has 1 ESLint hook error queued for P0 cleanup.

### Database & Multi-Tenancy
5. **Q: Why haven't you run migrations on PostgreSQL 16 yet, and how were tests executed?**  
   **A:** PostgreSQL 16 is configured in `config/settings.py` via environment variables and `manage.py check` passes, but the local `talenttrace` role/database has not been provisioned on the host instance yet. All `16` Django tests ran against an explicit SQLite test configuration (`config/settings_test.py`), so live PostgreSQL verification is P0.

6. **Q: How does your multi-tenant isolation work if multiple colleges share one database?**  
   **A:** Every tenant-owned model inherits `TenantScopedModel` with an `institution` foreign key (`institution_id` UUID). Querysets and DRF permissions filter strictly by the server-verified `InstitutionMembership`, and composite indexes support tenant-scoped queries.

7. **Q: Can one user belong to more than one institution—for example, a recruiter hiring across five universities?**  
   **A:** Yes. `InstitutionMembership` models a many-to-many link between `User` and `Institution` with a unique `(institution, user)` constraint, allowing one user to hold different `MembershipRole` values and active/inactive statuses across multiple institutions.

8. **Q: What stops a malicious client from sending another college's `tenant_id` in a header or JSON body?**  
   **A:** `resolve_verified_membership()` treats URL kwargs and `X-Institution-Id` strictly as lookup selectors verified against active database memberships for `request.user`. Mismatched or unauthorized selectors—and mismatched `tenant_id`/`institution_id` keys in request bodies—are rejected with `403 Forbidden`.

### Authentication & Security
9. **Q: What authentication mechanism is implemented today, and what is missing for production?**  
   **A:** Today we use Django `SessionAuthentication` with email-first login (`USERNAME_FIELD = "email"`), lowercase normalization, `set_password()` hashing, CSRF protection, and `is_active` enforcement. JWT rotation, MFA, institutional SSO, rate limiting, TLS/CSRF production settings, and PostgreSQL RLS are planned.

10. **Q: How do you protect pending institution invitations?**  
    **A:** `InstitutionInvitation.issue()` generates a random URL-safe token (`secrets.token_urlsafe(32)`) and stores only its SHA-256 `token_hash` with an `expires_at` timestamp. `accept()` verifies active institution status, non-expiry, and matching email atomically.

11. **Q: Does SHA-256 hashing mean your audit ledger is blockchain-based or tamper-proof?**  
    **A:** No—we avoid overclaiming. Invitation `token_hash` simply protects tokens at rest. Our `audit.AuditEvent` prototype implements a linear SHA-256 hash chain (`prev_event_hash → event_hash`) inside the database to detect row modifications via `verify_chain()`, not a distributed blockchain. Full append-only DB permissions and exportable compliance infrastructure remain planned.

12. **Q: How do you prevent students from running malicious code in practical assessments?**  
    **A:** We have deliberately **not** implemented arbitrary code execution yet. `services/assessment-runner` currently contains only a threat model and strict JSON schemas (`network_enabled: false`, CPU/memory/PID/timeout caps) so security boundaries are enforced before execution code is written.

### AI & Competency Verification
13. **Q: Are your six AI agents actually running LLM calls right now?**  
    **A:** No—and we state that upfront. `services/agent-api` compiles a six-node LangGraph `StateGraph` (`5` tests passing) using deterministic keyword/rule logic today. Live LLM integration, prompt engineering, and GitHub ingestion tools are P4 milestones.

14. **Q: Why use LangGraph instead of six separate AI microservices?**  
    **A:** Using six specialized nodes inside one `StateGraph` lets all stages share one typed `AgentOrchestrationState`, preserves deterministic routing to the final `governance` node, and avoids six separate deployment and latency hops.

15. **Q: How do you prevent LLM hallucinations from inflating a student's verified skills?**  
    **A:** AI never directly marks a skill as `verified` or a student as `approved`. AI nodes only extract advisory signals and citations; promotion to `verified` requires officer review or passing a practical assessment, and placement eligibility requires human sign-off.

16. **Q: How do you handle evidence authenticity—what if a student submits someone else's GitHub repository?**  
    **A:** A URL alone is never sufficient for verification. Our workflow combines SHA-256 artifact fingerprinting, planned GitHub commit/author analysis, targeted practical assessments to prove hands-on ability, and human faculty/T&P officer review.

17. **Q: What if an AI ranking exhibits bias against a student?**  
    **A:** Our `governance` node flags low-evidence reviews and locks `requires_human_approval = True`. Placement officers see the full underlying evidence and rationale and can override any AI advisory score with a logged `decision_reason`.

### Business, Market & Scalability
18. **Q: Why would a college pay for TalentTrace when legacy ERP portals already exist?**  
    **A:** Legacy portals track forms and CGPA cutoffs; they don't verify skills, diagnose gaps, or give students a structured path to become hireable. TalentTrace directly supports placement readiness and provides accreditation-friendly evidence of student outcomes.

19. **Q: How do you solve the two-sided marketplace cold-start problem between colleges and recruiters?**  
    **A:** Single-sided institutional value comes first: a college gets immediate utility for internal competency tracking and placement coordination even before external recruiters log in. Once a cohort's verified dossiers exist, recruiters join to reduce screening noise.

20. **Q: Why didn't you cite a ₹10,000 crore TAM headline in the pitch?**  
    **A:** Rather than quoting unverified analyst numbers, we provide a transparent bottom-up sizing formula anchored on actual Indian college counts, proposed annual SaaS ACV (`₹1.5L–₹4L/campus`), and a realistic 15–30 college pilot beachhead.

21. **Q: How will you control LLM API costs as student volume scales?**  
    **A:** We normalize job benchmarks once per drive, use deterministic rules and caching before invoking LLMs, run heavy analysis asynchronously (via RabbitMQ in future phases), and route simple extraction tasks to smaller, lower-cost models.

22. **Q: What happens if `agent-api` goes down during a campus placement drive?**  
    **A:** `core-api` degrades gracefully: students can still submit evidence, officers can still review dossiers and approve placements, and deterministic local fallbacks prevent placement operations from blocking on AI availability.

### Implementation Maturity & Next Steps
23. **Q: What single milestone is your highest priority right after Quasar 5.0?**  
    **A:** **P0:** Provision the local PostgreSQL 16 `talenttrace` role and run full migrations and integration tests against PostgreSQL, followed by fixing the React hook ESLint error in `WorkspaceApp.tsx`.

24. **Q: How many automated tests actually pass today, and what do they cover?**  
    **A:** `16` tests pass in `services/core-api` (on SQLite test settings) covering email auth, multi-institution memberships, invitations, RBAC permissions, cross-tenant denial, end-to-end placement approval gating, and audit hash-chain tamper detection, plus `5` tests in `services/agent-api` covering FastAPI endpoints and LangGraph governance invariants.

25. **Q: In one sentence, why should judges back TalentTrace?**  
    **A:** Because we combine a real, tested multi-tenant engineering foundation with an honest, human-governed architecture that turns unverified resumes into demonstrable talent proof.
