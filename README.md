<p align="center">
  <img src="./assets/branding/talenttrace-banner.svg" alt="TalentTrace — From Claimed Skills to Demonstrated Capabilities" width="100%" />
</p>

# TalentTrace

> **From Claimed Skills to Demonstrated Capabilities.**  
> **Agentic Placement Intelligence & Verified Competency Platform** — Built by **Team Chaos** for **Quasar 5.0 (PS03)**.

---

## 1. Project Introduction

**TalentTrace** is a multi-tenant campus placement intelligence and competency verification platform. Rather than trusting unverified, self-declared resumes, TalentTrace is designed to connect student project evidence, AI-assisted skill extraction, industry skill-gap analysis, personalized learning paths, practical competency assessments, recruiter collaboration, human-approved placement decisions, and tamper-evident audit records in one governed monorepo.

> **Authoritative Implementation Status:** See [`docs/IMPLEMENTATION_STATUS.md`](./docs/IMPLEMENTATION_STATUS.md).  
> Currently, **Phase 2.1 (Database and Identity Foundation)** is `IMPLEMENTED_AND_TESTED` in `services/core-api` (`accounts` and `tenants` tested with 14 passing tests on SQLite test settings; local PostgreSQL 16 integration is `IMPLEMENTED_NOT_FULLY_VERIFIED` pending host role/DB creation). All other domain modules, frontends, and `services/agent-api` are `SCAFFOLDED`, `DOCUMENTED_NOT_IMPLEMENTED`, or `PLANNED`.

---

## 2. Problem Statement

**Hackathon:** Quasar 5.0  
**Problem Statement:** **PS03 – Agentic Placement Intelligence Platform**

Campus placement ecosystems suffer from three structural gaps:
1. **Unverified Skill Claims:** Static resumes list keywords without traceable proof of hands-on engineering or domain competence.
2. **Opaque Skill Gaps:** Students rarely receive structured, role-aligned feedback explaining what capabilities they are missing before placement drives begin.
3. **Manual & Unauditable Workflows:** Placement cells coordinate eligibility, recruiter criteria, and student readiness manually—or risk opaque automation that lacks human accountability and institutional auditability.

---

## 3. Proposed Solution

TalentTrace bridges claimed skills and demonstrated capabilities through a governed, multi-service architecture:
- **Multi-Tenant Identity & RBAC Foundation (`IMPLEMENTED_AND_TESTED`):** Email-first `accounts.User` model, session login/logout/profile APIs, multi-institution `Institution` / `InstitutionMembership` / `InstitutionInvitation` models, server-side tenant resolution, and reusable DRF permissions.
- **Evidence-Backed Competency Profiles (`SCAFFOLDED` / `PLANNED`):** Students attach repositories, projects, internships, and certificates to verifiable skill records.
- **Coordinated Agentic Intelligence (`SCAFFOLDED`):** `services/agent-api` compiles a single FastAPI + LangGraph `StateGraph` with six placeholder nodes; LLM reasoning and `core-api` integration are `PLANNED`.
- **Human-in-the-Loop Placement Authority (`SCAFFOLDED` / `PLANNED`):** `services/agent-api` enforces `requires_human_approval = True` and `final_decision_authority = "human_placement_officer"` in graph state; placement workflows in `placements` are `PLANNED`.
- **Tamper-Evident Institutional Governance (`SCAFFOLDED` / `PLANNED`):** `audit` app is scaffolded (empty models); append-only cryptographic audit ledger is `PLANNED`.

![Complete Student-to-Placement Workflow](./assets/diagrams/student-to-placement-workflow.svg)

---

## 4. Target Users

| User Group | Primary Responsibilities & Value |
|---|---|
| **Students** (`student`) | Access own records (`IMPLEMENTED_AND_TESTED` for memberships); submit evidence, view skill gaps, follow learning paths, and complete assessments (`PLANNED`). |
| **Placement Officers & Faculty** (`tp_officer`) | Institutional read visibility (`IMPLEMENTED_AND_TESTED` for memberships/directory); review verified traces and issue authoritative human eligibility approvals (`PLANNED`). |
| **Recruiters** (`recruiter`) | Explicitly scoped read access (`IMPLEMENTED_AND_TESTED` for `is_recruiter_visible` directory); publish job benchmarks and review consented dossiers (`PLANNED`). |
| **Institution Administrators** (`university_admin`) | Manage institutional memberships within verified tenant (`IMPLEMENTED_AND_TESTED`); govern policies and inspect audit logs (`PLANNED`). |

---

## 5. Major Features

| Capability | Status | Location |
|---|---|---|
| Custom Email-First User, Session Auth & Profile API | `IMPLEMENTED_AND_TESTED` | [`services/core-api/accounts`](./services/core-api/accounts) |
| Multi-Tenant Institutions, Memberships, Scoping & RBAC | `IMPLEMENTED_AND_TESTED` | [`services/core-api/tenants`](./services/core-api/tenants) |
| PostgreSQL 16 Environment Configuration | `IMPLEMENTED_NOT_FULLY_VERIFIED` | [`services/core-api/config/settings.py`](./services/core-api/config/settings.py) |
| Web Portal Landing Page & Typed Health Client | `SCAFFOLDED` | [`apps/web`](./apps/web) |
| Mobile Companion Shell (Flutter, Riverpod, Dio, GoRouter) | `SCAFFOLDED` | [`apps/mobile`](./apps/mobile) |
| FastAPI + 6-Node LangGraph Topology Scaffold | `SCAFFOLDED` | [`services/agent-api`](./services/agent-api) |
| Student, Evidence, Competency, Placement, Assessment, Audit Django Apps | `SCAFFOLDED` | [`services/core-api`](./services/core-api) |
| Practical Assessment Sandbox Runner Contracts | `DOCUMENTED_NOT_IMPLEMENTED` | [`services/assessment-runner`](./services/assessment-runner) |
| Shared API / Event Contracts | `DOCUMENTED_NOT_IMPLEMENTED` | [`packages/contracts`](./packages/contracts) |
| Redis, RabbitMQ & Production Security Hardening (JWT, MFA, RLS) | `PLANNED` | [`docs/security/security-overview.md`](./docs/security/security-overview.md) |

---

## 6. Complete Architecture

TalentTrace separates presentation clients (`apps/web`, `apps/mobile`), the relational system of record (`services/core-api`), advisory AI orchestration (`services/agent-api`), and planned isolated execution (`services/assessment-runner`).

![High-Level System Architecture](./assets/architecture/system-architecture.svg)

![Service Boundaries](./assets/architecture/service-boundaries.svg)

```mermaid
flowchart LR
  Web["apps/web (Next.js — SCAFFOLDED)"] -. "API integration (PLANNED)" .-> Core["services/core-api (Django DRF :8000)<br/>accounts/tenants: IMPLEMENTED_AND_TESTED<br/>6 domain apps: SCAFFOLDED"]
  Mobile["apps/mobile (Flutter — SCAFFOLDED)"] -. "Dio REST (PLANNED)" .-> Core
  Core -. "Advisory Orchestration (PLANNED)" .-> Agent["services/agent-api (FastAPI + LangGraph :8001 — SCAFFOLDED)"]
  Core -. "Signed Jobs (DOCUMENTED_NOT_IMPLEMENTED)" .-> Runner["services/assessment-runner"]
  Core -->|"Configured via env (IMPLEMENTED_NOT_FULLY_VERIFIED)"| PG[("PostgreSQL 16 (Local)")]
```

Further architecture documents:
- [Implementation Status Matrix](./docs/IMPLEMENTATION_STATUS.md)
- [System Overview](./docs/architecture/system-overview.md)
- [C4 Context](./docs/architecture/c4-context.md)
- [Container Architecture](./docs/architecture/container-architecture.md)
- [Service Boundaries](./docs/architecture/service-boundaries.md)
- [Event-Driven Architecture](./docs/architecture/event-driven-architecture.md)
- [Deployment Architecture](./docs/architecture/deployment-architecture.md)

---

## 7. Technology Stack

| Layer | Technologies |
|---|---|
| **Web Frontend** | Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS v4, ESLint |
| **Mobile App** | Flutter 3.47, Dart 3.13, `flutter_riverpod`, `dio`, `go_router` |
| **Core Backend** | Python, Django 6.1, Django REST Framework, `drf-spectacular`, `django-environ`, `django-cors-headers`, `psycopg[binary]` |
| **Agentic Service** | Python, FastAPI, Uvicorn, LangGraph, LangChain, Pydantic v2, `pydantic-settings`, `httpx` |
| **Primary Database** | Locally installed PostgreSQL 16 (no Docker; SQLite test settings in `config/settings_test.py`) |
| **Planned Async / Cache** | Local Redis & RabbitMQ (`PLANNED`) |

---

## 8. Repository Structure

```text
TalentTrace/
├── apps/
│   ├── web/                     # Next.js TypeScript web application (SCAFFOLDED)
│   └── mobile/                  # Flutter mobile application (SCAFFOLDED)
├── services/
│   ├── core-api/                # Django REST Framework (accounts & tenants implemented; 6 apps scaffolded)
│   ├── agent-api/               # FastAPI + LangGraph orchestration service (SCAFFOLDED)
│   └── assessment-runner/       # Isolated practical assessment runner (DOCUMENTED_NOT_IMPLEMENTED)
├── packages/
│   └── contracts/               # Shared API and event contracts (DOCUMENTED_NOT_IMPLEMENTED)
├── docs/
│   ├── IMPLEMENTATION_STATUS.md # Authoritative feature & module status matrix
│   ├── architecture/            # System, C4, container, agentic, event & deployment docs
│   ├── api/                     # Exact implemented & planned API endpoints
│   ├── database/                # DB overview, ER model, tenant isolation & dictionary
│   ├── decisions/               # Architecture Decision Records (ADRs)
│   ├── deployment/              # Deployment notes
│   ├── development/             # Local setup, standards, git, testing, troubleshooting
│   ├── diagrams/                # Diagram index
│   ├── modules/                 # Domain module specifications
│   ├── research/                # Quasar 5.0 PS03 research notes
│   └── security/                # Security, RBAC, consent, responsible AI & sandbox specs
├── assets/
│   ├── architecture/            # System, multi-agent, service-boundary & event SVGs
│   ├── branding/                # TalentTrace SVG banner
│   ├── diagrams/                # Workflow, ER, lifecycle, security & roadmap SVGs
│   └── screenshots/             # Future UI captures
├── scripts/                     # Local development utility scripts
├── .github/                     # CI workflows, issue & PR templates
├── .env.example                 # Root environment variable template
├── .editorconfig                # Cross-editor formatting rules
├── .gitignore                   # Git exclusions (venvs, node_modules, .env, builds)
├── CONTRIBUTING.md              # Contribution rules
├── LICENSE                      # MIT License
└── README.md                    # This file
```

---

## 9. Installation Requirements

**Important:** TalentTrace intentionally excludes Docker and Kubernetes. Install the native SDKs locally:

- **Git** (`>= 2.40`)
- **Node.js & npm** (`>= 20`)
- **Flutter SDK** (`>= 3.24`)
- **Python** (`>= 3.12`)
- **PostgreSQL** (`>= 15`, configured for PostgreSQL 16 running locally on port `5432`)

---

## 10. Local Setup

See the full step-by-step guide in [docs/development/local-setup.md](./docs/development/local-setup.md) and [docs/database/database-overview.md](./docs/database/database-overview.md).

Summary:
1. Create the local PostgreSQL 16 role (`talenttrace`), database (`talenttrace_dev`), and `public` schema grant.
2. Create separate virtual environments in `services/core-api/.venv` and `services/agent-api/.venv` and install each service's `requirements.txt`.
3. Install `apps/web` packages via `npm install` and `apps/mobile` packages via `flutter pub get`.
4. Copy `.env.example` into local untracked `.env` / `.env.local` files for each service.

---

## 11. Environment Configuration

All secrets and service endpoints are loaded from environment variables (never committed to Git):

- Root reference template: [`.env.example`](./.env.example)
- Web template: [`apps/web/.env.example`](./apps/web/.env.example)
- Mobile template: [`apps/mobile/.env.example`](./apps/mobile/.env.example)
- Core API template: [`services/core-api/.env.example`](./services/core-api/.env.example)
- Agent API template: [`services/agent-api/.env.example`](./services/agent-api/.env.example)

---

## 12. Running TalentTrace Locally

Run **one command** from the repository root (`start-talenttrace.bat`) to validate PostgreSQL 16, launch **Core API** (`:8000`), **Agent API** (`:8001`), **Assessment Runner** (`:8002`), **Background Worker**, and **Next.js Web** (`:3000`) inside a single terminal with `CTRL+C` full child-tree shutdown:

```cmd
start-talenttrace.bat
```

| Application | Individual Command (Advanced) | Default Local URL |
|---|---|---|
| **Web (`apps/web`)** | `npm run dev` | `http://localhost:3000` |
| **Core API (`services/core-api`)** | `.venv\Scripts\python manage.py runserver 8000` | `http://localhost:8000` |
| **Agent API (`services/agent-api`)** | `.venv\Scripts\python -m uvicorn app.main:app --reload --port 8001` | `http://127.0.0.1:8001` |
| **Mobile (`apps/mobile`)** | `flutter run` | Emulator / Connected Device |

> **Windows PowerShell note:** If `npm` / `npx` `.ps1` scripts are restricted by execution policy, use `npm.cmd` / `npx.cmd`.

---

## 13. API Documentation

- **Core API (`services/core-api`):**
  - Health & OpenAPI: `GET /api/v1/health/`, `GET /api/schema/`, `GET /api/docs/`, `GET /api/redoc/`
  - Accounts (`accounts`): `POST /api/v1/accounts/login/`, `POST /api/v1/accounts/logout/`, `GET` / `PATCH /api/v1/accounts/me/`
  - Tenants (`tenants`): `GET /api/v1/tenants/institutions/`, `GET /api/v1/tenants/institutions/<institution_id>/`, `GET` / `POST /api/v1/tenants/institutions/<institution_id>/memberships/`, `GET` / `PATCH /api/v1/tenants/institutions/<institution_id>/memberships/<membership_id>/`, `GET /api/v1/tenants/institutions/<institution_id>/directory/`, `GET /api/v1/tenants/institutions/<institution_id>/directory/<membership_id>/`
- **Agent API (`services/agent-api`):**
  - `GET /health`, `GET /api/v1/orchestration/graph`, `GET /docs`

See [docs/api/README.md](./docs/api/README.md) for permissions and request/response details.

---

## 14. Database Design

PostgreSQL 16 is configured in `services/core-api/config/settings.py` (`IMPLEMENTED_NOT_FULLY_VERIFIED` pending host `talenttrace` role provisioning). `accounts.User` (`0001_initial`, `0002_*`) and `tenants` (`Institution`, `InstitutionMembership`, `InstitutionInvitation` in `0001_initial`) are `IMPLEMENTED_AND_TESTED` via SQLite test settings.

![Target Full-Platform ER Diagram](./assets/diagrams/database-er-diagram.svg)

Read more:
- [Database Overview](./docs/database/database-overview.md)
- [Entity-Relationship Design](./docs/database/entity-relationship.md)
- [Tenant Isolation](./docs/database/tenant-isolation.md)
- [Data Dictionary](./docs/database/data-dictionary.md)

---

## 15. Agentic Architecture

`services/agent-api` implements a `SCAFFOLDED` LangGraph `StateGraph` (`app/graphs/orchestrator.py`) coordinating six placeholder node modules (`evidence_intelligence.py`, `industry_intelligence.py`, `competency_verification.py`, `learning_path.py`, `placement_operations.py`, `governance.py`). LLM calls, prompt templates, and `core-api` integration are `PLANNED`.

![Multi-Agent Architecture](./assets/architecture/multi-agent-architecture.svg)

![Placement Approval Workflow](./assets/diagrams/placement-approval-workflow.svg)

---

## 16. Security and Privacy

Phase 2.1 implements email normalization, Django password hashing, session authentication, server-side tenant membership verification, SHA-256 invitation token hashing (`token_hash`), and DRF RBAC/cross-tenant permissions. Production controls (JWT, MFA, rate limiting, TLS/CSRF hardening, PostgreSQL RLS, and tamper-evident audit logging) remain `PLANNED`.

![Security and Trust Boundaries](./assets/diagrams/security-trust-boundaries.svg)

Read the security specifications:
- [Security Overview](./docs/security/security-overview.md)
- [Privacy & Consent](./docs/security/privacy-and-consent.md)
- [Role-Based Access Control](./docs/security/role-based-access-control.md)
- [Responsible AI & Human Approval](./docs/security/responsible-ai.md)
- [Assessment Sandbox Security](./docs/security/assessment-sandbox-security.md)

---

## 17. Testing

| Service / App | Verification Command | Observed Status |
|---|---|---|
| `services/core-api` | `python manage.py check` & `python manage.py spectacular --validate --fail-on-warn --settings=config.settings_test` | PASS (`0` errors, `0` warnings) |
| `services/core-api` | `python manage.py test accounts tenants --settings=config.settings_test -v 2` | `14` tests PASS (SQLite test DB; PostgreSQL integration **pending**) |
| `services/agent-api` | `python -m unittest discover -s tests -v` | `4` structural tests PASS |
| `apps/web` | `npm run lint && npm run build` | Verified during repo init |
| `apps/mobile` | `flutter analyze && flutter test` | Verified during repo init |

See [docs/development/testing-strategy.md](./docs/development/testing-strategy.md).

---

## 18. Contribution Guidelines

Read [CONTRIBUTING.md](./CONTRIBUTING.md) and [docs/development/git-workflow.md](./docs/development/git-workflow.md) before opening pull requests.

---

## 19. Roadmap

![Development Roadmap](./assets/diagrams/development-roadmap.svg)

---

## 20. Team Information

- **Team:** Team Chaos
- **Event:** Quasar 5.0
- **Problem Statement:** PS03 – Agentic Placement Intelligence Platform
- **License:** [MIT](./LICENSE)
