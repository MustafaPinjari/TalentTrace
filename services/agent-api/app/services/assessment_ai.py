"""AI-assisted randomized question generation and AST-grounded Code Defense services."""

from __future__ import annotations

import ast
import re
from typing import Any

from app.services.llm_provider import llm_provider

_UNSAFE_QUESTION_PATTERNS = re.compile(
    r"(rm\s+-rf|subprocess\.Popen\(['\"]sh|os\.system\(|/etc/shadow|HIDDEN_TEST)",
    re.IGNORECASE,
)


def _sanitize_question_item(raw: dict[str, Any], default_skill: str, default_diff: str) -> dict[str, Any] | None:
    title = str(raw.get("title", "")).strip()
    prompt = str(raw.get("prompt_template", "")).strip()
    if not title or not prompt:
        return None
    if _UNSAFE_QUESTION_PATTERNS.search(prompt) or _UNSAFE_QUESTION_PATTERNS.search(title):
        return None
    q_type = str(raw.get("question_type", "coding")).strip().lower()
    if q_type not in {"conceptual", "debugging", "coding", "sql_orm", "api_design", "security", "practical"}:
        q_type = "practical"
    diff = str(raw.get("difficulty", default_diff)).strip().lower()
    if diff not in {"beginner", "intermediate", "advanced"}:
        diff = default_diff
    return {
        "skill_name": str(raw.get("skill_name", default_skill)).strip() or default_skill,
        "subskill": str(raw.get("subskill", "")).strip(),
        "question_type": q_type,
        "difficulty": diff,
        "title": title[:200],
        "prompt_template": prompt,
        "parameter_pool": raw.get("parameter_pool") if isinstance(raw.get("parameter_pool"), dict) else {},
        "starter_code": str(raw.get("starter_code", "")),
        "expected_outcomes": raw.get("expected_outcomes") if isinstance(raw.get("expected_outcomes"), list) else [],
        "evaluation_rubric": raw.get("evaluation_rubric") if isinstance(raw.get("evaluation_rubric"), list) else [],
        "time_limit_seconds": max(120, min(3600, int(raw.get("time_limit_seconds", 600)))),
        "max_marks": max(5, min(100, int(raw.get("max_marks", 25)))),
        "safety_checked": True,
    }


def _deterministic_question_templates(
    skill_name: str,
    difficulty: str,
    count: int,
    question_types: list[str],
) -> list[dict[str, Any]]:
    skill_clean = skill_name.strip() or "Python"
    pool = [
        {
            "skill_name": skill_clean,
            "subskill": "Tenant Query Isolation & Performance",
            "question_type": "sql_orm",
            "difficulty": difficulty,
            "title": f"{skill_clean}: Eliminate N+1 Queries & Enforce Tenant Scope",
            "prompt_template": (
                "Implement `get_{{resource_plural}}(institution_id)` in {{skill_name}} so it loads "
                "all active `{{model_name}}` records with related `{{related_field}}` in <= 2 queries, "
                "scoped strictly to `institution_id`."
            ),
            "parameter_pool": {
                "resource_plural": ["applications", "submissions", "dossiers"],
                "model_name": ["DriveApplication", "EvidenceArtifact", "AssessmentAttempt"],
                "related_field": ["student__user", "reviewed_by", "assessment"],
                "skill_name": [skill_clean],
            },
            "starter_code": (
                "def get_scoped_records(queryset, institution_id):\n"
                "    # Enforce institution_id isolation and avoid N+1 queries\n"
                "    raise NotImplementedError\n"
            ),
            "expected_outcomes": ["institution_id", "select_related", "prefetch_related", "filter"],
            "evaluation_rubric": [
                "Filters strictly by institution_id",
                "Uses select_related or prefetch_related to prevent N+1 queries",
                "Never trusts client-supplied tenant IDs",
            ],
            "time_limit_seconds": 900,
            "max_marks": 40,
        },
        {
            "skill_name": skill_clean,
            "subskill": "Authorization & Edge-Case Handling",
            "question_type": "security",
            "difficulty": difficulty,
            "title": f"{skill_clean}: Prevent Cross-Tenant Object Access (IDOR)",
            "prompt_template": (
                "Review the endpoint `/api/v1/institutions/<institution_id>/{{endpoint_slug}}/<item_id>/`. "
                "Identify how an attacker might manipulate `{{vector}}` and write the server-side validation guard."
            ),
            "parameter_pool": {
                "endpoint_slug": ["offers", "interviews", "evidence"],
                "vector": ["X-Institution-Id header", "payload institution UUID", "direct object ID"],
            },
            "starter_code": "",
            "expected_outcomes": ["membership", "institution_id", "permission", "403"],
            "evaluation_rubric": [
                "Resolves institution membership strictly server-side from URL & authenticated user",
                "Calls object-level permission / tenant equality check before serialization",
            ],
            "time_limit_seconds": 480,
            "max_marks": 30,
        },
        {
            "skill_name": skill_clean,
            "subskill": "Debugging & Error Resilience",
            "question_type": "debugging",
            "difficulty": difficulty,
            "title": f"{skill_clean}: Diagnose Race Condition & Transaction Integrity",
            "prompt_template": (
                "Two concurrent requests update `{{entity_name}}` counter (`{{field_name}}`) simultaneously. "
                "Explain why read-then-write fails and fix it using atomic updates / row locking."
            ),
            "parameter_pool": {
                "entity_name": ["AuditEvent", "AssessmentAssignment", "PlacementDrive"],
                "field_name": ["sequence_number", "attempts_used", "seat_count"],
            },
            "starter_code": (
                "def increment_counter(model_cls, obj_id):\n"
                "    # Make increment race-safe inside a transaction\n"
                "    raise NotImplementedError\n"
            ),
            "expected_outcomes": ["transaction.atomic", "select_for_update", "F("],
            "evaluation_rubric": [
                "Wraps mutation in transaction.atomic",
                "Uses select_for_update or atomic F() expression",
            ],
            "time_limit_seconds": 600,
            "max_marks": 30,
        },
    ]

    if question_types:
        preferred = [q for q in pool if q["question_type"] in question_types]
        if preferred:
            pool = preferred + [q for q in pool if q not in preferred]

    results = []
    for raw in pool[: max(1, count)]:
        cleaned = _sanitize_question_item(raw, skill_clean, difficulty)
        if cleaned:
            results.append(cleaned)
    return results


def generate_skill_questions_payload(
    *,
    skill_name: str,
    difficulty: str = "intermediate",
    count: int = 3,
    question_types: list[str] | None = None,
    context_summary: str = "",
) -> dict[str, Any]:
    q_types = question_types or []
    llm_data, mode = llm_provider.complete_json(
        system_prompt=(
            "Generate reusable practical assessment questions for TalentTrace. "
            "Return JSON with key 'questions' (list of objects with keys: skill_name, subskill, "
            "question_type, difficulty, title, prompt_template, parameter_pool, starter_code, "
            "expected_outcomes, evaluation_rubric, time_limit_seconds, max_marks). "
            "NEVER disclose hidden test assertions or include destructive shell commands."
        ),
        user_prompt=(
            f"Skill: {skill_name}\nDifficulty: {difficulty}\nCount: {count}\n"
            f"Preferred Types: {q_types}\nContext: {context_summary}"
        ),
    )

    questions: list[dict[str, Any]] = []
    if llm_data and isinstance(llm_data.get("questions"), list):
        for item in llm_data["questions"]:
            if isinstance(item, dict):
                cleaned = _sanitize_question_item(item, skill_name, difficulty)
                if cleaned:
                    questions.append(cleaned)

    if not questions:
        mode = "deterministic_dev_adapter"
        questions = _deterministic_question_templates(skill_name, difficulty, count, q_types)

    return {
        "skill_name": skill_name,
        "difficulty": difficulty,
        "questions": questions[:count],
        **llm_provider.provider_metadata,
        "inference_mode": mode,
    }


def _extract_code_landmarks(submitted_code: str) -> list[dict[str, Any]]:
    """Inspects submitted Python code via AST to anchor Code Defense questions in real code lines."""
    src = (submitted_code or "").strip()
    if not src:
        return []

    landmarks: list[dict[str, Any]] = []
    lines = src.splitlines()
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return [
            {
                "code_reference": "Submitted code (syntax check fallback)",
                "focus_concept": "error_handling_and_structure",
                "question": "Walk through the intended control flow of your submission and how you would test edge cases.",
            }
        ]

    fn_names = [
        (node.name, node.lineno)
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]
    calls = [
        (
            node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", ""),
            getattr(node, "lineno", 1),
        )
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
    ]

    for call_name, lineno in calls:
        line_preview = lines[lineno - 1].strip() if 1 <= lineno <= len(lines) else call_name
        if call_name in {"select_related", "prefetch_related"}:
            landmarks.append(
                {
                    "code_reference": f"Line {lineno}: {line_preview[:100]}",
                    "focus_concept": "orm_query_optimization",
                    "question": f"Why did you choose `{call_name}()` on line {lineno} instead of the alternative ORM loader, and how does it affect SQL queries?",
                }
            )
        elif call_name in {"atomic", "select_for_update"}:
            landmarks.append(
                {
                    "code_reference": f"Line {lineno}: {line_preview[:100]}",
                    "focus_concept": "transaction_concurrency",
                    "question": f"What race condition or partial write could happen on line {lineno} if `{call_name}` were removed under concurrent traffic?",
                }
            )
        elif call_name in {"check_object_permissions", "get_verified_membership", "filter"}:
            landmarks.append(
                {
                    "code_reference": f"Line {lineno}: {line_preview[:100]}",
                    "focus_concept": "tenant_isolation_rbac",
                    "question": f"How does `{call_name}` on line {lineno} prevent cross-tenant or unauthorized object access?",
                }
            )

    if len(landmarks) < 3 and fn_names:
        fn_name, lineno = fn_names[0]
        landmarks.append(
            {
                "code_reference": f"Function `{fn_name}` (line {lineno})",
                "focus_concept": "edge_cases_and_failure_modes",
                "question": f"In `{fn_name}` (starting at line {lineno}), what happens if an expected record is missing or invalid input arrives?",
            }
        )

    if len(landmarks) < 2:
        landmarks.append(
            {
                "code_reference": "Overall implementation",
                "focus_concept": "testing_strategy",
                "question": "Which automated unit or API tests would you write to prove this implementation works reliably under invalid input and tenant isolation checks?",
            }
        )

    # Deduplicate by question text while preserving order
    seen: set[str] = set()
    unique: list[dict[str, Any]] = []
    for item in landmarks:
        if item["question"] not in seen:
            seen.add(item["question"])
            unique.append(item)
    return unique[:3]


def generate_code_defense_payload(
    *,
    target_skill: str,
    submitted_code: str,
    prompt_summary: str = "",
    count: int = 3,
) -> dict[str, Any]:
    landmarks = _extract_code_landmarks(submitted_code)
    llm_data, mode = llm_provider.complete_json(
        system_prompt=(
            "Generate 2-3 concise Code Defense follow-up questions anchored to specific lines/choices "
            "in the student's code. Return JSON with key 'questions' (list of objects with "
            "code_reference, focus_concept, question). Never test English grammar; focus solely on technical intent."
        ),
        user_prompt=(
            f"Skill: {target_skill}\nPrompt: {prompt_summary}\n"
            f"Submitted Code:\n{submitted_code[:4000]}"
        ),
    )

    questions: list[dict[str, Any]] = []
    if llm_data and isinstance(llm_data.get("questions"), list):
        for idx, item in enumerate(llm_data["questions"][:count], start=1):
            if isinstance(item, dict) and str(item.get("question", "")).strip():
                questions.append(
                    {
                        "id": f"def-{idx}",
                        "code_reference": str(item.get("code_reference", "Submission"))[:140],
                        "focus_concept": str(item.get("focus_concept", "architecture"))[:80],
                        "question": str(item["question"]).strip(),
                    }
                )

    if not questions:
        mode = "deterministic_dev_adapter"
        questions = [
            {
                "id": f"def-{idx}",
                "code_reference": item["code_reference"],
                "focus_concept": item["focus_concept"],
                "question": item["question"],
            }
            for idx, item in enumerate(landmarks[:count], start=1)
        ]

    return {
        "target_skill": target_skill,
        "questions": questions,
        **llm_provider.provider_metadata,
        "inference_mode": mode,
        "requires_human_review_for_flags": True,
    }


def evaluate_code_defense_payload(
    *,
    target_skill: str,
    questions: list[dict[str, Any]],
    answers: list[dict[str, Any]],
    submitted_code: str,
) -> dict[str, Any]:
    """Rubric-evaluates technical reasoning; never penalizes non-native English phrasing."""
    llm_data, mode = llm_provider.complete_json(
        system_prompt=(
            "Evaluate the student's technical reasoning in their Code Defense answers against "
            "their submitted code. Focus purely on technical understanding, NOT grammar, accent, or writing polish. "
            "Return JSON with keys: overall_score (0-100), recommendation ('clear' | 'human_review' | 'insufficient'), "
            "summary, per_question (list of {question_id, concept_understood, score, note})."
        ),
        user_prompt=(
            f"Skill: {target_skill}\nQuestions: {questions}\n"
            f"Answers: {answers}\nCode:\n{submitted_code[:3500]}"
        ),
    )

    if llm_data and isinstance(llm_data.get("overall_score"), (int, float)):
        score = max(0, min(100, int(llm_data["overall_score"])))
        rec = str(llm_data.get("recommendation", "human_review"))
        if rec not in {"clear", "human_review", "insufficient"}:
            rec = "human_review"
        return {
            "overall_score": score,
            "recommendation": rec,
            "summary": str(llm_data.get("summary", "")),
            "per_question": llm_data.get("per_question", []),
            **llm_provider.provider_metadata,
            "inference_mode": mode,
            "needs_human_review": rec != "clear",
        }

    # Deterministic technical concept evaluation (keyword/concept presence, never style/grammar)
    answer_map = {str(a.get("question_id", "")): str(a.get("answer", "")) for a in answers}
    concept_terms = {
        "orm_query_optimization": ["query", "queries", "join", "n+1", "foreign", "prefetch", "select_related", "sql"],
        "transaction_concurrency": ["race", "lock", "atomic", "rollback", "commit", "concurrent", "transaction"],
        "tenant_isolation_rbac": ["tenant", "institution", "permission", "unauthorized", "403", "cross", "isolation", "filter"],
        "edge_cases_and_failure_modes": ["null", "none", "404", "400", "error", "exception", "invalid", "missing", "validate"],
        "testing_strategy": ["test", "assert", "403", "200", "mock", "case", "tenant"],
    }

    per_q: list[dict[str, Any]] = []
    scores: list[int] = []
    for q in questions:
        qid = str(q.get("id", ""))
        focus = str(q.get("focus_concept", "edge_cases_and_failure_modes"))
        text = answer_map.get(qid, "").lower().strip()
        expected = concept_terms.get(focus, ["code", "data", "check", "error"])
        hits = [term for term in expected if term in text]
        if not text:
            q_score = 0
        elif len(hits) >= 2 or len(text) >= 45 and len(hits) >= 1:
            q_score = 85
        elif len(hits) == 1 or len(text) >= 25:
            q_score = 60
        else:
            q_score = 35
        scores.append(q_score)
        per_q.append(
            {
                "question_id": qid,
                "focus_concept": focus,
                "matched_concepts": hits,
                "score": q_score,
            }
        )

    avg = round(sum(scores) / max(len(scores), 1))
    rec = "clear" if avg >= 75 else "human_review" if avg >= 45 else "insufficient"
    return {
        "overall_score": avg,
        "recommendation": rec,
        "summary": (
            f"Evaluated {len(questions)} code-defense response(s) deterministically; "
            "human T&P review remains authoritative for borderline or flagged cases."
        ),
        "per_question": per_q,
        **llm_provider.provider_metadata,
        "inference_mode": "deterministic_dev_adapter",
        "telemetry": llm_provider.last_usage,
        "needs_human_review": rec != "clear",
    }


def generate_question_variation_payload(
    *,
    skill_name: str,
    base_title: str,
    base_prompt: str,
    difficulty: str = "intermediate",
    correlation_id: str = "",
) -> dict[str, Any]:
    """Produces a safe parameterized variation of an approved question without leaking hidden tests."""
    llm_data, mode = llm_provider.complete_json(
        system_prompt=(
            "Create a technical assessment question variation as JSON with keys: "
            "'title', 'prompt_template', 'parameter_pool', 'evaluation_rubric'."
        ),
        user_prompt=f"Skill={skill_name}, Difficulty={difficulty}, Base={base_title}: {base_prompt}",
        required_keys=["title", "prompt_template"],
        correlation_id=correlation_id,
    )
    if llm_data:
        return {
            "title": str(llm_data["title"])[:200],
            "prompt_template": str(llm_data["prompt_template"]),
            "parameter_pool": llm_data.get("parameter_pool", {}),
            "evaluation_rubric": llm_data.get("evaluation_rubric", []),
            **llm_provider.provider_metadata,
            "inference_mode": mode,
            "telemetry": llm_provider.last_usage,
        }
    return {
        "title": f"{base_title} (Variant)",
        "prompt_template": f"[{skill_name} · {difficulty}] {base_prompt} Variant focus: {{{{focus_constraint}}}}.",
        "parameter_pool": {
            "focus_constraint": ["strict tenant isolation", "constant SQL query count", "input validation"]
        },
        "evaluation_rubric": ["Correctness", "Tenant safety", "Edge cases"],
        **llm_provider.provider_metadata,
        "inference_mode": "deterministic_dev_adapter",
        "telemetry": llm_provider.last_usage,
    }


def generate_assessment_feedback_payload(
    *,
    target_skill: str,
    deterministic_score: int,
    submitted_notes: str,
    plagiarism_score: int = 0,
    correlation_id: str = "",
) -> dict[str, Any]:
    """Generates constructive, advisory formative feedback after an assessment submission."""
    llm_data, mode = llm_provider.complete_json(
        system_prompt=(
            "Provide concise technical feedback as JSON with keys: "
            "'strengths', 'improvement_areas', 'recommended_next_step'."
        ),
        user_prompt=(
            f"Skill={target_skill}, DeterministicScore={deterministic_score}/100, "
            f"ASTOverlap={plagiarism_score}%, Notes={submitted_notes[:1000]}"
        ),
        required_keys=["strengths", "improvement_areas", "recommended_next_step"],
        correlation_id=correlation_id,
    )
    if llm_data:
        return {
            "strengths": llm_data["strengths"],
            "improvement_areas": llm_data["improvement_areas"],
            "recommended_next_step": llm_data["recommended_next_step"],
            **llm_provider.provider_metadata,
            "inference_mode": mode,
            "telemetry": llm_provider.last_usage,
            "advisory_only": True,
        }
    return {
        "strengths": [
            f"Completed {target_skill} evaluation submission ({deterministic_score}/100 deterministic score)."
        ],
        "improvement_areas": [
            "Ensure explicit server-side institution_id filtering and parameterized boundary tests."
            if deterministic_score < 85
            else "Expand boundary concurrency and failure-mode test coverage."
        ],
        "recommended_next_step": "Complete Code Defense and await T&P Officer verification review.",
        **llm_provider.provider_metadata,
        "inference_mode": "deterministic_dev_adapter",
        "telemetry": llm_provider.last_usage,
        "advisory_only": True,
    }
