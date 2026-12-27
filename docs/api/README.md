# API Documentation Overview

This document lists the **exact routes currently registered** in `services/core-api` and `services/agent-api`, along with their HTTP methods, centralized RBAC permission codes, and observed behavior.

---

## 1. Core API (`services/core-api`, Default Port `8000`)

Default DRF settings (`services/core-api/config/settings.py`):
- `DEFAULT_AUTHENTICATION_CLASSES`: `rest_framework.authentication.SessionAuthentication`
- `DEFAULT_PERMISSION_CLASSES`: `rest_framework.permissions.IsAuthenticated`
- `DEFAULT_SCHEMA_CLASS`: `drf_spectacular.openapi.AutoSchema`

### Health & OpenAPI Documentation (`config/urls.py`)

| Method & Path | Permission | Behavior |
|---|---|---|
| `GET /api/v1/health/` | `AllowAny` | Returns `{"status": "ok", "service": "core-api"}`. |
| `GET /api/schema/` | `AllowAny` | OpenAPI 3.0 schema (`drf-spectacular`). |
| `GET /api/docs/` | `AllowAny` | Swagger UI. |
| `GET /api/redoc/` | `AllowAny` | ReDoc UI. |

### Accounts (`accounts/urls.py`)

| Method & Path | Permission | Behavior |
|---|---|---|
| `GET /api/v1/accounts/csrf/` | `AllowAny` | Issues CSRF cookie for SPA `SessionAuthentication`. |
| `POST /api/v1/accounts/login/` | `AllowAny` | Email/password session login; returns `UserProfileSerializer` (including active `memberships` and granted `permissions`) or `401`. |
| `POST /api/v1/accounts/logout/` | `IsAuthenticated` | Terminates Django session. |
| `GET / PATCH /api/v1/accounts/me/` | `IsAuthenticated` | Reads or updates mutable account fields (`full_name`, `phone_number`, `headline`). |

### Tenants, Dashboards, RBAC & Directory (`tenants/urls.py`)

| Method & Path | Permission / Code | Behavior |
|---|---|---|
| `GET /api/v1/tenants/institutions/` | `IsAuthenticated` | Lists active institutions matching user's active memberships. |
| `GET /api/v1/tenants/institutions/<uuid:institution_id>/` | `IsActiveTenantMember` | Institutional profile detail. |
| `GET /api/v1/tenants/institutions/<uuid:institution_id>/dashboard/` | `dashboard.view` | Real DB role-scoped metrics and honest `module_statuses`. |
| `GET /api/v1/tenants/institutions/<uuid:institution_id>/rbac/` | `dashboard.view` (`institution.settings.view` for full matrix) | Caller permissions + full 4-role catalog for `university_admin`. |
| `GET /api/v1/tenants/institutions/<uuid:institution_id>/memberships/` | `institution.membership.view` | Student self-only; T&P Officer & Admin tenant-wide; Recruiter `403`. |
| `POST /api/v1/tenants/institutions/<uuid:institution_id>/memberships/` | `institution.membership.manage` | Assigns/updates membership within verified tenant (`university_admin` only) + emits `AuditEvent`. |
| `GET / PATCH /api/v1/tenants/institutions/<uuid:institution_id>/memberships/<uuid:membership_id>/` | `institution.membership.view` (`GET`) / `.manage` (`PATCH`) | Object-level read or admin update + `AuditEvent`. |
| `GET /api/v1/tenants/institutions/<uuid:institution_id>/directory/` | `IsScopedRecruiterOrInstitutionStaff` | Recruiter sees only self or `is_recruiter_visible=True`; staff see active tenant members; student `403`. |
| `GET /api/v1/tenants/institutions/<uuid:institution_id>/directory/<uuid:membership_id>/` | `IsScopedRecruiterOrInstitutionStaff` | Object-level consented read check. |

### Domain Modules (`students`, `evidence`, `competencies`, `assessments`, `placements`, `audit`)

| Method & Path | Permission Code | Role & Privacy Enforcement |
|---|---|---|
| `GET /.../students/` | `student.profile.view` | Student self; Recruiter consented only (`is_recruiter_visible=True`); Staff all. |
| `GET / PATCH /.../students/me/` | `student.profile.view` / `student.profile.update` | Student only for `PATCH`; `cgpa`/`department`/`graduation_year` read-only. |
| `GET /.../students/<uuid:student_id>/` | `IsScopedRecruiterOrInstitutionStaff` | Consented check for recruiters; `403` for students/hidden peers. |
| `GET / POST /.../evidence/` | `evidence.view` / `evidence.submit` | Recruiter sees strictly `VERIFIED` + consented artifacts; student submit only. |
| `GET /.../evidence/<uuid:evidence_id>/` | `evidence.view` | Object-level ownership, tenant, and recruiter `VERIFIED`+consent check. |
| `POST /.../evidence/<uuid:evidence_id>/analyze/` | `evidence.analyze` + `IsStudentSelfOrInstitutionStaff` | Advisory evidence scan (`student` self or `tp_officer`). |
| `POST /.../evidence/<uuid:evidence_id>/verify/` | `evidence.review` | `tp_officer` verification gate (`verified` / `flagged`) + `AuditEvent`. |
| `GET / POST /.../competencies/` | `competency.view` / `competency.claim` | Student claim only; Recruiter hides `GAP` state and non-consented records. |
| `POST /.../competencies/skill-gap/` | `competency.skill_gap` | Student self (`student_id` peer denied `403`); TPO specifies tenant `student_id`. |
| `GET / POST /.../assessments/` | `assessment.view` / `assessment.manage` | `tp_officer` creates prompts. |
| `GET / POST /.../assessments/question-bank/` & `/generate/` | `assessment.bank.view` / `assessment.bank.manage` | Versioned reusable QuestionBank CRUD + Agent API AI Question Generator (hidden suites redacted from student view). |
| `GET /.../assessments/assignments/` & `POST /.../start/` | `assessment.view` / `assessment.attempt.submit` | Cryptographic (`secrets.SystemRandom`) randomized challenge assignment start & timed deadline enforcement. |
| `GET / POST /.../assessments/attempts/` & `POST /.../submit/` & `/defense/` & `/integrity/` | `assessment.view` / `.attempt.submit` / `.review.integrity` | Weighted deterministic scoring, AST Python plagiarism detection, advisory behavioral telemetry, Code Defense generation/evaluation, and TPO integrity review. |
| `POST /api/v1/assessments/runner-callback/` | HMAC (`X-Runner-Signature`) + tenant context | Signed callback receiver bound inside `db_tenant_context(tenant_id)` for PostgreSQL RLS compatibility. |
| `POST /.../assessments/attempts/<uuid:attempt_id>/review/` | `assessment.attempt.review` | `tp_officer` grades attempt and updates competency confidence. |
| `GET / POST /.../competencies/<uuid:competency_id>/appeal/` & `/review/` | `competency.appeal` / `competency.verify` | Student appeal submission and mandatory human TPO verification state transitions (`ALLOWED_TRANSITIONS`). |
| `GET / POST /.../placements/drives/` | `placement.drive.view` / `placement.drive.manage` or `recruiter.job.manage` | Recruiter reads public or own drives; Admin `403` on creation. |
| `GET / PATCH /.../placements/drives/<uuid:drive_id>/` | `placement.drive.view` / `placement.drive.manage` or `recruiter.job.manage` | Recruiter `PATCH` restricted strictly to `created_by == request.user`. |
| `POST /.../placements/drives/<uuid:drive_id>/apply/` | `placement.application.apply` | `student` only. |
| `GET /.../placements/applications/` | `placement.application.view` | Recruiter sees strictly `APPROVED` + consented candidates on visible/own drives. |
| `POST /.../placements/drives/<uuid:drive_id>/shortlist/` | `placement.application.shortlist` | `tp_officer` advisory scoring (never sets `human_decision`). |
| `POST /.../placements/applications/<uuid:application_id>/decision/` | `placement.application.review` | Mandatory `tp_officer` human gate + `AuditEvent`. |
| `GET / POST / PATCH /.../placements/interviews/` | `placement.interview.view` / `.manage` | Multi-round interview scheduling & panel feedback on T&P-approved applications. |
| `GET / POST /.../placements/offers/` & `/<uuid:offer_id>/action/` | `placement.offer.view` / `.manage` | Confidential offer workflow (`draft -> pending_approval -> released -> accepted/rejected/withdrawn`). |
| `GET /.../placements/reports/` & `/export/` | `report.view` / `report.export` | Institutional aggregations + CSV and OpenXML `.xlsx` downloads. |
| `GET / POST /.../notifications/` & `/prefs/` | `notification.view` / `.manage` | Idempotent in-app notifications & opt-in preferences. |
| `GET / POST /.../integrations/github/*` | `github.connect` | Signed CSRF OAuth state, encrypted token storage, repo linking (`503` if OAuth client creds unset). |
| `GET /api/v1/health/ready/` & `/.../ops/jobs/` | `AllowAny` / `ops.monitor.view` | Dependency readiness checks (`database`, `redis`, `agent_api`, `assessment_runner`) + durable queue monitor. |
| `GET /.../audit/` | `audit.view` | `tp_officer` & `university_admin` read-only hash-chained ledger + `verify_chain()`. |

---

## 2. Agent API (`services/agent-api`, Default Port `8001`)

| Method & Path | Behavior |
|---|---|
| `GET /health` | Service & orchestrator health. |
| `GET /api/v1/orchestration/graph` | Compiled LangGraph node metadata and human-authority invariants. |
| `POST /api/v1/orchestration/analyze-evidence` | Advisory evidence signal & skill inference (`deterministic_dev_adapter` fallback without `LLM_API_KEY`). |
| `POST /api/v1/orchestration/skill-gap` | Role baseline matching & milestone learning paths. |
| `POST /api/v1/orchestration/advisory-shortlist` | Advisory candidate ranking (`requires_human_approval: true`). |
| `POST /api/v1/orchestration/analyze-job-description` | Structured JD skill & demand extraction. |
| `POST /api/v1/orchestration/generate-questions` | Structured QuestionBank item synthesis for target skill & difficulty. |
| `POST /api/v1/orchestration/code-defense/generate` | AST-anchored authorship & security comprehension questions for student code. |
| `POST /api/v1/orchestration/code-defense/evaluate` | Concept coverage & comprehension rubric evaluation (`advisory` only). |
| `GET /docs` | FastAPI Swagger UI. |

## 3. Assessment Runner (`services/assessment-runner`, Default Port `8002`)

| Method & Path | Behavior |
|---|---|
| `GET /health` | Service health + live container runtime detection (`docker_available`). |
| `POST /api/v1/jobs/execute` | HMAC-SHA256 signature & replay check + isolated Docker execution (`runner_error` refusal when Docker unavailable). |
| `POST /api/v1/plagiarism/ast-python` | Structural Python AST similarity & peer snippet check. |
