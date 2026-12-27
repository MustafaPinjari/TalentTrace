# TalentTrace — Enterprise & Campus Pilot Readiness Assessment

**Assessment Date:** 2026-12-27  
**Verdict:** **`CONTROLLED CAMPUS PILOT READY`** *(Controlled institutional deployment ready once operator provisions host PostgreSQL three-role separation and target environment secrets; **NOT READY** for unassisted multi-tenant commercial SaaS self-onboarding or live untrusted code execution on a Docker-less host).*

---

## 1. Readiness Scorecard by Dimension

| Dimension | Rating | Summary Evidence |
|---|---|---|
| **Core Data Model, PG16 RLS & State Machines** | `READY` | 38 `FORCE RLS` tables, composite FKs, hash-chained immutable audit ledger, all discovered P0/P1 state/race/consent bugs remediated and verified in automated PostgreSQL 16 tests. |
| **4-Role Functional Workflows (Web & Mobile)** | `READY (Controlled Pilot)` | End-to-end flows work across Student, T&P Officer, Recruiter, and University Admin in Web (`apps/web`) and Flutter (`apps/mobile`) with light editorial design, 113 badge catalog, and Playwright/widget checks. |
| **Assessment Sandbox & Plagiarism Integrity** | `CONDITIONAL (Requires Docker Host)` | AST plagiarism, randomized bank, Code Defense, HMAC callback signing, and all 7 runtime adapters pass 11/11 unit tests; **live container execution** requires Docker Engine on Linux/staging host (`seccomp-profile.json` + `Dockerfile.runner`). |
| **AI Intelligence (`services/agent-api`)** | `CONDITIONAL (Deterministic Dev Default)` | All 9 LangGraph orchestration endpoints pass 9/9 tests cleanly with `inference_mode="deterministic_dev_adapter"` and mocked `live_llm` retry/cost/malformed-JSON tests; real model output requires `LLM_API_KEY`. |
| **Background Queue, Observability & DR** | `READY` | Durable PostgreSQL `FOR UPDATE SKIP LOCKED` leasing, stale lease reclamation, DLQ retry, `X-Correlation-ID` propagation, concurrent benchmark (`0%` error rate, PG16 sub-millisecond RLS queries), and `pg_dump`/`pg_restore` structural DR drill verified (`scripts/backup_verify.ps1`). Full data DR snapshot requires `BYPASSRLS` backup role per `BACKUP_AND_DR.md`. |
| **External SaaS Integrations (SSO, Email, S3, Stripe, Push)** | `BOUNDARY READY (Unprovisioned Locally)` | OIDC/SAML, multipart email retry, S3 SigV4, malware quarantine, Stripe webhook deduplication + `past_due` gating, and device push endpoints implemented & tested via boundary/mock tests; requires operator production keys/daemons to go live. |

---

## 2. Mandatory Pre-Pilot Operator Checklist

1. **Provision Dedicated Staging/Production Environment & Roles:** Run `services/core-api/tenants/postgres_role_separation.sql` (with real distinct >=16-char passwords) and `manage.py sync_rls_signing_key --require-explicit-env`; configure `POSTGRES_MIGRATION_USER` (`talenttrace_owner`) separately from runtime (`talenttrace_app`), plus a restricted `BYPASSRLS` backup user for nightly `scripts/backup_verify.ps1` snapshots.
2. **Deploy Container Host for Assessment Runner:** Install Docker Engine + load `services/assessment-runner/docker/Dockerfile.runner` & `seccomp-profile.json` before enabling untrusted student code execution in pilot cohorts.
3. **Provision Environment Secrets:** Set `DJANGO_SECRET_KEY`, `ASSESSMENT_RUNNER_SIGNING_KEY`, `EMAIL_HOST` credentials, `REDIS_URL`, `LLM_API_KEY`, `EVIDENCE_S3_*`, `CLAMAV_HOST`, and `STRIPE_SECRET_KEY`/`STRIPE_WEBHOOK_SECRET` as required by target deployment tier.
4. **Provision Tenant:** Execute `manage.py onboard_campus --name ... --slug ... --code ... --admin-email ... --tpo-email ...`, configure OIDC/SAML SSO provider in Admin Compliance tab or invite cohort members via `/invitations/`.
5. **Run Release Smoke & DR Drill:** Execute `scripts/run-tests.bat`, `scripts/load_test.py`, `scripts/backup_verify.ps1`, and `GET /api/v1/health/ready/` after cutover.
