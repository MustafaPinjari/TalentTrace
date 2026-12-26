# Data Dictionary

> **Status Summary:** `accounts_user`, `tenants_institution`, `tenants_institution_membership`, and `tenants_institution_invitation` are `IMPLEMENTED_AND_TESTED` (verified on SQLite test DB via `accounts/migrations/0001_initial.py`, `accounts/migrations/0002_*`, and `tenants/migrations/0001_initial.py`). PostgreSQL live migration is `IMPLEMENTED_NOT_FULLY_VERIFIED`. Remaining domain tables do not exist yet (`SCAFFOLDED` / `PLANNED`).

## Implemented Tables

### `accounts_user` (`accounts.User`)
| Column | Type | Constraints / Indexes | Description |
|---|---|---|---|
| `id` | `UUID` | Primary Key | Globally unique user identifier |
| `email` | `EmailField(254)` | Unique, Not Null | Primary login identifier (`USERNAME_FIELD`), normalized lowercase |
| `username` | `VarChar(150)` | Unique, Not Null | Inherited from `AbstractUser`; auto-generated (`<local>_<hex8>`) if omitted |
| `password` | `VarChar(128)` | Not Null | Django hashed password (`set_password`) |
| `first_name` / `last_name` | `VarChar(150)` | Blank allowed | Inherited optional name fields |
| `full_name` | `VarChar(255)` | Blank allowed | Display full name |
| `phone_number` | `VarChar(32)` | Blank allowed | Optional contact phone |
| `headline` | `VarChar(255)` | Blank allowed | Short profile headline |
| `role` | `VarChar(32)` | Choices, Default `student` | Account-level hint; authoritative per-institution roles live on `InstitutionMembership` |
| `is_active` | `Boolean` | Default `True` | Account activation status |
| `is_staff` / `is_superuser` | `Boolean` | Default `False` | Django Admin and superuser flags |
| `last_login` | `DateTime` | Nullable | Last session authentication timestamp |
| `date_joined` | `DateTime` | Default `timezone.now` | Account creation timestamp |
| `updated_at` | `DateTime` | `auto_now=True` | Last profile update timestamp |

### `tenants_institution` (`tenants.Institution`)
| Column | Type | Constraints / Indexes | Description |
|---|---|---|---|
| `id` | `UUID` | Primary Key | Tenant institution identifier |
| `name` | `VarChar(255)` | Not Null | Institution display name |
| `slug` | `SlugField(120)` | Unique, Not Null | URL-safe tenant slug |
| `code` | `VarChar(32)` | Unique, Not Null | Short uppercase institutional code |
| `domain` | `VarChar(255)` | Blank allowed | Optional institutional domain (lowercased on `clean()`) |
| `is_active` | `Boolean` | Default `True` | Tenant activation flag |
| `created_at` / `updated_at` | `DateTime` | Auto | Creation and update timestamps |

### `tenants_institution_membership` (`tenants.InstitutionMembership`)
| Column | Type | Constraints / Indexes | Description |
|---|---|---|---|
| `id` | `UUID` | Primary Key | Membership identifier |
| `institution_id` | `UUID FK` | Not Null, `CASCADE`, Unique with `user_id` (`uniq_institution_membership_user`) | Owning `Institution` |
| `user_id` | `UUID FK` | Not Null, `CASCADE`, Indexed (`idx_membership_user_active`) | Member `User` |
| `role` | `VarChar(32)` | Choices (`MembershipRole`), Indexed (`idx_membership_inst_role`) | `student`, `tp_officer`, `recruiter`, `university_admin` |
| `status` | `VarChar(24)` | Choices (`MembershipStatus`), Default `active` | `invited`, `active`, `inactive`, `revoked` |
| `is_active` | `Boolean` | Default `True`, Indexed | Active boolean (must be `False` when `status != 'active'`) |
| `is_recruiter_visible` | `Boolean` | Default `False` | Explicit opt-in flag for scoped recruiter directory visibility |
| `invited_by_id` | `UUID FK` | Nullable, `SET NULL` | Inviting `User` |
| `joined_at` | `DateTime` | Nullable | Populated automatically when active |
| `created_at` / `updated_at` | `DateTime` | Auto | Creation and update timestamps |

### `tenants_institution_invitation` (`tenants.InstitutionInvitation`)
| Column | Type | Constraints / Indexes | Description |
|---|---|---|---|
| `id` | `UUID` | Primary Key | Invitation identifier |
| `institution_id` | `UUID FK` | Not Null, `CASCADE`, Indexed (`idx_invitation_inst_email`) | Target `Institution` |
| `email` | `EmailField(254)` | Not Null, Indexed | Invited recipient email |
| `role` | `VarChar(32)` | Choices (`MembershipRole`) | Role assigned upon acceptance |
| `status` | `VarChar(24)` | Choices (`InvitationStatus`), Default `pending` | `pending`, `accepted`, `revoked`, `expired` |
| `token_hash` | `VarChar(64)` | Unique, Not Null | SHA-256 hex digest of single-use invitation token |
| `invited_by_id` | `UUID FK` | Nullable, `SET NULL` | Inviting `User` |
| `expires_at` | `DateTime` | Not Null | Expiration timestamp |
| `accepted_at` | `DateTime` | Nullable | Acceptance timestamp |
| `created_at` | `DateTime` | `auto_now_add=True` | Creation timestamp |

---

## Planned / Scaffolded Future Tables (`PLANNED`)

The following Django apps exist with empty `models.py` placeholders (`SCAFFOLDED`) and do not yet define database tables:
- `students` (planned `StudentProfile`)
- `evidence` (planned `EvidenceArtifact`)
- `competencies` (planned `SkillClaim`)
- `placements` (planned placement drives & decisions)
- `assessments` (planned practical assessment runs)
- `audit` (planned append-only `AuditEvent` ledger)
