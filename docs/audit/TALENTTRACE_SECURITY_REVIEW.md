# TalentTrace — Security & Multi-Tenant Isolation Audit Review

**Review Date:** 2026-12-27  
**Database Engine:** PostgreSQL `16.15` (`127.0.0.1:5432`)  
**Policy Constraints Preserved:** PostgreSQL 19 (`5433`) untouched; `.env` untouched; three-role separation scripts remain non-executed awaiting explicit operator staging/cutover approval.

---

## 1. Multi-Tenant & Row-Level Security (RLS) Posture

- **Transaction-Scoped Signed Context (`SET LOCAL`):** `tenants.rls.set_db_tenant_context` invokes `SECURITY DEFINER` function `talenttrace_bind_rls_context(uuid, uuid, text, text)` with pinned `search_path = pg_catalog`, verifying HMAC-SHA256 signature via `rls_internal.verify_rls_signature()` against non-runtime-readable `rls_internal.context_keys`.
- **PostgreSQL Enforcement Coverage:** **`38` tenant-owned tables** in `public` verified with `ENABLE + FORCE ROW LEVEL SECURITY` in live PostgreSQL catalog verification (`scripts/backup_verify.ps1`).
- **Composite Foreign Keys & Triggers:**
  - Tenant-scoped foreign keys enforce `(institution_id, fk_id)` composite integrity constraints at DB level to block cross-tenant FK poisoning.
  - Trigger `trg_m2m_competency_evidence_same_tenant` prevents cross-tenant `competencies_skill_competency_evidence_artifacts` M2M links.
  - Trigger `trg_audit_event_immutable` blocks SQL `UPDATE` and `DELETE` on `audit_event`, paired with per-tenant SHA-256 hash chaining (`prev_event_hash` -> `event_hash`).

---

## 2. Role, Authorization, Consent & Application Security Controls

| Security Control | Verified Behavior | Regression Evidence |
|---|---|---|
| **Server-Side Tenant Resolution** | URL `<institution_id>` + `InstitutionMembership.active()` + client header/body mismatch check (`PermissionDenied`). | `tenants/tests.py`, `tenants/test_security_phase5.py` |
| **RBAC Permission Codes** | Centralized `HasPermissionCode` across all endpoints; Student blocked (`403`) from QuestionBank, officer reviews, directory/audit endpoints. | `tenants/tests.py`, `assessments/tests.py`, Playwright E2E |
| **Recruiter Consent & Verification Gating** | Recruiters see ONLY `is_recruiter_visible=True`, `status=active`, `verified` evidence/skills, and `human_decision=approved` applications. Consent withdrawal mid-pipeline immediately blocks (`403`) Recruiter interview scheduling/edits and offer creation/actions (`AUD-02`). | `placements/tests.py`, `test_product_audit_fixes.py` |
| **Human-in-the-Loop Non-Bypass** | Certificate uploads & AI inference (`actor_type='agent'`) raise `ValidationError` if attempting to mark `SkillCompetency.verification_state='verified'`. Invalid state jumps roll back atomically (`AUD-03`). | `competencies/tests.py`, `test_product_audit_fixes.py` |
| **Admin Last-Admin Lockout Protection** | Demoting or deactivating the last active `university_admin` returns `409 Conflict` under `select_for_update()` (`AUD-08`). | `test_product_audit_fixes.py` |
| **Invitation Token Binding** | SHA-256 hashed single-use `InstitutionInvitation` (`72h` default expiry) protected by PostgreSQL RLS policy `lower(email) = talenttrace_current_user_email()` (`AUD-09`). | `tenants/tests.py`, `test_product_audit_fixes.py` |
| **Assessment Sandbox & Runner HMAC** | Constant-time HMAC envelope validation, expired/network-enabled job rejection (`403`), shell metacharacter rejection (`AUD-01`), path traversal rejection, zero-Docker fallback refusal. | `services/assessment-runner/tests/test_runner.py` (11/11) |
| **Upload Hygiene & Malware Quarantine** | Filename sanitization, SVG script & PE/ELF/Mach-O polyglot detection, EICAR/ZIP nested quarantine (`423` download block), sanitized response headers (`nosniff`, `CSP sandbox`, `no-store`). | `evidence/tests.py` |
| **Security Headers & Auth Hardening** | CSRF session cookies, brute-force `ScopedRateThrottle`, TOTP MFA + recovery codes, WebAuthn single-use challenge replay check, active session revocation, `Content-Security-Policy`, `Permissions-Policy`, `X-Content-Type-Options: nosniff`. | `accounts/tests.py`, `test_security_phase5.py` |
| **Billing Webhook & Quota Integrity** | HMAC `Stripe-Signature` verification, `StripeWebhookEvent` event-ID deduplication, `past_due`/`canceled` subscription write blocking (`402`) (`AUD-10`). | `billing/tests.py`, `test_product_audit_fixes.py` |

---

## 3. Remaining Security Cutover & Infrastructure Dependencies

1. **Three-Role PostgreSQL Cutover (`talenttrace_owner` / `talenttrace_app` / `talenttrace_dba`):** Prepared with pre-execution validation, `sync_rls_signing_key`, and symmetric rollback (`postgres_role_separation*.sql`), intentionally **NOT executed** against local dev PostgreSQL 16 until operator staging/production cutover authorization.
2. **Containerized Code Runner:** Host lacks Docker Engine, so live isolated container execution cannot run locally (`runner_error` safe refusal verified).
3. **Live External Secrets:** `LLM_API_KEY`, `EVIDENCE_S3_*`, `EMAIL_HOST`, `GITHUB_CLIENT_ID`/`SECRET`, `CLAMAV_HOST`, `STRIPE_SECRET_KEY`, `FCM_SERVER_KEY`/`APNS_*` remain unprovisioned locally.
