# TalentTrace — Authoritative State Transition Matrix

Every critical business entity enforces server-side state validation, tenant scoping, and atomic `select_for_update()` locking where concurrent actors can race.

---

## 1. SkillCompetency (`competencies.SkillCompetency.verification_state`)

| Current State | Allowed Next States | Authorized Actors | Prohibited / Guarded |
|---|---|---|---|
| `claimed` | `ai_inferred`, `assessment_pending`, `assessed`, `rejected`, `gap` | Student (claim/evidence), System (assignment), TPO | Cannot jump directly to `verified` (`400`, atomic rollback) |
| `ai_inferred` | `assessment_pending`, `assessed`, `pending_human_approval`, `rejected`, `gap` | System, TPO | AI (`actor_type='agent'`) & certificate uploads strictly prohibited from setting `verified` |
| `assessment_pending` | `assessed`, `failed`, `pending_human_approval`, `reassessment_required`, `expired` | System (submission/expiry), TPO | Student cannot overwrite verified/assessed claim (`409 Conflict`) |
| `assessed` | `pending_human_approval`, `verified`, `failed`, `rejected`, `reassessment_required` | Student (defense submission), TPO | Student blocked (`403`) from invoking `/review/` |
| `pending_human_approval` | `verified`, `rejected`, `reassessment_required`, `failed` | TPO (`competency.review` / `assessment.attempt.review`) | Recruiter/Student blocked (`403`) |
| `verified` | `expired`, `reassessment_required`, `rejected` | TPO | Re-claiming via `POST /competencies/` returns `409 Conflict` |
| `failed` / `rejected` | `reassessment_required`, `assessment_pending`, `pending_human_approval`, (`verified` from `failed` via TPO override) | TPO | Recruiter sees `verified` / `assessed` only |
| `expired` | `reassessment_required`, `assessment_pending` | TPO / System | Cannot jump straight to `verified` without reassessment/review |
| `reassessment_required` | `assessment_pending`, `assessed`, `pending_human_approval` | System / TPO | Auto-allocates new `REASSESSMENT` assignment |

---

## 2. AssessmentAttempt (`assessments.AssessmentAttempt.status`)

| Current State | Allowed Next States | Guard Conditions |
|---|---|---|
| `assigned` | `submitted`, `needs_work` | Submission checks `status == assigned` (`409` if duplicate) and `now <= expires_at` (`400` + transitions to `needs_work` if expired). Officer review blocked while `assigned` (`400`). |
| `submitted` | `passed`, `needs_work` | TPO only (`assessment.attempt.review`) under `select_for_update()`. `passed` triggers badge evaluation + competency verification + notification. |
| `passed` / `needs_work` | Reviewed outcome updated only by TPO | Re-submission blocked (`409`). |

---

## 3. DriveApplication (`placements.DriveApplication.human_decision`)

| Current State | Allowed Next States | Guard Conditions |
|---|---|---|
| *None* -> `pending` | `approved`, `rejected` | Creation requires `student.status == active` (`403`), `student.cgpa >= drive.min_cgpa` (`400`), `drive.status == open` (`404`). Uniqueness `(drive, student)` prevents duplicates. |
| `pending` | `approved`, `rejected` | TPO only (`placement.application.review`). Approving on a `closed` drive is blocked (`400`). |
| `approved` | `rejected`, `approved` | Recruiter only sees `approved` + `student.is_recruiter_visible=True`. |

---

## 4. InterviewRound (`placements.InterviewRound.status`)

| Current State | Allowed Next States | Guard Conditions |
|---|---|---|
| `scheduled` | `scheduled`, `rescheduled`, `completed`, `cancelled` | Creation requires `application.human_decision == approved`. Recruiters blocked (`403`) if `not student.is_recruiter_visible` or non-owned drive. |
| `rescheduled` | `rescheduled`, `completed`, `cancelled` | Notifications & JSON `history` recorded atomically. |
| `completed` | *(Terminal — none)* | Further `PATCH` rejected with `409 Conflict`. |
| `cancelled` | *(Terminal — none)* | Further `PATCH` rejected with `409 Conflict`. |

---

## 5. PlacementOffer (`placements.PlacementOffer.status`)

| Current State | Allowed Next States | Guard Conditions |
|---|---|---|
| `draft` | `pending_approval`, `released`, `withdrawn` | Duplicate active/accepted offers on the same `application` return `409 Conflict`. |
| `pending_approval` | `released`, `withdrawn` | Only TPO (`placement.application.review`) can `approve_and_release`. Recruiter offers start here. |
| `released` | `accepted`, `rejected`, `withdrawn` | Only owning Student can `accept` or `reject`. If `expires_at` has passed, attempt transitions offer to `withdrawn` and returns `400`. |
| `accepted` | *(Terminal — none)* | Cannot withdraw, re-accept, or re-release (`409 Conflict`). |
| `rejected` | *(Terminal — none)* | Cannot transition (`409 Conflict`). |
| `withdrawn` | *(Terminal — none)* | Cannot transition (`409 Conflict`). |

---

## 6. TenantSubscription & Webhook Lifecycle (`billing.TenantSubscription.status`)

| Trigger | Transition | Idempotency & Enforcement |
|---|---|---|
| Provisioning | -> `trial` | Starter limits (`250` students, `500` assessments/mo) enforced server-side. |
| Stripe `invoice.paid` | -> `active` | Deduplicated by `StripeWebhookEvent.event_id` after HMAC `Stripe-Signature` check. |
| Stripe `invoice.payment_failed` | -> `past_due` | Write quotas (`students`, `assessments`) return HTTP `402`. |
| Stripe `customer.subscription.deleted` | -> `canceled` | Write quotas return HTTP `402`. |
