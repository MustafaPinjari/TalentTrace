# TalentTrace Architecture Overview

**Project:** TalentTrace — Agentic Placement Intelligence & Verified Competency Platform  
**Authoritative References:** [System Overview](architecture/system-overview.md) | [Implementation Status](IMPLEMENTATION_STATUS.md) | [Final Release Readiness](FINAL_RELEASE_READINESS.md)

## 1. Platform Topology

```text
+-----------------------------------------------------------------------------+
|  Clients                                                                    |
|  - Next.js 16 Web App (apps/web, port 3000) + /api/demo-login guard         |
|  - Flutter Mobile (apps/mobile, Android APK/AAB + iOS com.talenttrace.mobile)|
+-------------------------+-----------------------------+---------------------+
                          | Session + CSRF + Cookies    | HTTPS / REST
                          v                             v
+-----------------------------------------------------------------------------+
|  Authoritative System of Record: Django Core API (services/core-api, :8000) |
|  - Multi-tenant RBAC, signed RLS GUCs, 38 FORCE RLS tables, composite FKs   |
|  - Apps: accounts, tenants, students, evidence, competencies, assessments,  |
|    badges (113 defs), placements, audit, billing, ops, integrations, notify  |
+----+-------------------------------+-------------------------------+--------+
     | HTTP / JSON                   | Signed HMAC-SHA256 Envelope   | SQL
     v                               v                               v
+---------------------------+  +--------------------------+  +----------------+
| Agent API (:8001)         |  | Assessment Runner (:8002)|  | PostgreSQL 16  |
| FastAPI + LangGraph       |  | 7-runtime Docker CLI     |  | port 5432      |
| Key hygiene + telemetry   |  | Network=none + AST check |  | FORCE RLS +    |
| (Deterministic fallback   |  | (Fails closed without    |  | Append-only    |
|  without live LLM key)    |  |  Docker daemon)          |  | Audit triggers |
+---------------------------+  +--------------------------+  +----------------+
```

## 2. Core Security & Governance Invariants

1. **Tenant Isolation:** Every business table enforces institution scoping in Django (`TenantScopedViewMixin`) AND at database level via PostgreSQL 16 `FORCE ROW LEVEL SECURITY` using transaction-local HMAC-signed session GUCs (`talenttrace_bind_rls_context`).
2. **Human Authority:** Neither AI orchestration (`agent-api`) nor automated sandbox/plagiarism scoring (`assessment-runner`) can independently mark a competency `verified` or finalize placement eligibility. Officer review (`evidence.review`, `competency.review`, `placement.decision`) is mandatory.
3. **Fail-Closed External Boundaries:**
   - Assessment Runner refuses host execution (`blocked_no_runtime`) when Docker is absent.
   - Evidence uploads stay `scanner_unavailable` / blocked from downloads (`HTTP 423`) and verification (`HTTP 409`) when `EVIDENCE_REQUIRE_LIVE_AV=True` and ClamAV is unreachable.
   - Demo login returns `HTTP 403` server-side when `TALENTTRACE_DISABLE_DEMO_LOGIN=true`.
   - Placeholder LLM keys are rejected by `assess_api_key_hygiene` so `agent-api` reports `deterministic_dev_adapter` accurately.

## 3. Additional Detailed Design Docs

- Phases 9–14 Implementation, Readiness & Audit Guides: [Phase 9](phase-9/database-security-and-backup.md), [Phase 10](phase-10/live-infrastructure.md), [Phase 11](phase-11/external-integrations.md), [Phase 12](phase-12/mobile-and-campus-pilot.md), [Phase 13 Operational Readiness](phase-13/OPERATIONAL_READINESS_REPORT.md), [Phase 14 Independent Audit](phase-14/INDEPENDENT_AUDIT_REPORT.md)
- Subsystem Docs: [docs/architecture/](architecture/), [docs/database/](database/), [docs/security/](security/), [docs/deployment/](deployment/)
