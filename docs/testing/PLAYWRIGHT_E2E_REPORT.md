# Playwright E2E Verification Report (Phase 5)

**Browser Target:** Google Chrome (`headless: true`, local installed binary)  
**Test Suite:** [apps/web/e2e/talenttrace.spec.ts](../../apps/web/e2e/talenttrace.spec.ts)  
**Configuration:** [apps/web/playwright.config.ts](../../apps/web/playwright.config.ts)  
**Database Backing:** Isolated temporary SQLite database (`e2e_test_db.sqlite3`) via `config.settings_test`, migrated and seeded cleanly via `seed_demo`.

---

## 1. Execution Results

Command executed: `npx.cmd playwright test --reporter=list` (against live `core-api :8000`, `agent-api :8001`, and Next.js `:3000`)

- **Total Scenarios:** `6`
- **Passed:** `6` (`15.6s`)
- **Failed / Skipped:** `0`

| Scenario | Verified Controls | Result |
|---|---|---|
| **Authentication & Session Lifecycle** | Unauthenticated `/dashboard/student` redirects to login; invalid credentials show `Invalid email or password.`; valid login opens `/dashboard/student`; clearing session cookies redirects back to login; explicit `Sign out` invalidates `/dashboard/admin` access. | `PASS` |
| **Student Workspace & Route Guard** | Sidebar renders Student links and omits Admin `RBAC Policy Matrix`; navigating directly to `/dashboard/admin` triggers `403 · WORKSPACE ROLE MISMATCH` with safe recovery to `/dashboard/student`; live `Analyze Gaps` query renders readiness score. | `PASS` |
| **T&P Officer Workspace** | Redirects to `/dashboard/tpo`; renders institutional `Student Directory` (`Aarav Deshmukh`); `Evidence Review` exposes `Verify Artifact` and `Reject Artifact`. | `PASS` |
| **Recruiter Workspace & Consent Filter** | Redirects to `/dashboard/recruiter` with privacy banner; `Candidate Discovery` renders consented students (`Aarav Deshmukh`, `Rohan Kulkarni`) while excluding non-consented peer `Priya Nair`. | `PASS` |
| **University Admin Governance Separation** | Redirects to `/dashboard/admin`; `Evidence Review` operational control is absent; `RBAC Policy Matrix` loads live `/rbac/` matrix; `Audit Centre` confirms `SHA-256 Chain Valid`. | `PASS` |
| **Multi-Institution Context Switching** | `dual@quasar.edu` starts on `/dashboard/student` (`Quasar Institute of Technology`) and switches via `Select active institution` to `Zenith Institute of Engineering`, automatically updating route and context to `/dashboard/tpo`. | `PASS` |
