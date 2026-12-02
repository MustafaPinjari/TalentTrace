# Entity-Relationship Design

> **Status:** `accounts.User` is **Implemented** (`accounts/migrations/0001_initial.py`); remaining domain models are **Planned**.

![Database ER Diagram](../../assets/diagrams/database-er-diagram.svg)

## Logical Relationships

- **Institution (`tenants`) 1 → N Users & Memberships (`accounts`):** Users belong to one or more institutional tenants via membership records.
- **User (`accounts`) 1 → 1 StudentProfile (`students`):** Scoped by `tenant_id`.
- **StudentProfile (`students`) 1 → N EvidenceArtifact (`evidence`):** Stores repository links, project metadata, and certificate hashes.
- **StudentProfile (`students`) 1 → N SkillClaim (`competencies`):** Tracks skill proficiency, verification status, and linked evidence/assessments.
- **StudentProfile (`students`) 1 → N AssessmentRun (`assessments`):** Links practical challenge executions to verified competency outcomes.
- **Drive / Job (`placements`) + StudentProfile → PlacementDecision (`placements`):** Stores advisory AI scores alongside mandatory human approver identity (`approved_by_user_id`).
- **AuditEvent (`audit`):** Append-only, hash-chained ledger linked to `tenant_id` and `actor_id`.
