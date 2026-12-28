# Phase 13 Campus Pilot Acceptance Report (25-Step Lifecycle & Adversarial Validation)

**Date:** 2026-12-28  
**Automated Validation Suite:** [tenants/test_phase13_audit.py](file:///C:/Users/mustafa/Desktop/TalentTrace/services/core-api/tenants/test_phase13_audit.py) + live Playwright specs in [apps/web/e2e/](file:///C:/Users/mustafa/Desktop/TalentTrace/apps/web/e2e/)  
**Database Engine:** PostgreSQL `16.15` with `38 FORCE ROW LEVEL SECURITY` tables enabled and verified.

---

## 1. 25-Step End-to-End Campus Pilot Lifecycle Verification

All 25 steps execute sequentially inside `Phase13PilotAndAdversarialAuditTests.test_complete_25_step_campus_pilot_lifecycle` against PostgreSQL 16 (**PASS**):

1. **Institution Provisioning (`onboard_campus`)**: Multi-tenant campus `P13P` seeded with `113` achievement badge definitions.
2. **University Admin Setup**: Institutional admin created with scoped tenant membership (`university_admin`).
3. **Department Creation**: Active institutional `Department` (`CSE`) provisioned under DB RLS context.
4. **Invitation Issuance & Token Acceptance**: Admin generates single-use SHA-256-hashed invitation; Student redeems raw token via `POST /api/v1/accounts/invitations/accept/`.
5. **Student Onboarding & Institutional Academic Lock**: Student completes onboarding (`enrollment_number`, department, bio) while verified `cgpa` (`8.50`) is set exclusively by authorized T&P staff (`tp_officer`).
6. **Skill Claim Submission**: Student claims `PostgreSQL`; lifecycle stays strictly in `claimed` / `assessment_pending` (never pre-verified).
7. **Evidence Upload + Static Malware Gate + SHA-256**: Multipart PDF upload validated, scanned, and SHA-256 digested under tenant storage path.
8. **Immutable Evidence Revision Preservation**: Resubmission creates `v2` with updated SHA-256 while `EvidenceRevision` preserves `v1` artifact immutably.
9. **Evidence Intelligence Analysis**: T&P Officer triggers `POST .../evidence/{id}/analyze/` returning non-binding AI analysis & detected signals.
10. **Practical Assessment & Question Bank Setup**: Institution owns `PracticalAssessment` + parameterized `QuestionBankItem` with hidden rubric.
11. **Assignment & Attempt Start**: Student launches timed `AssessmentAssignment` via `POST .../start/`, generating randomized parameters.
12. **Code Submission + Runner Boundary + AST Plagiarism**: Student submits code + explanations via `POST .../submit/`; AST similarity & integrity flags recorded cleanly alongside sandbox envelope boundary.
13. **Code Defense Question Generation & Student Response**: Submitted solution produces targeted defense prompts; student answers via `POST .../defense/`.
14. **Human Evaluation Gate (T&P Officer)**: T&P Officer reviews attempt via `POST .../review/` (`status="passed"`, `score=92`) advancing competency to human-verified standing.
15. **Evidence Verification**: T&P Officer verifies `v2` evidence (`POST .../verify/`), finalizing proof chain.
16. **Server-Side Badge Evaluation**: Automatic & explicit badge engine awards verified credentials (`StudentBadgeAward` >= 1).
17. **Consent Privacy Default & Explicit Opt-In**: Student remains invisible to recruiters until `PATCH .../students/me/ {"is_recruiter_visible": true}`.
18. **Recruiter Discovery & Public Badge Verification**: Consented candidate appears in Recruiter directory (`GET .../students/`); public `GET .../badges/verify/{code}/` confirms `verified: true`.
19. **Placement Drive Creation & Student Application**: Recruiter creates `Acme Cloud` drive (`min_cgpa=6.50`); eligible student applies (`HTTP 201`).
20. **T&P Eligibility Decision**: T&P Officer approves candidate eligibility (`human_decision="approved"`).
21. **Interview Scheduling, Rescheduling & Completion**: Recruiter schedules Round 1, tests `status="rescheduled"` (`scheduled_at + 24h`), then submits technical score (`94`, `strong_yes`).
22. **Confidential Placement Offer Draft**: Recruiter creates `16 LPA` offer (`pending_approval`).
23. **T&P Offer Release Gate**: T&P Officer releases offer (`approve_and_release`), notifying student.
24. **Student Offer Acceptance**: Student accepts offer (`POST .../action/ {"action": "accept"}` -> `status="accepted"`).
25. **Outcomes Reporting, CSV/XLSX Export & Audit Trail**: `GET .../placements/reports/` reports `students_placed >= 1`, genuine CSV & OpenXML `.xlsx` downloads return `HTTP 200`, and immutable `AuditEvent` ledger captures >= 10 events.

---

## 2. Adversarial, Concurrency & Failure-Mode Verification (`Section 12`)

| Scenario Tested | Expected System Behavior | Verification Method & Outcome |
|---|---|---|
| **Duplicate Drive Application** | Idempotent prevention — never creates a second `DriveApplication` row (`count == 1`). | `test_section_12_...` (**PASS**) |
| **Unauthorized Cross-Tenant Access & Role Escalation** | Foreign institution API calls return `HTTP 403`; students self-reviewing competencies return `HTTP 403`; non-admin revoking badges returns `HTTP 403`. | `test_section_12_...` + Playwright E2E (**PASS**) |
| **Consent Withdrawal Mid-Flight** | Setting `is_recruiter_visible=false` immediately drops candidate from Recruiter discovery (`len == 0`) and returns `HTTP 403` on Recruiter interview/offer mutations. | `test_section_12_...` (**PASS**) |
| **Badge Revocation** | Admin revocation transitions award to `REVOKED`; tenant verify returns `HTTP 404` (`verified=false`) and global `/api/v1/badges/verify/{code}/` returns `HTTP 404` (`revoked=true`). | `test_section_12_...` (**PASS**) |
| **Expired Placement Offer** | Accepting an offer past `expires_at` auto-transitions status to `withdrawn` and returns `HTTP 400`. | `test_section_12_...` (**PASS**) |
| **Expired Subscription Period Quota Gate** | Active subscription past `current_period_end` denies writes cleanly (`expired=True`, **fixed in Phase 13**). | [billing/tests.py](file:///C:/Users/mustafa/Desktop/TalentTrace/services/core-api/billing/tests.py) (**PASS**) |
| **Duplicate Stripe Webhook Delivery** | Replaying identical `event_id` returns `deduplicated=True` idempotently; invalid HMAC signature returns `HTTP 403`. | [billing/tests.py](file:///C:/Users/mustafa/Desktop/TalentTrace/services/core-api/billing/tests.py) (**PASS**) |
| **UI Double-Submit Locks & Interview Reschedule** | Offer creation, interview complete/cancel, and new `Reschedule (+48h)` button lock via `busyKey` preventing duplicate submissions. | [Phase3SharedPanels.tsx](file:///C:/Users/mustafa/Desktop/TalentTrace/apps/web/src/features/placement/Phase3SharedPanels.tsx) + `next build` + Playwright (**PASS**) |
| **Session Expiry & Service Health Classification** | Expired/unauthenticated `/accounts/me/` (`403`/`401`) never falsely flips `CORE API · ONLINE` to offline; timeout classifies `DEGRADED`. | `health-status.spec.ts` (**3/3 PASS**) |
