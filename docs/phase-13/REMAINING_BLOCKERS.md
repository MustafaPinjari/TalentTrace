# Phase 13 Remaining Blockers & Production Transition Checklist

**Date:** 2026-12-28  
**Current Classification:** **`CONTROLLED CAMPUS PILOT READY (SINGLE-INSTITUTION / HUMAN-GATED)`** — **`NOT PRODUCTION SAAS READY`** until every `HIGH`/`CRITICAL` blocker below is resolved by infrastructure & operator provisioning.

---

## 1. Authoritative Remaining External & Operator Blockers

| ID | Subsystem | Exact Blocker on Local Environment | Current Honest Fallback Behavior | Required Operator / Production Action |
|---|---|---|---|---|
| **BLK-01** | **Docker Engine & 7-Runtime Sandbox** | `docker` CLI & Docker Desktop daemon absent (`ProgramFilesDocker=False`). | Assessment Runner strictly **refuses host execution** (`status=runner_error`, `blocked_no_runtime`); all assessments pause safely at human TPO evaluation (`pending_human_approval`). | Install Docker Desktop + WSL2 backend (or Linux OCI container host) and pull/build the 7 sandbox images in `services/assessment-runner/docker/`. |
| **BLK-02** | **PostgreSQL 3-Role Cutover & Live `talenttrace_backup`** | Live DB runs as `talenttrace_user` (`NOBYPASSRLS`, `NOCREATEROLE`). `postgres` password not held by automation; three-role SQL awaits operator cutover approval. | `38 FORCE RLS` tables, `2` triggers, and HMAC-signed GUCs (`rls.py`) enforce strict tenant isolation on runtime connections; DR runs in `SCHEMA_AND_RLS_ONLY` mode (`286,445` bytes verified). | DBA runs `postgres_backup_role.sql` and staged `postgres_role_separation.sql` as `postgres` on PG16 (`5432`, never `5433`), then runs `scripts/backup_verify.ps1` without `-SchemaOnlyFallback`. |
| **BLK-03** | **Live LLM Provider (`LLM_API_KEY`)** | `services/agent-api/.env` contains a 24-character placeholder (`placeholder_key_rejected`). | `agent-api` cleanly selects `deterministic_dev_adapter` across all 9 workflows (`HTTP 200`, never leaks secrets, keeps `requires_human_approval=true`). | Supply real provider `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL` in secure staging/prod env. |
| **BLK-04** | **Live Malware Daemon (`ClamAV`)** | `clamscan`/`clamdscan` absent on host. | EICAR, magic-byte, and ZIP executable tricks are quarantined statically; with `EVIDENCE_REQUIRE_LIVE_AV=True`, uploads wait safely at `scanner_unavailable` (`HTTP 423`/`409`). | Run `clamd` (`CLAMAV_HOST`/`CLAMAV_PORT`) on staging/production app tier. |
| **BLK-05** | **Cloud Object Storage (`S3` / `GCS`)** | Live AWS S3 / R2 / GCS bucket credentials not provisioned in `.env`. | Evidence stays safely in private local storage (`MEDIA_ROOT`); `migrate_evidence_storage` verified against real loopback TCP HTTP mock server. | Set `EVIDENCE_STORAGE_BACKEND=s3`, bucket, IAM keys, SSE-KMS key, and run `migrate_evidence_storage`. |
| **BLK-06** | **Redis Queue Daemon** | `redis-cli` / local Redis server not installed. | `ops.queue` atomically falls back to PostgreSQL `FOR UPDATE SKIP LOCKED` lease claiming & DLQ. | Provision Redis (`REDIS_URL`) for high-throughput push notifications / worker wakeup. |
| **BLK-07** | **External Delivery & Auth Providers** | `SMTP`, `GitHub OAuth`, `FCM/APNs`, `OIDC/SAML`, `Stripe` live credentials absent locally. | All boundaries are implemented, tested with mocks/HMAC verification, and emit `503` or `skipped_unconfigured` honestly without corrupting state. | Populate staging/prod secrets per [services/core-api/.env.production.example](file:///C:/Users/mustafa/Desktop/TalentTrace/services/core-api/.env.production.example). |
| **BLK-08** | **Android Production Keystore & Physical Device** | No `key.properties` / `ANDROID_KEYSTORE_PATH`; `0` ADB devices/emulators connected. `TalentTrace.apk` is signed with `CN=Android Debug`. | `flutter analyze` (`0` issues) & `4/4` widget tests PASS; APK & AAB compile cleanly (`APP_ENV` release guard blocks localhost if release URLs set). | Provision private Play Store upload keystore + sign release `.aab`/`.apk` + verify smoke launch on hardware/AVD. |
| **BLK-09** | **iOS `.ipa` Build & Signing** | Windows host lacks macOS, Xcode, and Apple Developer certificates. | `com.talenttrace.mobile` bundle ID, 15 opaque icons, and push entitlements are ready in `apps/mobile/ios/`. | Build & archive on macOS runner (`flutter build ipa`). |
| **BLK-10** | **Production Secrets & Demo Guardrails** | Local `.env` keeps `DEBUG=True` and `TALENTTRACE_DISABLE_DEMO_LOGIN=False` for dev convenience (`tenants/checks.py` flags dev values if `DEBUG=False`). | Automated Django `check_production_hardening` enforces non-placeholder keys, secure cookies, `POSTGRES_SSLMODE`, and `TALENTTRACE_DISABLE_DEMO_LOGIN=True` (`HTTP 403`). | Generate fresh secrets with `python scripts/rotate_secrets.py --generate` and configure HTTPS/TLS termination. |

---

## 2. Explicit Scope Guardrails Maintained

- PostgreSQL 19 (port `5433`) remained **100% untouched**.
- `services/core-api/.env` remained **unmodified**.
- No OS software (Docker Desktop, Redis, ClamAV, Android Emulator) was silently installed.
- No fake production signing keystores or placeholder API secrets were committed.
