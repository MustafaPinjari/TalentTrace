<p align="center">
  <img src="./assets/branding/talenttrace-banner.svg" alt="TalentTrace — From Claimed Skills to Demonstrated Capabilities" width="100%" />
</p>

# TalentTrace

> **From Claimed Skills to Demonstrated Capabilities.**  
> **Agentic Placement Intelligence & Verified Competency Platform** — Built by **Team Chaos** for **Quasar 5.0 (PS03)**.

---

## 1. Project Introduction

**TalentTrace** is a multi-tenant campus placement intelligence and competency verification platform. Rather than trusting unverified, self-declared resumes, TalentTrace connects student project evidence, AI-assisted skill extraction, industry skill-gap analysis, personalized learning paths, practical competency assessments, recruiter collaboration, human-approved placement decisions, and tamper-evident audit records in one governed monorepo.

> **Repository Status Note:** This repository is an initialized, runnable multi-application foundation. Each capability below is explicitly labeled as **Implemented**, **In progress**, **Planned**, or **Proposed architecture**.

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
- **Evidence-Backed Competency Profiles:** Students attach repositories, projects, internships, and certificates to verifiable skill records (**In progress — scaffolded**).
- **Coordinated Agentic Intelligence:** A single FastAPI + LangGraph state graph coordinates six specialized nodes for evidence analysis, industry benchmarking, competency verification, learning paths, placement operations, and governance (**Implemented as graph scaffold; LLM domain pipelines Planned**).
- **Human-in-the-Loop Placement Authority:** AI agents only produce advisory rankings and rationales. Final student eligibility and placement approvals belong exclusively to authorized human placement officers (**Implemented as architectural guardrail**).
- **Tamper-Evident Institutional Governance:** Multi-tenant isolation and hash-chained audit logs preserve institutional trust (**Planned**).

![Complete Student-to-Placement Workflow](./assets/diagrams/student-to-placement-workflow.svg)

---

## 4. Target Users

| User Group | Primary Responsibilities & Value |
|---|---|
| **Students** | Submit project/certificate evidence, inspect skill-gap analyses, follow personalized learning paths, complete practical assessments, and track placement drives. |
| **Placement Officers & Faculty** | Review verified evidence trails, validate AI advisory shortlists, and issue authoritative human approvals or overrides. |
| **Recruiters** | Define structured job skill benchmarks, collaborate on campus drives, and inspect consented, verified student dossiers. |
| **Institution Administrators** | Manage campus tenant isolation, RBAC policies, consent rules, and tamper-evident audit logs. |

---

## 5. Major Features

| Capability | Status | Location |
|---|---|---|
| Responsive Web Portal & Landing Experience | **Implemented** | [`apps/web`](./apps/web) |
| Mobile Companion Shell (Riverpod, Dio, GoRouter) | **Implemented** | [`apps/mobile`](./apps/mobile) |
| Custom User Model & 8 Domain Django Apps | **Implemented** | [`services/core-api`](./services/core-api) |
| FastAPI + 6-Node LangGraph Orchestrator Scaffold | **Implemented** | [`services/agent-api`](./services/agent-api) |
| Evidence Ingestion & Verification Lifecycle | **Planned** | [`docs/modules/evidence-management.md`](./docs/modules/evidence-management.md) |
| Industry Skill-Gap Analysis & Learning Paths | **Planned** | [`docs/modules/skill-gap-analysis.md`](./docs/modules/skill-gap-analysis.md) |
| Practical Assessment Sandbox Runner | **Proposed architecture** | [`services/assessment-runner`](./services/assessment-runner) |
| Multi-Tenant RBAC & Hash-Chained Audit Ledger | **Planned** | [`docs/database/tenant-isolation.md`](./docs/database/tenant-isolation.md) |

---

## 6. Complete Architecture

TalentTrace separates presentation clients (`apps/web`, `apps/mobile`), the PostgreSQL system of record (`services/core-api`), advisory AI orchestration (`services/agent-api`), and future isolated execution (`services/assessment-runner`).

![High-Level System Architecture](./assets/architecture/system-architecture.svg)

![Service Boundaries](./assets/architecture/service-boundaries.svg)

```mermaid
flowchart LR
  Web["apps/web (Next.js)"] -->|REST + JWT| Core["services/core-api (Django DRF :8000)"]
  Mobile["apps/mobile (Flutter)"] -->|Dio REST| Core
  Core -->|Advisory Orchestration| Agent["services/agent-api (FastAPI + LangGraph :8001)"]
  Core -.->|Signed Jobs - Planned| Runner["services/assessment-runner"]
  Core --> PG[("PostgreSQL (Local)")]
```

Further architecture documents:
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
| **Primary Database** | Locally installed PostgreSQL (no Docker) |
| **Planned Async / Cache** | Local Redis & RabbitMQ (only when asynchronous workers begin) |

---

## 8. Repository Structure

```text
TalentTrace/
├── apps/
│   ├── web/                     # Next.js TypeScript web application
│   └── mobile/                  # Flutter mobile application
├── services/
│   ├── core-api/                # Django REST Framework system of record
│   ├── agent-api/               # FastAPI + LangGraph orchestration service
│   └── assessment-runner/       # Planned isolated practical assessment runner
├── packages/
│   └── contracts/               # Shared API and event contracts
├── docs/
│   ├── architecture/            # System, C4, container, agentic, event & deployment docs
│   ├── api/                     # API endpoints and OpenAPI overview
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
- **PostgreSQL** (`>= 15`, running locally on port `5432`)

---

## 10. Local Setup

See the full step-by-step guide in [docs/development/local-setup.md](./docs/development/local-setup.md).

Summary:
1. Create a local PostgreSQL role (`talenttrace`) and database (`talenttrace_dev`).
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

## 12. Running Each Application

| Application | Command | Default Local URL |
|---|---|---|
| **Web (`apps/web`)** | `npm run dev` | `http://localhost:3000` |
| **Core API (`services/core-api`)** | `.venv\Scripts\python manage.py runserver 8000` | `http://localhost:8000` |
| **Agent API (`services/agent-api`)** | `.venv\Scripts\python -m uvicorn app.main:app --reload --port 8001` | `http://127.0.0.1:8001` |
| **Mobile (`apps/mobile`)** | `flutter run` | Emulator / Connected Device |

> **Windows PowerShell note:** If `npm` / `npx` `.ps1` scripts are restricted by execution policy, use `npm.cmd` / `npx.cmd`.

---

## 13. API Documentation

- **Core API (`services/core-api`):**
  - Health: `GET /api/v1/health/`
  - OpenAPI Schema: `GET /api/schema/`
  - Swagger UI: `GET /api/docs/`
  - ReDoc UI: `GET /api/redoc/`
- **Agent API (`services/agent-api`):**
  - Health: `GET /health`
  - Graph Metadata: `GET /api/v1/orchestration/graph`
  - Swagger UI: `GET /docs`

See [docs/api/README.md](./docs/api/README.md) for details.

---

## 14. Database Design

PostgreSQL serves as the single system of record managed exclusively by `services/core-api`, with `accounts.User` configured as `AUTH_USER_MODEL` before initial migrations.

![Database ER Diagram](./assets/diagrams/database-er-diagram.svg)

Read more:
- [Database Overview](./docs/database/database-overview.md)
- [Entity-Relationship Design](./docs/database/entity-relationship.md)
- [Tenant Isolation](./docs/database/tenant-isolation.md)
- [Data Dictionary](./docs/database/data-dictionary.md)

---

## 15. Agentic Architecture

`services/agent-api` implements a single LangGraph `StateGraph` (`app/graphs/orchestrator.py`) coordinating six specialized nodes:
1. **Evidence Intelligence** (`evidence_intelligence.py`)
2. **Industry Intelligence** (`industry_intelligence.py`)
3. **Competency Verification** (`competency_verification.py`)
4. **Learning Path** (`learning_path.py`)
5. **Placement Operations** (`placement_operations.py`)
6. **Governance** (`governance.py`)

![Multi-Agent Architecture](./assets/architecture/multi-agent-architecture.svg)

![Placement Approval Workflow](./assets/diagrams/placement-approval-workflow.svg)

---

## 16. Security and Privacy

TalentTrace enforces strict trust boundaries between untrusted client inputs/submissions, advisory AI processing, Core API persistence, and future isolated assessment sandboxes.

![Security and Trust Boundaries](./assets/diagrams/security-trust-boundaries.svg)

Read the security specifications:
- [Security Overview](./docs/security/security-overview.md)
- [Privacy & Consent](./docs/security/privacy-and-consent.md)
- [Role-Based Access Control](./docs/security/role-based-access-control.md)
- [Responsible AI & Human Approval](./docs/security/responsible-ai.md)
- [Assessment Sandbox Security](./docs/security/assessment-sandbox-security.md)

---

## 17. Testing

| Service / App | Verification Command |
|---|---|
| `apps/web` | `npm run lint && npm run build` |
| `apps/mobile` | `flutter analyze && flutter test` |
| `services/core-api` | `python manage.py check` |
| `services/agent-api` | `python -m unittest discover -s tests -v` |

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
