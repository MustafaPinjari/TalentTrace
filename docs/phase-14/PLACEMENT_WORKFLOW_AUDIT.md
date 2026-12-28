# Phase 14 Placement Business Logic & Concurrency Audit

**Audit Date:** 2026-12-28  
**Inspected Sources:** [placements/models.py](file:///C:/Users/mustafa/Desktop/TalentTrace/services/core-api/placements/models.py), [placements/views.py](file:///C:/Users/mustafa/Desktop/TalentTrace/services/core-api/placements/views.py), [placements/reports.py](file:///C:/Users/mustafa/Desktop/TalentTrace/services/core-api/placements/reports.py).

---

## 1. End-to-End Business Rule & Edge-Case Audit Matrix

| Business Scenario | Audited Behavior & Findings | Automated Verification |
|---|---|---|
| **Duplicate Drive Applications** | Enforced by DB `UniqueConstraint(fields=["drive", "student"])` plus idempotent view handling (`DriveApplyView.post` returns existing row `200`, never creating a second application). | Verified (`DriveApplication.objects.count() == 1` in `test_phase13_audit.py`). |
| **Ineligible Candidates** | Student below `drive.min_cgpa` (including newly onboarded student prior to TPO CGPA entry) or inactive profile rejected cleanly (`HTTP 400`). | Verified (`test_phase13_audit.py`, `test_phase14_audit.py`). |
| **Consent Withdrawal Mid-Flight** | Setting `is_recruiter_visible=False` immediately blocks Recruiter candidate discovery, interview scheduling/updates, offer creation/actions, and badge inspection (`HTTP 403`). | Verified (`test_phase13_audit.py`, `test_product_audit_fixes.py`). |
| **Interview Rescheduling & Cancellation** | `RESCHEDULED` updates `scheduled_at`, appends `history`, emits `AuditEvent`, and notifies candidate; `COMPLETED`/`CANCELLED` are strictly terminal (`HTTP 409` on subsequent edits). | Verified (`test_phase13_audit.py`, `test_product_audit_fixes.py`) + Web `Reschedule (+48h)` button. |
| **Concurrent Offer Creation Race** *(Fixed P14-03)* | Previously checked `.exists()` outside `transaction.atomic()` without row locks. **Fixed:** `PlacementOfferListCreateView.post` locks `DriveApplication` with `select_for_update(of=("self",))` inside `transaction.atomic()`. | Verified with concurrent `ThreadPoolExecutor` threads on PostgreSQL 16 (`[201, 409]`, exactly `1` `PlacementOffer` persisted). |
| **Unauthorized Offer Release** | Recruiter offers enter `pending_approval`; Recruiters & Students calling `approve_and_release` receive `HTTP 403`. Only TPO (`placement.application.review`) can release. | Verified (`placements/tests.py`, `test_phase14_audit.py`). |
| **Offer Expiry** | Student accepting past `expires_at` automatically transitions status to `withdrawn` (`system:expired`), writes `status_history`, and returns `HTTP 400`. | Verified (`test_phase13_audit.py`). |
| **Duplicate Acceptance & Multi-Offer Acceptance** *(Fixed P14-03)* | Previously allowed accepting offers on multiple drives simultaneously. **Fixed:** `PlacementOfferActionView.post` locks `StudentProfile` (`select_for_update`) and rejects (`HTTP 409`) re-accepting or accepting any second offer while another offer is `accepted`. | Verified (`test_phase14_audit.py`). |
| **Placement Outcome Correction** *(Fixed P14-03)* | Recruiters/Students cannot withdraw an `accepted` offer (`409`); authorized `TP_OFFICER` WITH mandatory non-empty `notes` can withdraw/correct an erroneous `accepted` offer (`AuditEvent` logged), re-enabling eligibility for subsequent offers. | Verified (`test_phase14_audit.py`). |
