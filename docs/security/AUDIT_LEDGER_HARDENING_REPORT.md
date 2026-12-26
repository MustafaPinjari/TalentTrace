# Audit Ledger Hardening Report (Phase 3)

**Components Audited & Hardened:** `services/core-api/audit/models.py`, `audit/serializers.py`, `audit/views.py`, `audit/tests.py`, `audit/postgres_triggers.sql`, `accounts/views.py`, `tenants/views.py`

---

## 1. Hardening Controls Implemented

1. **Monotonic Sequence Ordering & Concurrency Locking (`audit/models.py`):**
   - Added `sequence_number` (`PositiveBigIntegerField`) + composite index `(institution, sequence_number)`.
   - `AuditEvent.record()` executes inside `@transaction.atomic` and acquires `Institution.objects.select_for_update()` when supported by the database backend (PostgreSQL) so concurrent writes serialize per institution instead of forking `prev_event_hash`.
2. **ORM Immutability (`AuditEventManager`, `AuditEventQuerySet`, `AuditEvent`):**
   - Custom `AuditEventQuerySet` raises `ValidationError` on bulk `.update()` and `.delete()`.
   - `AuditEvent.save()` raises `ValidationError` on attempts to update existing rows; `AuditEvent.delete()` raises `ValidationError`.
3. **Cryptographic Chain Verification (`AuditEvent.verify_chain()`):**
   - Validates sequential `sequence_number` continuity (`1..N`), `prev_event_hash` genesis (`"0" * 64`) and linkage, plus canonical JSON SHA-256 recomputation over `institution_id`, `sequence_number`, `actor_id`, `actor_type`, `action`, `entity_type`, `entity_id`, `summary`, `payload`, and `prev_event_hash`.
4. **PostgreSQL Append-Only Database Triggers (`audit/postgres_triggers.sql`):**
   - Created `prevent_audit_event_mutation()` trigger SQL blocking `BEFORE UPDATE OR DELETE ON audit_event` inside PostgreSQL 16/19 (`NOT_IMPLEMENTED` in live DB until PostgreSQL role provisioning completes).
5. **Expanded Security-Sensitive Event Coverage (Zero Secret Leakage):**
   - Emits `account.login_succeeded`, `account.login_failed`, `account.logout` (for members), `membership.assigned`, `membership.updated`, `student.profile_updated`, `student.education_added`, `evidence.*`, `competency.claimed`, `assessment.*`, and `placement.*` — strictly excluding passwords, session IDs, and CSRF tokens.

---

## 2. Verification Summary

- `audit.tests.AuditHashChainTests.test_audit_hash_chain_orm_immutability_and_sql_tamper_detection`: **PASS** (SQLite test DB — verifies monotonic sequence, ORM `.save()`/`.delete()`/QuerySet `.update()`/`.delete()` blocks, and detection of raw SQL `UPDATE audit_event` tampering via `verify_chain()`).
- PostgreSQL trigger execution (`audit/postgres_triggers.sql`): **BLOCKED** pending host `talenttrace` DB provisioning.
