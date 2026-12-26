# Privacy and Consent Architecture

> **Status:** `PLANNED` — policy design established prior to student, evidence, and recruiter dossier implementation.

## Data Minimization & Consent Controls (`PLANNED`)

1. **Explicit Recruiter Sharing Consent:** Student evidence profiles and competency dossiers will be shared with external recruiters only when the student opts into a drive or grants institutional sharing consent (currently, only `InstitutionMembership.is_recruiter_visible` scoping exists at the tenant membership layer).
2. **PII Minimization in AI Calls:** Before dispatching payloads from `services/core-api` to `services/agent-api`, unnecessary personal identifiers (emails, phone numbers, government IDs) will be stripped or pseudonymized.
3. **Institutional Data Ownership:** Each campus tenant governs retention and export policies for its cohort records.
4. **No Silent Scraping:** External repository integrations will rely strictly on student-authorized links or tokens.
