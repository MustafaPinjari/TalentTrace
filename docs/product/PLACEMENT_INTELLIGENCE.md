# Placement Intelligence & Explainable Matching

**Backend App:** `services/core-api/placements`  
**Orchestration Nodes:** `industry_intelligence`, `skill_gap_analysis`, `placement_operations`, `governance`

---

## 1. Evidence-Driven Placement Pipeline

1. **Job Description Intelligence (`POST /api/v1/placements/analyze-jd/`):** Recruiters and T&P Officers pass job descriptions through Agent 3 (`industry_intelligence`) to extract normalized skill requirements rather than arbitrary free-text screening.
2. **Drive Eligibility & Consent Boundaries (`PlacementDrive`):** Students apply cleanly to open campus drives. Recruiter visibility is gated by explicit opt-in (`StudentProfile.is_recruiter_visible = True`).
3. **Explainable Advisory Shortlisting (`POST /.../shortlist/`):** Agent 6 (`placement_operations`) evaluates **verified/assessed** skills (ignoring unverified claims and internal gaps) plus minimum CGPA thresholds to compute `ai_advisory_score` and structured explanations (`matched_verified_skills`, `missing_evidence`, `explanation`).
4. **Mandatory Human Decision Gate (`POST /.../decision/`):** `DriveAdvisoryShortlistView` never updates `human_decision`. Only a human `tp_officer` can approve or reject student eligibility (`HumanPlacementDecisionView`), emitting an immutable `AuditEvent`.
5. **Post-Approval Recruiter Shortlist:** Recruiters only inspect applications where `human_decision = "approved"` AND `student.is_recruiter_visible = True` on drives they own or have visibility into.
