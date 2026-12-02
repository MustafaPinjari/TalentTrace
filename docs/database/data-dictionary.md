# Data Dictionary

> **Status:** `accounts_user` is **Implemented**; remaining entities reflect the **Planned** schema across the scaffolded Django apps.

## Implemented Tables

### `accounts_user` (`accounts.User`)
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | Primary Key | Globally unique user identifier |
| `email` | Email / VarChar | Unique, Not Null | Primary login identifier (`USERNAME_FIELD`) |
| `username` | VarChar(150) | Unique, Not Null | Required Django username field |
| `role` | VarChar(32) | Choices, Default `student` | `student`, `placement_officer`, `recruiter`, `institution_admin` |
| `is_active` | Boolean | Default `True` | Account activation status |
| `is_staff` | Boolean | Default `False` | Django admin access flag |
| `date_joined` | Timestamp | Auto | Account creation timestamp |

## Planned Core Tables

- **`tenants_institution`:** `id (UUID PK)`, `slug`, `name`, `domain`, `status`, `created_at`
- **`students_profile`:** `id (UUID PK)`, `tenant_id (FK)`, `user_id (FK)`, `enrollment_no`, `branch`, `graduation_year`, `consent_flags`
- **`evidence_artifact`:** `id (UUID PK)`, `tenant_id (FK)`, `student_id (FK)`, `kind`, `source_uri`, `sha256_hash`, `verification_status`
- **`competencies_skill_claim`:** `id (UUID PK)`, `tenant_id (FK)`, `student_id (FK)`, `skill_code`, `proficiency_level`, `verification_state`, `confidence_score`
- **`placements_decision`:** `id (UUID PK)`, `tenant_id (FK)`, `drive_id (FK)`, `student_id (FK)`, `ai_advisory_score`, `decision_status`, `approved_by_user_id (FK)`, `decided_at`
- **`assessments_run`:** `id (UUID PK)`, `tenant_id (FK)`, `student_id (FK)`, `challenge_id`, `runner_job_id`, `status`, `score`
- **`audit_event`:** `id (UUID PK)`, `tenant_id (FK)`, `actor_id`, `actor_type`, `event_type`, `entity_ref`, `payload_json`, `prev_event_hash`, `event_hash`, `created_at`
