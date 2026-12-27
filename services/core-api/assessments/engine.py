"""Phase 3A/3B core engine: skill-claim assignment, cryptographic randomization, deterministic scoring, integrity, and signed runner dispatch."""

from __future__ import annotations

from datetime import timedelta
import hashlib
import hmac
import json
import secrets
import urllib.error
import urllib.request
import uuid
from typing import Any

from django.conf import settings
from django.utils import timezone

from competencies.models import SkillCompetency

from .models import (
    AssessmentAssignment,
    AssessmentAttempt,
    PracticalAssessment,
    QuestionBankItem,
)
from .plagiarism import analyze_python_similarity

_RNG = secrets.SystemRandom()


def render_parameterized_prompt(
    template_text: str,
    parameter_pool: dict[str, Any],
) -> tuple[str, dict[str, str]]:
    """Samples random parameters from parameter_pool without predictable ordering."""
    chosen: dict[str, str] = {}
    rendered = template_text
    if isinstance(parameter_pool, dict):
        for key, choices in parameter_pool.items():
            if isinstance(choices, list) and choices:
                val = str(_RNG.choice(choices))
            elif isinstance(choices, (str, int, float)):
                val = str(choices)
            else:
                continue
            chosen[str(key)] = val
            rendered = rendered.replace(f"{{{{{key}}}}}", val)
    return rendered, chosen


def ensure_assessment_for_skill(
    *,
    institution,
    target_skill: str,
    difficulty: str = "intermediate",
    created_by=None,
) -> PracticalAssessment | None:
    """Returns a matching active PracticalAssessment, or synthesizes a container when QuestionBank has items."""
    existing = (
        PracticalAssessment.objects.filter(
            institution=institution,
            is_active=True,
            target_skill__iexact=target_skill,
        )
        .order_by("-created_at")
        .first()
    )
    if existing:
        return existing

    has_bank = QuestionBankItem.objects.filter(
        institution=institution,
        is_active=True,
        skill_name__iexact=target_skill,
    ).exists()
    if not has_bank:
        return None

    return PracticalAssessment.objects.create(
        institution=institution,
        title=f"{target_skill} Practical Verification",
        target_skill=target_skill,
        difficulty=difficulty or "intermediate",
        prompt_spec=f"Randomized verification challenge for {target_skill} drawn from QuestionBank.",
        evaluation_rubric=[
            "Correctness & domain reasoning",
            "Security & tenant boundary handling",
            "Code Defense comprehension",
        ],
        created_by=created_by,
        is_active=True,
    )


def assign_challenge_for_skill(
    *,
    institution,
    student,
    user,
    competency: SkillCompetency | None = None,
    evidence_artifact=None,
    target_skill: str,
    trigger_reason: str = AssessmentAssignment.TriggerReason.SKILL_CLAIM,
    difficulty: str = "intermediate",
    created_by=None,
) -> AssessmentAssignment | None:
    """Auto-assigns a randomized challenge when active QuestionBank or PracticalAssessment items match."""
    skill_clean = (target_skill or "").strip()
    if not skill_clean:
        return None

    assessment = ensure_assessment_for_skill(
        institution=institution,
        target_skill=skill_clean,
        difficulty=difficulty,
        created_by=created_by,
    )
    if assessment is None:
        return None

    open_existing = AssessmentAssignment.objects.filter(
        institution=institution,
        student=student,
        target_skill__iexact=skill_clean,
        status__in=[
            AssessmentAssignment.Status.PENDING,
            AssessmentAssignment.Status.IN_PROGRESS,
        ],
    ).first()
    if open_existing:
        return open_existing

    assignment = AssessmentAssignment.objects.create(
        institution=institution,
        student=student,
        user=user,
        competency=competency,
        evidence_artifact=evidence_artifact,
        assessment=assessment,
        target_skill=skill_clean,
        difficulty=difficulty or "intermediate",
        question_count=3,
        time_limit_seconds=1200,
        max_attempts=3,
        trigger_reason=trigger_reason,
        status=AssessmentAssignment.Status.PENDING,
        due_at=timezone.now() + timedelta(days=7),
        created_by=created_by,
    )

    if (
        competency is not None
        and competency.verification_state
        in {
            SkillCompetency.VerificationState.CLAIMED,
            SkillCompetency.VerificationState.AI_INFERRED,
            SkillCompetency.VerificationState.REASSESSMENT_REQUIRED,
            SkillCompetency.VerificationState.GAP,
        }
    ):
        competency.transition_to(
            SkillCompetency.VerificationState.ASSESSMENT_PENDING,
            actor=created_by or user,
            actor_type="system",
            rationale=f"Assigned randomized verification assessment ({trigger_reason}) for '{skill_clean}'.",
            evidence_ids=[str(evidence_artifact.id)] if evidence_artifact else [],
        )
    return assignment


def generate_randomized_attempt_questions(
    *,
    institution,
    target_skill: str,
    difficulty: str = "intermediate",
    assessment: PracticalAssessment | None = None,
    count: int = 3,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], int]:
    """Cryptographically shuffles QuestionBankItems & instantiates parameters without leaking hidden tests."""
    bank_items = list(
        QuestionBankItem.objects.filter(
            institution=institution,
            is_active=True,
            skill_name__iexact=target_skill,
        )
    )
    preferred = [q for q in bank_items if q.difficulty == difficulty]
    others = [q for q in bank_items if q.difficulty != difficulty]
    _RNG.shuffle(preferred)
    _RNG.shuffle(others)
    selected_bank = (preferred + others)[: max(1, count)]

    student_questions: list[dict[str, Any]] = []
    hidden_tests: list[dict[str, Any]] = []
    total_time = 0

    for item in selected_bank:
        rendered_prompt, chosen_params = render_parameterized_prompt(
            item.prompt_template, item.parameter_pool
        )
        qid = str(item.id)
        total_time += int(item.time_limit_seconds or 600)
        student_questions.append(
            {
                "id": qid,
                "source": "question_bank",
                "version": item.version,
                "title": item.title,
                "subskill": item.subskill,
                "question_type": item.question_type,
                "difficulty": item.difficulty,
                "prompt": rendered_prompt,
                "sampled_parameters": chosen_params,
                "starter_code": item.starter_code,
                "evaluation_rubric": item.evaluation_rubric,
                "time_limit_seconds": item.time_limit_seconds,
                "max_marks": item.max_marks,
                "weight": float(item.weight),
            }
        )
        hidden_tests.append(
            {
                "question_id": qid,
                "question_type": item.question_type,
                "expected_outcomes": item.expected_outcomes,
                "hidden_test_suite": item.hidden_test_suite,
                "max_marks": item.max_marks,
                "weight": float(item.weight),
                "runtime": item.runtime,
            }
        )

    if not student_questions and assessment is not None:
        legacy_qs = list(assessment.questions.all())
        _RNG.shuffle(legacy_qs)
        for q in legacy_qs[: max(1, count)]:
            qid = str(q.id)
            total_time += 600
            student_questions.append(
                {
                    "id": qid,
                    "source": "assessment_question",
                    "version": 1,
                    "title": q.title,
                    "subskill": assessment.target_skill,
                    "question_type": q.question_type,
                    "difficulty": assessment.difficulty,
                    "prompt": q.prompt,
                    "sampled_parameters": {},
                    "starter_code": q.starter_code,
                    "evaluation_rubric": assessment.evaluation_rubric,
                    "time_limit_seconds": 600,
                    "max_marks": q.max_marks,
                    "weight": 1.0,
                }
            )
            hidden_tests.append(
                {
                    "question_id": qid,
                    "question_type": q.question_type,
                    "expected_outcomes": [],
                    "hidden_test_suite": {},
                    "max_marks": q.max_marks,
                    "weight": 1.0,
                    "runtime": "python-3.12",
                }
            )

    if not student_questions and assessment is not None:
        qid = str(assessment.id)
        total_time = 900
        student_questions.append(
            {
                "id": qid,
                "source": "practical_spec",
                "version": 1,
                "title": assessment.title,
                "subskill": assessment.target_skill,
                "question_type": "practical",
                "difficulty": assessment.difficulty,
                "prompt": assessment.prompt_spec,
                "sampled_parameters": {},
                "starter_code": "",
                "evaluation_rubric": assessment.evaluation_rubric,
                "time_limit_seconds": 900,
                "max_marks": 100,
                "weight": 1.0,
            }
        )
        hidden_tests.append(
            {
                "question_id": qid,
                "question_type": "practical",
                "expected_outcomes": [],
                "hidden_test_suite": {},
                "max_marks": 100,
                "weight": 1.0,
                "runtime": "text",
            }
        )

    return student_questions, hidden_tests, max(300, min(3600, total_time))


def score_attempt_deterministically(
    *,
    question_snapshot: list[dict[str, Any]],
    hidden_test_snapshot: list[dict[str, Any]],
    submitted_answers: dict[str, Any],
    submitted_code: str,
    runner_result: dict[str, Any] | None = None,
) -> tuple[int, dict[str, Any]]:
    """Computes weighted deterministic marks from non-coding outcomes and sandbox test pass rates."""
    hidden_map = {str(h.get("question_id")): h for h in hidden_test_snapshot}
    total_weighted_possible = 0.0
    total_weighted_earned = 0.0
    per_question: list[dict[str, Any]] = []

    for q in question_snapshot:
        qid = str(q.get("id", ""))
        max_marks = float(q.get("max_marks", 25) or 25)
        weight = float(q.get("weight", 1.0) or 1.0)
        q_type = str(q.get("question_type", "practical"))
        hidden = hidden_map.get(qid, {})
        expected = [str(x).lower() for x in hidden.get("expected_outcomes", []) if str(x).strip()]

        answer_text = str(submitted_answers.get(qid, "") or "").lower()
        code_blob = (submitted_code or "").lower()
        combined_text = f"{answer_text}\n{code_blob}"

        earned = 0.0
        method = "manual_rubric_pending"

        if q_type in {"coding", "sql_orm"} and runner_result and runner_result.get("tests_total", 0) > 0:
            ratio = float(runner_result["tests_passed"]) / float(runner_result["tests_total"])
            earned = round(max_marks * max(0.0, min(1.0, ratio)), 2)
            method = f"sandbox_tests ({runner_result['tests_passed']}/{runner_result['tests_total']})"
        elif expected:
            matched = [tok for tok in expected if tok in combined_text]
            ratio = len(matched) / len(expected)
            earned = round(max_marks * ratio, 2)
            method = f"deterministic_outcomes ({len(matched)}/{len(expected)})"
        elif combined_text.strip() and len(combined_text.strip()) >= 25:
            earned = round(max_marks * 0.5, 2)
            method = "submitted_awaiting_rubric_review"

        total_weighted_possible += max_marks * weight
        total_weighted_earned += earned * weight
        per_question.append(
            {
                "question_id": qid,
                "title": q.get("title", ""),
                "question_type": q_type,
                "earned_marks": earned,
                "max_marks": max_marks,
                "weight": weight,
                "scoring_method": method,
            }
        )

    score_100 = (
        round((total_weighted_earned / total_weighted_possible) * 100)
        if total_weighted_possible > 0
        else 0
    )
    return max(0, min(100, score_100)), {
        "weighted_score": max(0, min(100, score_100)),
        "per_question": per_question,
    }


def evaluate_integrity_signals(
    *,
    institution_id,
    attempt: AssessmentAttempt,
    submitted_code: str,
    telemetry: dict[str, Any],
) -> tuple[int, dict[str, Any], list[str], str]:
    """Combines AST plagiarism & disclosed behavioral telemetry into explainable advisory signals."""
    prior_qs = AssessmentAttempt.objects.filter(
        institution_id=institution_id,
        assessment_id=attempt.assessment_id,
    ).exclude(id=attempt.id)
    prior_list = [
        {"attempt_id": str(row.id), "code": row.submitted_code}
        for row in prior_qs[:50]
        if (row.submitted_code or "").strip()
    ]

    ref_templates: list[dict[str, str]] = []
    for h in attempt.hidden_test_snapshot or []:
        suite = h.get("hidden_test_suite") or {}
        ref = suite.get("reference_solution")
        if isinstance(ref, str) and ref.strip():
            ref_templates.append({"template_id": str(h.get("question_id", "ref")), "code": ref})

    plagiarism_report = analyze_python_similarity(
        target_code=submitted_code,
        prior_submissions=prior_list,
        reference_templates=ref_templates,
        advisory_threshold=75,
    )

    flags: list[str] = []
    if plagiarism_report.get("advisory_flag"):
        flags.append(
            f"AST structural similarity {plagiarism_report['max_similarity_percent']}% "
            "(advisory review only; never auto-rejected)."
        )

    paste_count = int(telemetry.get("paste_events_count", 0) or 0)
    largest_paste = int(telemetry.get("largest_paste_chars", 0) or 0)
    focus_switches = int(telemetry.get("focus_switches", 0) or 0)
    if largest_paste >= 250:
        flags.append(
            f"Large paste burst observed ({largest_paste} chars across {paste_count} event(s)); advisory signal only."
        )
    if focus_switches >= 6:
        flags.append(
            f"Frequent window focus changes ({focus_switches}); advisory signal only."
        )

    status_flag = "advisory_flag" if flags else "clean"
    return (
        int(plagiarism_report.get("max_similarity_percent", 0)),
        plagiarism_report,
        flags,
        status_flag,
    )


def sign_runner_payload(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hmac.new(
        settings.ASSESSMENT_RUNNER_SIGNING_KEY.encode("utf-8"),
        canonical,
        hashlib.sha256,
    ).hexdigest()


def verify_runner_signature(payload: dict[str, Any], signature: str) -> bool:
    if not signature:
        return False
    expected = sign_runner_payload(payload)
    return hmac.compare_digest(expected, signature.strip().lower())


def dispatch_to_assessment_runner(
    *,
    attempt: AssessmentAttempt,
    submitted_code: str,
    callback_url: str = "",
) -> tuple[uuid.UUID, dict[str, Any]]:
    """Dispatches signed job envelope matching assessment-job.schema.json to isolated assessment-runner."""
    job_id = uuid.uuid4()
    now = timezone.now()
    test_files: dict[str, str] = {"solution.py": submitted_code or "# empty submission\n"}

    hidden_test_code = ""
    for h in attempt.hidden_test_snapshot or []:
        suite = h.get("hidden_test_suite") or {}
        if isinstance(suite.get("unittest_code"), str) and suite["unittest_code"].strip():
            hidden_test_code = suite["unittest_code"]
            break
    if hidden_test_code:
        test_files["tests/test_hidden.py"] = hidden_test_code

    envelope = {
        "job_id": str(job_id),
        "tenant_id": str(attempt.institution_id),
        "assessment_id": str(attempt.assessment_id),
        "submission_id": str(attempt.id),
        "runtime": "python-3.12",
        "limits": {
            "timeout_seconds": 15,
            "memory_mb": 256,
            "cpu_cores": 0.5,
            "max_pids": 32,
            "network_enabled": False,
        },
        "entrypoint": "python -m unittest discover -s tests"
        if hidden_test_code
        else "python -m py_compile solution.py",
        "issued_at": now.isoformat(),
        "expires_at": (now + timedelta(minutes=5)).isoformat(),
    }
    signature = sign_runner_payload(envelope)
    runner_url = f"{settings.ASSESSMENT_RUNNER_BASE_URL.rstrip('/')}/api/v1/jobs/execute"
    body = json.dumps(
        {"envelope": envelope, "files": test_files, "callback_url": callback_url}
    ).encode("utf-8")
    req = urllib.request.Request(
        runner_url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "X-Runner-Signature": signature,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            parsed = json.loads(resp.read().decode("utf-8"))
            return job_id, parsed.get("result", parsed)
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        return job_id, {
            "job_id": str(job_id),
            "submission_id": str(attempt.id),
            "status": "runner_error",
            "duration_ms": 0,
            "tests_total": 0,
            "tests_passed": 0,
            "tests_failed": 0,
            "sanitized_summary": (
                f"Isolated assessment-runner unreachable ({exc}); awaiting sandbox runtime or officer review."
            ),
            "completed_at": timezone.now().isoformat(),
        }
