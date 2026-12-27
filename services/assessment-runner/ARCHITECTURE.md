# Assessment Runner — Architecture & Security Boundaries

> **Status:** Signed FastAPI Service Implemented (`app/main.py`, `app/security.py`, `app/sandbox.py`, `app/ast_plagiarism.py`); Hardened Container Runtime (`docker run --network=none`) Verified via Unit Tests & Refusal Guard (`docker` CLI absent on local Windows host).

## 1. Threat Model

Candidate submissions represent untrusted code. Potential risks include:
- **Escape / Host Access:** Reading host filesystem, environment variables, or service credentials.
- **Resource Exhaustion (DoS):** Fork bombs, infinite loops, excessive memory/disk allocation.
- **Network Abuse:** SSRF against internal services (`core-api`, `agent-api`, PostgreSQL, Redis) or outbound data exfiltration.
- **Cross-Tenant Leakage:** Reading artifacts or outputs belonging to another student or institution.

## 2. Implemented Security Controls

1. **Signed Job Dispatch & Replay Protection:** Every `/api/v1/jobs/execute` request requires a valid `X-Runner-Signature` HMAC-SHA256 signature (`app/security.py`), expires after `issued_at`/`expires_at` bounds, and rejects duplicate `job_id` replay attempts within the TTL window.
2. **Zero Internal Network Access & Least Privilege:** Container invocations pass `--network=none --read-only --cap-drop=ALL --security-opt=no-new-privileges --user=65534:65534`.
3. **Strict Resource Quotas:** Memory cap (`256m`), CPU quota (`0.5`), `--pids-limit=32`, and bounded wall-clock execution timeouts.
4. **No Unsafe Host Fallback:** When container isolation (`docker`) is unavailable, the runner explicitly refuses execution (`status="runner_error"`) rather than executing untrusted code on the host OS.
5. **Output Sanitization:** ANSI escape stripping, secret token redaction, and length truncation prior to returning `AssessmentResultEnvelope`.
6. **AST Plagiarism Signal (Advisory Only):** `/api/v1/plagiarism/ast-python` computes structural Python AST similarity without storing student code permanently or auto-rejecting students.
