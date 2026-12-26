# Competency Taxonomy & 3-Tier Verification Model

**Backend App:** `services/core-api/competencies`  
**Orchestration Nodes:** `evidence_intelligence`, `competency_verification`, `skill_gap_analysis`

---

## 1. Taxonomy Structure (`CompetencyTaxonomy`)

Each institution can standardize skills in `competencies_taxonomy` (`institution_id`, unique `skill_name`, `category`, `description`, `benchmark_criteria`). Submitted evidence artifacts and personal skill claims automatically bind to matching institutional taxonomy entries when present.

## 2. Separation of Claimed, AI-Inferred, and Human-Verified Competencies

| State | Model Fields | Authority Source | Recruiter Visible? |
|---|---|---|---|
| **Student-Claimed** (`claimed`) | `claimed_level`, `confidence_score = 25..35` | Authenticated Student | **No** (Hidden from recruiters) |
| **AI-Inferred Advisory** (`ai_inferred`) | `ai_inferred_level`, `ai_confidence_score`, `ai_rationale` | Agent 1 & Agent 2 (Advisory) | **No** (Must pass human review) |
| **Practical Assessed** (`assessed`) | Linked `AssessmentAttempt` | Practical Evaluation | Yes (when student consents) |
| **Human-Verified** (`verified`) | `verified_level`, `verified_by`, `confidence_score >= 85` | Human T&P Officer | Yes (strictly when student `is_recruiter_visible=True`) |
| **Identified Gap** (`gap`) | Target gap diagnosis | Agent 4 (`skill_gap_analysis`) | **No** (Strictly internal student/TPO diagnostic) |

## 3. Traceability

All state changes are appended to `CompetencyHistory` recording `previous_state`, `new_state`, `actor`, `actor_type`, `confidence_score`, `rationale`, and `evidence_ids`.
