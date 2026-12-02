# Assessment Runner — Architecture & Security Boundaries

> **Status:** Proposed Architecture (Not Implemented)

## 1. Threat Model

Candidate submissions represent untrusted code. Potential risks include:
- **Escape / Host Access:** Reading host filesystem, environment variables, or service credentials.
- **Resource Exhaustion (DoS):** Fork bombs, infinite loops, excessive memory/disk allocation.
- **Network Abuse:** SSRF against internal services (`core-api`, `agent-api`, PostgreSQL, Redis) or outbound data exfiltration.
- **Cross-Tenant Leakage:** Reading artifacts or outputs belonging to another student or institution.

## 2. Mandatory Security Boundaries

Before implementing execution logic, the following controls are required:
1. **Ephemeral Isolation:** One isolated OS-level sandbox/namespace per assessment run with read-only base runtime and disposable scratch space.
2. **Zero Internal Network Access:** Complete network isolation (no loopback/VPC/LAN reachability to `core-api`, `agent-api`, or databases; outbound egress disabled).
3. **Strict Resource Quotas:** Wall-clock timeout, CPU time limit, memory cap, max processes/PIDs, max stdout/stderr byte cap, and disk quota.
4. **Least-Privilege Identity:** Unprivileged non-root UID/GID with dropped capabilities.
5. **Output Sanitization:** Truncation, ANSI/control stripping, and redaction before persistence in `core-api`.
6. **Signed Job Dispatch:** HMAC/JWT-signed job envelopes with short TTL and idempotency keys; runner holds no database credentials.

## 3. Proposed Execution Lifecycle

```text
core-api (enqueues job)
   │
   ▼
assessment-runner (verifies signature & quota)
   │
   ├─► Isolated Sandbox (read-only runtime + tmpfs, no network)
   │      └─► Runs deterministic test suite
   │
   └─► Collects bounded telemetry -> Signs result -> POST callback to core-api
```
