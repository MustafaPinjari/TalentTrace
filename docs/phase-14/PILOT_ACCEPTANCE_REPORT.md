# Phase 14 Campus Pilot Acceptance & Go / No-Go Verdict

**Date:** 2026-12-28  
**Final Evaluator Verdict:** **`CONTROLLED CAMPUS PILOT READY`**

---

## 1. Decision Rationale (Why `CONTROLLED CAMPUS PILOT READY`, Not `STAGING READY` or `PRODUCTION CANDIDATE`)

### What Justifies `CONTROLLED CAMPUS PILOT READY` (Single-Institution Web Pilot)
- All 4 institutional roles (`student`, `tp_officer`, `recruiter`, `university_admin`) complete real multi-tenant workflows end-to-end against live **PostgreSQL `16.15`** (`38 FORCE ROW LEVEL SECURITY` tables, composite tenant foreign keys, `2` append-only/cross-tenant triggers, HMAC-signed transaction-local GUCs).
- All Phase 14 security & concurrency fixes (`PATCH` malware rescan, SHA-256 download/verify integrity checks, explicit `institution_id` scoping on single-object endpoints, `select_for_update()` offer race prevention, single-offer acceptance guard + TPO outcome correction, and mobile `AppConfig.isDemoEnabled` production suppression) are implemented and verified in **102/102** PG16 tests and **16/16** live Playwright E2E tests.
- External service absences fail closed (`runner_error` on missing Docker, `scanner_unavailable` `423`/`409` on missing ClamAV when required, `deterministic_dev_adapter` on placeholder LLM key, PostgreSQL `SKIP LOCKED` on missing Redis).

### Why TalentTrace Is NOT Yet `STAGING READY` or `PRODUCTION CANDIDATE`
1. **No Live Container Execution:** Docker Desktop / Engine is absent (`docker=MISSING`), keeping automated practical code execution in `runner_error` boundary mode.
2. **No Full Row-Level DB Backup/Restore Proof:** `talenttrace_user` is `NOBYPASSRLS`; automated DR verification ran only in `--schema-only` mode (`SCHEMA_AND_RLS_ONLY`), not full-row `pg_dump` / `pg_restore` via `talenttrace_backup`, and the three-role PG16 cutover remains unexecuted.
3. **Unprovisioned External Credentials:** Live LLM (`LLM_API_KEY`), S3/GCS, Redis, ClamAV, SMTP, GitHub OAuth, FCM/APNs, and Stripe keys are absent locally.
4. **Mobile Signing & Device Gaps:** Android `TalentTrace.apk` is signed with `CN=Android Debug` fallback (`key.properties` absent), `0` physical/AVD devices were tested live, Flutter lacks multipart binary evidence upload & device push token registration UI (`P2`), and iOS `.ipa` requires macOS/Xcode.

---

## 2. Campus Pilot Operating Guardrails (Required During Pilot)

1. Run pilot primarily on the **Next.js 16 Web Workspace** backed by PostgreSQL 16 + Django Core API (`TALENTTRACE_DISABLE_DEMO_LOGIN=True`, non-placeholder `DJANGO_SECRET_KEY`, HTTPS reverse proxy).
2. Provision `talenttrace_backup` (`postgres_backup_role.sql`) via `postgres` before admitting real student pilot data so `scripts/backup_verify.ps1` performs daily full-row + AES-256 + SHA-256 DR restores.
3. Keep T&P Officer human review mandatory (`evidence.review`, `competency.review`, `placement.application.review`, `approve_and_release`) while Docker sandbox and live LLM credentials are staged.
4. Do not distribute debug-signed `TalentTrace.apk` publicly or via Play Store; sideload only with explicit pilot cohort notice until a private upload keystore is provisioned and hardware-tested.
