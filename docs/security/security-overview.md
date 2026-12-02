# Security Overview

> **Status:** Environment-driven configuration, custom `accounts.User`, and service boundaries are **Implemented**; RBAC enforcement, cryptographic audit chaining, and sandboxed assessment execution are **Planned / Proposed architecture**.

![Security and Trust Boundaries](../../assets/diagrams/security-trust-boundaries.svg)

## Core Security Principles

1. **Zero Secrets in Source Control:** All API keys, Django secret keys, and database credentials live in untracked `.env` files with `.env.example` templates committed.
2. **Least-Privilege Service Separation:** Only `services/core-api` connects to PostgreSQL. `services/agent-api` and `services/assessment-runner` have zero direct database credentials.
3. **Tenant-Scoped Authorization:** Institutional data is partitioned by `tenant_id` and verified against user memberships (**Planned**).
4. **Prompt-Injection & Untrusted Artifact Defense:** Student code/documents are treated as untrusted data inputs during AI extraction and practical assessments.
5. **Tamper-Evident Auditability:** Critical state changes and placement approvals append hash-chained records to `audit` (**Planned**).
