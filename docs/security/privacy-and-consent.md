# Privacy and Consent Architecture

> **Status:** **Planned** (policy design established prior to student/recruiter data implementation).

## Data Minimization & Consent Controls

1. **Explicit Recruiter Sharing Consent:** Student evidence profiles and competency dossiers are shared with external recruiters only when the student opts into a drive or grants institutional sharing consent.
2. **PII Minimization in AI Calls:** Before dispatching payloads from `services/core-api` to `services/agent-api`, unnecessary personal identifiers (emails, phone numbers, government IDs) are stripped or pseudonymized.
3. **Institutional Data Ownership:** Each campus tenant governs retention and export policies for its cohort records.
4. **No Silent Scraping:** External repository integrations rely strictly on student-authorized links or tokens.
