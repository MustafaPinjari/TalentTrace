# Phase 13 Infrastructure Validation Report

**Date:** 2026-12-28  
**Host Environment:** Windows 11 (`C:` ~`297.2 GiB` / `319,146,754,048` bytes free; `191,791,820,800` bytes used)  
**Target Policy:** Do not install OS software silently; do not touch PostgreSQL 19 on port `5433`; do not run un-authorized three-role cutover SQL against live `talenttrace`.

---

## 1. Host Service & Binary Inventory

| Component | Expected Role | Measured Local Status | Validation Method & Finding |
|---|---|---|---|
| **PostgreSQL 16** | Authoritative primary database (`127.0.0.1:5432`) | **RUNNING (`16.15`)** | Verified live via `psycopg`, `scripts/phase9_preflight_audit.py`, and **98/98** Core API PG16 tests. `force_rls_tables=38`, `security_triggers=2`, `unapplied_migrations=0`. |
| **PostgreSQL 19** | Local parallel host service (`5433`) | **RUNNING (UNTOUCHED)** | Preserved completely untouched per safety invariant (`backup_verify.ps1` refuses port `5433`). |
| **WSL2 Subsystem** | Container runtime prerequisite on Windows | **PRESENT (`Ubuntu`, v2)** | `wsl --status` shows `Default Distribution: Ubuntu`, `Default Version: 2`. |
| **Docker Engine / CLI** | Isolated 7-runtime assessment sandbox (`services/assessment-runner`) | **MISSING (`BLOCKED`)** | `C:\Program Files\Docker` absent; `docker` binary missing. Host execution is strictly refused (`status=runner_error`, `run_command_fn` verified never called). **12/12** Assessment Runner adversarial & mocked-Docker tests PASS. |
| **Redis** | Optional fast-wakeup job queue (`REDIS_URL`) | **MISSING (`FALLBACK`)** | `redis-cli` absent. `ops.queue` detects unconfigured/unreachable Redis cleanly and uses PostgreSQL `FOR UPDATE SKIP LOCKED` atomic leasing (`ops` worker recovery, retry backoff, and DLQ tests PASS). |
| **ClamAV (`clamd`/`clamscan`)** | Live malware scanning for Evidence Vault | **MISSING (`FAIL-CLOSED`)** | `clamscan`/`clamdscan` absent. Static magic-byte, ZIP traversal, and EICAR detection quarantine malicious uploads; when `EVIDENCE_REQUIRE_LIVE_AV=True`, unreachable scanner yields `scanner_unavailable` and blocks downloads (`HTTP 423`) and TPO verify (`HTTP 409`). |
| **Live LLM Provider (`agent-api`)** | External OpenAI-compatible inference (`services/agent-api`) | **`BLOCKED_LIVE_CREDENTIALS`** | `services/agent-api/.env` holds a 24-character placeholder key (`assess_api_key_hygiene` returns `placeholder_key_rejected`). `agent-api` cleanly falls back to `deterministic_dev_adapter` with **11/11** tests PASS (covering HTTP 403/429, timeout fallback, schema validation, 9 workflows, and secret non-leakage). |
| **S3 / Object Storage (`evidence/storage.py`)** | Encrypted remote attachment persistence | **`LOCAL HTTP TESTED` / `BLOCKED` CLOUD CREDS** | No live AWS/MinIO/R2 credentials in `.env`. Added real loopback TCP `ThreadingHTTPServer` roundtrip test (`evidence/tests.py`) verifying SigV4 `PUT`, presigned `GET`, post-upload SHA-256 verification, rollback manifest creation, and `--delete-local-after-verify` against `MEDIA_ROOT` (**PASS**). |
| **Android SDK (`C:\Android\Sdk`)** | Mobile build, APK signature verify, ADB/Emulator | **`PARTIAL` (`0` devices)** | `adb.exe`, `build-tools\34.0.0`, `35.0.0`, `36.0.0`, `platforms`, `ndk`, `cmdline-tools` exist; `C:\Android\Sdk\emulator\emulator.exe` absent and `adb devices` lists `0` attached devices/emulators. |

---

## 2. Docker Desktop / WSL2 Operator Provisioning Procedure (For Live Sandbox Activation)

Because Docker cannot be installed silently without host reboot/admin confirmation, follow these exact operator steps when enabling live container execution:

1. Ensure Windows features for WSL2 are enabled (`VirtualMachinePlatform` & `Microsoft-Windows-Subsystem-Linux`), then install **Docker Desktop for Windows** with the WSL2 backend enabled (`~297.2 GiB` free on `C:` satisfies disk requirements).
2. Verify daemon readiness:
   ```powershell
   docker version
   docker info --format "{{.ServerVersion}}"
   ```
3. Build or pull the 7 sandbox runner images listed in `services/assessment-runner/docker/` and verify `services/assessment-runner`:
   ```powershell
   curl.exe http://127.0.0.1:8002/ready
   ```
4. Once `is_docker_available()` returns `true`, `services/assessment-runner` automatically switches from fail-closed `runner_error` to `--network=none --read-only --cap-drop=ALL --security-opt=no-new-privileges:true` container execution with `seccomp-profile.json`.

---

## 3. Infrastructure Validation Test Summary

- **Assessment Runner (`services/assessment-runner`):** `12 / 12 PASS` (includes OOM exit `137` -> `memory_exceeded`, `32 KiB` output truncation, path traversal `../../outside.py` rejection, shell metacharacter blocking, tampered HMAC `403`, invalid runtime `403`, and verified `never_run` when Docker unavailable).
- **Agent API (`services/agent-api`):** `11 / 11 PASS` (includes placeholder rejection, HTTP 403/429 backoff, `ReadTimeout` safe fallback, prompt versioning, and all 9 workflow routes).
- **Evidence S3 Loopback & Malware (`evidence/tests.py`):** PASS against real TCP `ThreadingHTTPServer` (`NO_PROXY=127.0.0.1,localhost`) + `migrate_evidence_storage` fix ensuring local files resolve relative to `settings.MEDIA_ROOT` prior to verified cleanup.
- **Durable Worker Queue (`ops/tests.py`):** PASS for expired-lease reclamation (`worker_id` handoff), exponential backoff (`RETRYING`), `DEAD_LETTER` exhaustion, multi-worker `SKIP LOCKED` disjoint claiming, and `run_worker --once`.
