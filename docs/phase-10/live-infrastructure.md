# Phase 10 — Live Sandbox, AI Providers, Redis, ClamAV & Cloud Storage

## 1. Docker Assessment Sandbox (`services/assessment-runner`)

- Supports 7 runtimes: `python-3.12`, `node-20`, `postgres-16`, `java-21`, `go-1.22`, `cpp-17`, and `rust-1.78`.
- Enforces `--network=none`, `--read-only`, `--cap-drop=ALL`, `--security-opt=no-new-privileges:true`, seccomp profile (`seccomp-runner.json`), non-root `--user=65534:65534`, `--cpus`, `--memory`, `--memory-swap`, `--pids-limit`, execution timeouts, ANSI/secret output sanitization, HMAC job verification, and signed callbacks.
- Local status: Docker Engine daemon is **BLOCKED (not installed locally)** (`docker=MISSING`); host subprocess execution is strictly refused (`status="runner_error"`, `"host subprocess execution refused"`).

## 2. AI Provider Diagnostics & Safe Fallback (`services/agent-api`)

- Credential hygiene validator `assess_api_key_hygiene` in [llm_provider.py](file:///C:/Users/mustafa/Desktop/TalentTrace/services/agent-api/app/services/llm_provider.py) rejects missing, whitespace, and placeholder strings (eliminating false `live_llm` reporting and spurious HTTP 403 calls).
- Diagnostic endpoint `/api/v1/orchestration/provider-health` reports provider, model, prompt version, non-secret key format status, last HTTP error code (`http_403` / `http_429`), and latency/token/cost accounting without leaking secrets.
- Supports all 9 workflows (evidence intelligence, skill inference, skill-gap analysis, learning roadmaps, JD extraction, question generation, randomized challenges, code defense, code-defense evaluation) with human-in-the-loop authority (`autonomous_eligibility_allowed=False`).

## 3. Redis Infrastructure (`services/core-api/ops`)

- RESP TCP health check (`check_redis_health`), queue notifications (`LPUSH`/`BRPOP`), PostgreSQL `SELECT FOR UPDATE SKIP LOCKED` leasing, exponential retry backoff, dead-letter queue (`DEAD_LETTER`), and stale lease reclamation (`claim_due_jobs`).
- Local status: Redis daemon not installed locally; `unconfigured_db_fallback` runs verified queue processing reliably.

## 4. ClamAV Malware Scanning (`services/core-api/evidence`)

- Runs static magic-byte/polyglot/EICAR/ZIP-bomb inspection plus ClamAV TCP `zINSTREAM` / CLI hooks ([malware.py](file:///C:/Users/mustafa/Desktop/TalentTrace/services/core-api/evidence/malware.py)).
- Fail-closed production guard (`EVIDENCE_REQUIRE_LIVE_AV=True`): when ClamAV is unreachable or missing, attachments record `scan_status="scanner_unavailable"` and are **blocked from download (HTTP 423), signed URLs (HTTP 423), and T&P verification (HTTP 409)** ([views.py](file:///C:/Users/mustafa/Desktop/TalentTrace/services/core-api/evidence/views.py)).

## 5. S3 / GCS Cloud Storage & Migration (`services/core-api/evidence/storage.py`)

- Implements AWS SigV4 `PUT` upload with `x-amz-acl: private`, SSE-KMS/AES256 headers, presigned GET download URLs, remote SHA-256 verification (`verify_remote_sha256`), and GCS boundary checks.
- [migrate_evidence_storage.py](file:///C:/Users/mustafa/Desktop/TalentTrace/services/core-api/evidence/management/commands/migrate_evidence_storage.py) supports `--dry-run`, `--max-retries`, `--rollback-manifest`, failure reporting, and refuses local deletion unless `--delete-local-after-verify` passes with zero mismatches and zero upload failures.
