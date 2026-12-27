# AI Governance & Responsible Agent Boundaries

**Governance Node:** `services/agent-api/app/agents/governance.py`  
**System-of-Record:** `services/core-api`

---

## 1. Core AI Governance Invariants

1. **No Autonomous Verification or Hiring Decisions:** Both LangGraph outputs (`requires_human_approval = True`, `final_decision_authority = "human_placement_officer"`) and Django models/views enforce human sign-off (`EvidenceVerifyView`, `CompetencyReviewView`, `AssessmentAttemptReviewView`, `HumanPlacementDecisionView`). `SkillCompetency.transition_to()` explicitly forbids `actor_type` in `{"agent", "certificate"}` from marking a competency `verified`.
2. **Honest Inference Disclosure (`inference_mode`):** [llm_provider.py](../../services/agent-api/app/services/llm_provider.py) routes structured prompts to an OpenAI-compatible LLM (`LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`) with retry/backoff only when `LLM_API_KEY` is configured via environment variables. Otherwise, responses explicitly advertise `"inference_mode": "deterministic_dev_adapter"` and report `prompt_version`.
3. **Code Defense & AST Plagiarism Are Strictly Advisory:** AST structural similarity scores (`plagiarism_score`) and Code Defense evaluations (`POST /api/v1/orchestration/code-defense/{generate,evaluate}`) assist T&P Officers during review; no student is automatically rejected or banned by an AI or telemetry score alone.
4. **Zero Privilege Inside Agent Service:** `services/agent-api` holds zero database credentials, never mutates PostgreSQL/SQLite tables directly, and executes inside request boundaries initiated and authorized by `services/core-api`.
5. **Provenance & Audit Logging:** Every AI evidence scan (`evidence.analyzed`), skill transition (`CompetencyHistory`), and advisory shortlist batch (`placement.advisory_shortlist_generated`) records an `AuditEvent` in the institution's SHA-256 hash chain.
6. **Recruiter Privacy Shield:** Recruiters cannot trigger student skill-gap endpoints (`403 Forbidden`) and cannot access `claimed`, `ai_inferred`, `assessment_pending`, `pending_human_approval`, or `gap` skill records.
