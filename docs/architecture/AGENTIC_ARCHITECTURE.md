# TalentTrace Agentic Intelligence Architecture

**Service:** `services/agent-api` (`FastAPI 0.165` + `LangGraph 1.2`)  
**Authority Boundary:** Django `services/core-api` owns authentication, RBAC, consent, persistence, and final decisions. `services/agent-api` is **strictly advisory**.

---

## 1. Seven Specialized Agents

| Agent | Module (`services/agent-api/app/agents/`) | Primary Responsibility |
|---|---|---|
| **1. Evidence Intelligence** | `evidence_intelligence.py` | Extracts technical signals, evaluates artifact quality tier, detects missing metadata, and proposes advisory verification actions (`EvidenceAssessmentOutput`). |
| **2. Competency Verification** | `competency_verification.py` | Aligns extracted evidence signals with competency taxonomy, checks contradictions against self-claimed skills, computes advisory confidence, and sets `human_review_required = True`. |
| **3. Industry Intelligence** | `industry_intelligence.py` | Analyzes job descriptions and role titles to normalize demanded skills and produce structured demand summaries (`IndustryIntelligenceOutput`). |
| **4. Skill-Gap Analysis** | `skill_gap_analysis.py` | Contrasts **human-verified** skills against role requirements and produces structured `SkillGapDetailOutput` (*what is missing*, *why it matters*, *what to do*, *demonstrating evidence*). |
| **5. Personalized Learning** | `learning_path.py` | Translates verified gaps into actionable project and assessment milestones (`LearningMilestoneOutput`). |
| **6. Placement Operations** | `placement_operations.py` | Computes transparent advisory candidate match scores, matched verified skills, and missing evidence diagnostics while locking `final_decision_authority = "human_placement_officer"`. |
| **7. Governance** | `governance.py` | Validates `tenant_id` context, logs provenance/contradiction flags into `governance_flags`, records `execution_trace`, and enforces `requires_human_approval = True`. |

---

## 2. LLM Provider Abstraction & Honest Inference Disclosure

- Implemented in [llm_provider.py](../../services/agent-api/app/services/llm_provider.py) (`LLMProviderClient`) using `httpx` with bounded 8s timeout and up to 2 retries.
- Reads credentials solely from `LLM_API_KEY` / `LLM_MODEL` environment variables (never hardcoded).
- **Deterministic Development Adapter Disclosure:** When `LLM_API_KEY` is empty, `LLMProviderClient` runs structured deterministic rule adapters and explicitly labels all outputs `"inference_mode": "deterministic_dev_adapter"` across API responses, Core API records, and frontend UI badges. It never claims live LLM inference without valid provider credentials.
