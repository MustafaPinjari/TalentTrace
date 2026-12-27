# TalentTrace — Complete 4-Role End-to-End User Flow Matrix

**Verification Basis:** Executed against Django Core API (PostgreSQL 16 + SQLite), FastAPI Agent API, Next.js Web (`http://localhost:3000`), and Flutter Mobile (`apps/mobile`).

---

## 1. Role 1: Student Flow

| Step | Action | Platform Coverage | Backend Enforcement & Persistence | Final Status |
|---|---|---|---|---|
| 1 | Land on `/` editorial portal & navigate to `/login` | Web & Flutter | Public landing `/` + `/login`; zero credentials exposed | `PASS` |
| 2 | Authenticate via institutional email + password (optional TOTP/recovery code) | Web & Flutter | `POST /api/v1/accounts/login/` CSRF + `ScopedRateThrottle` (`15/min`) + MFA + `UserSession` + `AuditEvent` | `PASS` |
| 3 | Accept institutional invitation / resolve active institution | API (UI deferred to Admin invite flow) | `POST /api/v1/accounts/invitations/accept/` enforces PostgreSQL RLS email match + `InstitutionMembership` | `PASS` |
| 4 | Self-onboard StudentProfile or view academic dossier | Web & Flutter | `POST /students/onboard/`, `GET /students/me/` enforce billing quota & academic field immutability | `PASS` |
| 5 | Manage GitHub, portfolio, bio, career interests & recruiter consent toggle | Web & Flutter | `PATCH /students/me/` (`StudentProfileUpdateSerializer` blocks CGPA/department/status tampering) | `PASS` |
| 6 | Add, edit, and delete education history entries | Web | `GET/POST /students/me/education/`, `PATCH/DELETE /students/me/education/<id>/` | `PASS` |
| 7 | Submit evidence artifact (repository, project, certificate, internship) with attachment | Web & Flutter | `POST /evidence/` computes SHA-256, runs static malware/polyglot scan, stores `EvidenceRevision` | `PASS` |
| 8 | View/download own attachments or resubmit new version | Web & API | `POST /evidence/<id>/resubmit/` bumps version cleanly; quarantined files return HTTP `423` | `PASS` |
| 9 | Declare skill claim -> triggers randomized challenge without auto-verifying | Web & Flutter | `POST /competencies/` checks duplicate/verified conflict (`409`), assigns `AssessmentAssignment` | `PASS` |
| 10 | Upload certificate -> triggers verification challenge (never auto-verified) | Web & API | `POST /evidence/` creates `CERTIFICATE_UPLOAD` assignment & keeps skill `assessment_pending` | `PASS` |
| 11 | Start timed randomized assessment & receive prompt snapshot without hidden tests | Web & Flutter | `POST /assignments/<id>/start/` (`select_for_update`), increments quota meter, excludes `hidden_test_suite` | `PASS` |
| 12 | Submit code + answers within timer; receive AST plagiarism check & Code Defense | Web & Flutter | `POST /attempts/<id>/submit/` enforces `expires_at`, prevents double-submit (`409`), triggers runner & AST check | `PASS` |
| 13 | Submit Code Defense answers -> move competency to `pending_human_approval` | Web | `POST /attempts/<id>/defense/` calls Agent API evaluator & queues officer review | `PASS` |
| 14 | View skill gap explainability & learning path recommendations | Web & Flutter | `POST /competencies/skill-gap/` calls Agent API -> returns `what_is_missing`, `what_to_do`, `learning_path` | `PASS` |
| 15 | Appeal rejected/failed verification | Web | `POST /competencies/<id>/appeal/` updates `appeal_status=requested` + `CompetencyHistory` | `PASS` |
| 16 | Browse open placement drives, inspect CGPA/status eligibility & apply once | Web & Flutter | `POST /placements/drives/<id>/apply/` enforces `active` status, `min_cgpa`, and uniqueness | `PASS` |
| 17 | Track application decisions, interviews, and released offers | Web & Flutter | `GET /placements/applications/`, `/interviews/`, `/offers/` | `PASS` |
| 18 | Accept or decline released non-expired placement offer | Web & Flutter | `POST /placements/offers/<id>/action/` enforces expiry & terminal states; notifies offer creator | `PASS` |
| 19 | View badges & verify public credential URL `/verify/<code/>` | Web & Flutter | `GET /badges/`, `GET /api/v1/badges/verify/<code>/` (non-consented students return 404/privacy-safe) | `PASS` |
| 20 | Manage MFA/WebAuthn/Sessions, Notification Preferences, & Logout | Web & Flutter | `/accounts/mfa/*`, `/accounts/webauthn/*`, `/accounts/sessions/*`, `/notifications/preferences/`, `/accounts/logout/` | `PASS` |

---

## 2. Role 2: T&P Officer / Faculty Flow

| Step | Action | Platform Coverage | Backend Enforcement & Persistence | Final Status |
|---|---|---|---|---|
| 1 | Login -> T&P Officer Workspace (no Admin RBAC/Billing tabs exposed) | Web & Flutter | Server role `tp_officer`; `/dashboard/admin` blocked via client guard & backend RBAC `403` | `PASS` |
| 2 | View institutional readiness overview & cohort KPIs | Web & Flutter | `GET /dashboard/` real PG16 aggregate metrics | `PASS` |
| 3 | Manage academic departments & filtered/paginated student directory | Web & Flutter | `GET/POST /departments/`, `GET/POST /students/` | `PASS` |
| 4 | Update authoritative CGPA, department, graduation year, or standing | Web | `PATCH /students/<id>/` (`student.profile.manage`) records before/after `AuditEvent` | `PASS` |
| 5 | Run CSV dry-run validation + transactional bulk student import | Web | `POST /students/import/?dry_run=true|false` sanitizes CSV formulas & enforces row limits | `PASS` |
| 6 | Trigger AI evidence signal analysis & inspect advisory findings | Web | `POST /evidence/<id>/analyze/` updates `ai_confidence_score` without verifying | `PASS` |
| 7 | Approve or reject student evidence revisions cleanly | Web & Flutter | `POST /evidence/<id>/verify/` (`evidence.review`) transitions & audits decision | `PASS` |
| 8 | Inspect AST plagiarism / telemetry queue & clear or flag integrity status | Web | `POST /assessments/attempts/<id>/integrity/` (`assessment.review.integrity`) | `PASS` |
| 9 | Grade submitted assessment attempts (Pass / Needs Work / Reassessment) | Web & Flutter | `POST /assessments/attempts/<id>/review/` blocks unsubmitted attempts; awards badges & notifies student | `PASS` |
| 10 | Manage QuestionBank items & AI-assisted question generation | Web | `GET/POST /assessments/question-bank/`, `POST /assessments/question-bank/generate/` | `PASS` |
| 11 | Create/publish drives, run AI advisory shortlist, approve/reject eligibility | Web & Flutter | `POST /placements/drives/`, `/shortlist/`, `/applications/<id>/decision/` | `PASS` |
| 12 | Schedule interviews, approve/release recruiter offers & export CSV/XLSX reports | Web & Flutter | `/placements/interviews/`, `/offers/<id>/action/`, `/placements/reports/export/?export_format=xlsx` | `PASS` |

---

## 3. Role 3: Recruiter Flow

| Step | Action | Platform Coverage | Backend Enforcement & Persistence | Final Status |
|---|---|---|---|---|
| 1 | Login -> Recruiter Workspace (`403` blocked from private profiles, unverified evidence, internal skill gaps, audit logs) | Web & Flutter | `recruiter_filter` + RBAC permission codes strictly enforce consented + verified scope | `PASS` |
| 2 | View talent pool strictly limited to `is_recruiter_visible=True` & `status=active` | Web & Flutter | `GET /students/` returns zero non-consented or suspended/graduated students | `PASS` |
| 3 | Inspect consented candidate dossiers, verified badges & verified evidence | Web & Flutter | Cross-check `verified` evidence + human-approved applications only | `PASS` |
| 4 | Post placement drives & extract JD skills via Agent API | Web & Flutter | `POST /placements/drives/`, `POST /placements/analyze-jd/` (`min_cgpa` validated 0..10) | `PASS` |
| 5 | Edit/close ONLY self-created drives (`403` on other recruiters' drives) | Web & API | `PlacementDriveDetailView.patch` verifies `drive.created_by_id == request.user.id` | `PASS` |
| 6 | View ONLY T&P-approved applications (`403` on self-approving eligibility) | Web & Flutter | `recruiter_filter` + `placement.application.review` absent from Recruiter role | `PASS` |
| 7 | Schedule/complete/cancel interviews & issue `pending_approval` offers | Web & Flutter | Blocked immediately (`403`) if student withdraws consent (`is_recruiter_visible=False`) | `PASS` |

---

## 4. Role 4: University Administrator Flow

| Step | Action | Platform Coverage | Backend Enforcement & Persistence | Final Status |
|---|---|---|---|---|
| 1 | Login -> Admin Governance Workspace | Web & Flutter | `university_admin` role permissions strictly scoped to tenant | `PASS` |
| 2 | Manage institutional memberships with Last-Admin self-lockout prevention | Web & Flutter | `PATCH /memberships/<id>/` returns `409 Conflict` if demoting/deactivating last active admin | `PASS` |
| 3 | Issue token-hashed institutional invitations & inspect pending invites | API (UI backlog P2) | `GET/POST /invitations/` creates SHA-256 hashed single-use invitations | `PASS` |
| 4 | Configure OIDC / SAML 2.0 SSO providers & reconcile SIS/ERP rosters | Web | `POST /sso/providers/`, `POST /integrations/sis/reconcile/` | `PASS` |
| 5 | Inspect tamper-evident hash-chained audit ledger (`verify_chain`) | Web & Flutter | `GET /audit/` returns `chain_valid=True` + PG trigger blocks SQL `UPDATE`/`DELETE` | `PASS` |
| 6 | Monitor background job queue, dead-letter retry, billing quotas & badge governance | Web | `GET/POST /ops/jobs/`, `GET/PATCH /billing/`, `GET/PATCH /badges/definitions/` | `PASS` |
