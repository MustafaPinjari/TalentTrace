# Entity-Relationship Design

> **Status Summary:** `accounts.User`, `tenants.Institution`, `tenants.InstitutionMembership`, and `tenants.InstitutionInvitation` are `IMPLEMENTED_AND_TESTED` (verified on SQLite test DB; PostgreSQL integration is `IMPLEMENTED_NOT_FULLY_VERIFIED`). All downstream domain entities (`students`, `evidence`, `competencies`, `placements`, `assessments`, `audit`) are `SCAFFOLDED` (empty `models.py` files) / `PLANNED`.

## Editable ER Diagram (Implemented vs. Planned)

```mermaid
erDiagram
    ACCOUNTS_USER ||--o{ TENANTS_INSTITUTION_MEMBERSHIP : "belongs via (IMPLEMENTED)"
    TENANTS_INSTITUTION ||--o{ TENANTS_INSTITUTION_MEMBERSHIP : "contains (IMPLEMENTED)"
    TENANTS_INSTITUTION ||--o{ TENANTS_INSTITUTION_INVITATION : "issues (IMPLEMENTED)"
    ACCOUNTS_USER ||--o{ TENANTS_INSTITUTION_INVITATION : "invites (IMPLEMENTED)"
    TENANTS_INSTITUTION ||--o{ STUDENTS_PROFILE : "scopes (PLANNED)"
    ACCOUNTS_USER ||--o| STUDENTS_PROFILE : "owns (PLANNED)"
    STUDENTS_PROFILE ||--o{ EVIDENCE_ARTIFACT : "submits (PLANNED)"
    STUDENTS_PROFILE ||--o{ COMPETENCIES_SKILL_CLAIM : "demonstrates (PLANNED)"
    STUDENTS_PROFILE ||--o{ ASSESSMENTS_RUN : "completes (PLANNED)"
    TENANTS_INSTITUTION ||--o{ AUDIT_EVENT : "logs (PLANNED)"
```

## Target Conceptual Architecture Diagram (Future Full Platform)

> Note: The SVG below depicts the **target full-platform ER design**, including planned `students`, `evidence`, `competencies`, `assessments`, `placements`, and `audit` tables that do not yet exist in Django migrations.

![Target Full-Platform ER Diagram](../../assets/diagrams/database-er-diagram.svg)

## Implemented Relationships (`accounts` & `tenants`)

- **`Institution` 1 → N `InstitutionMembership` N ← 1 `User`:** Enforces `uniq_institution_membership_user` (`institution`, `user`) while allowing one user to hold different `MembershipRole` values across multiple institutions.
- **`Institution` 1 → N `InstitutionInvitation`:** Tracks pending, accepted, revoked, and expired email invitations with SHA-256 `token_hash` and `expires_at`.
- **`TenantScopedModel` (abstract base class):** Defined in `tenants/models.py` for future domain models (`students`, `evidence`, `competencies`, `placements`, `assessments`, `audit`) so every tenant-owned record carries a mandatory `institution` FK and `TenantScopedQuerySet`.
