# Assessment Sandbox Security

> **Status:** **Proposed architecture** (specified in `services/assessment-runner/ARCHITECTURE.md` and `contracts/` before any execution code is written).

## Threat Model & Mandatory Controls

Practical competency assessments execute untrusted candidate code. Therefore, `services/assessment-runner` must enforce:

1. **Network Isolation:** `network_enabled: false` (enforced in `assessment-job.schema.json`). Zero access to internal services (`core-api`, `agent-api`, PostgreSQL, Redis) and zero outbound internet egress.
2. **Ephemeral Compute & Filesystem:** Fresh sandbox per run, read-only language runtime, bounded temporary scratch filesystem wiped after exit.
3. **Strict Resource Limits:** Hard caps on wall-clock timeout (`<= 120s`), memory (`<= 1024 MB`), CPU (`<= 2.0 cores`), and process count (`<= 64 PIDs`).
4. **Privilege Dropping:** Non-root UID/GID with no elevated capabilities.
5. **Signed Envelopes & Sanitized Output:** Runner holds no DB or LLM secrets; jobs are cryptographically signed and stdout/stderr summaries are bounded (`<= 8192` chars) and sanitized before return.
