# AI Governance & Responsible Agent Boundaries

**Governance Node:** `services/agent-api/app/agents/governance.py`  
**System-of-Record:** `services/core-api`

---

## 1. Core AI Governance Invariants

1. **No Autonomous Eligibility or Hiring Decisions:** Both LangGraph outputs (`requires_human_approval = True`, `final_decision_authority = "human_placement_officer"`) and Django models/views enforce human sign-off (`EvidenceVerifyView`, `AssessmentAttemptReviewView`, `HumanPlacementDecisionView`).
2. **Honest Inference Disclosure (`inference_mode`):** [llm_provider.py](../../services/agent-api/app/services/llm_provider.py) routes structured prompts to an OpenAI-compatible LLM only when `LLM_API_KEY` is configured via environment variables. Otherwise, responses explicitly advertise `"inference_mode": "deterministic_dev_adapter"`.
3. **Zero Privilege Inside Agent Service:** `services/agent-api` holds zero database credentials, never mutates PostgreSQL/SQLite tables directly, and executes inside request boundaries initiated and authorized by `services/core-api`.
4. **Provenance & Audit Logging:** Every AI evidence scan (`evidence.analyzed`) and advisory shortlist batch (`placement.advisory_shortlist_generated`) records an `AuditEvent` with `actor_type="agent"` in the institution's SHA-256 hash chain.
5. **Recruiter Privacy Shield:** Recruiters cannot trigger student skill-gap endpoints (`403 Forbidden`) and cannot access `claimed`, `ai_inferred`, or `gap` skill records.
