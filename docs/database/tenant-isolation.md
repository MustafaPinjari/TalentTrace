# Multi-Tenant Isolation Strategy

> **Status:** `tenants` Django app scaffolded; row-level isolation middleware and query managers are **Planned**.

## Isolation Model

TalentTrace uses a **shared-database, tenant-scoped schema** model anchored on `tenant_id` (UUID):

1. Every institutional domain table (`students`, `evidence`, `competencies`, `placements`, `assessments`, `audit`) carries a non-null `tenant_id` foreign key to `tenants.Institution`.
2. Authenticated requests resolve the active tenant membership from `accounts` + `tenants`, never trusting client-supplied `tenant_id` headers without membership verification.
3. Django custom managers / queryset mixins will enforce `.for_tenant(tenant_id)` filtering at the service/repository layer.
4. Cross-tenant recruiter views require explicit institutional drive sharing and student consent records.
5. `services/agent-api` receives only tenant-scoped payloads for the active workflow and does not connect directly to PostgreSQL.
