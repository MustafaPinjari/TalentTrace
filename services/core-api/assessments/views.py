from datetime import timedelta
import hashlib
import uuid

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from audit.models import AuditEvent
from billing.service import check_quota, record_usage
from competencies.models import CompetencyHistory, CompetencyTaxonomy, SkillCompetency
from config.agent_client import call_agent_endpoint
from notifications.models import Notification
from notifications.service import dispatch_notification
from ops.queue import enqueue_job
from students.models import StudentProfile
from tenants.models import MembershipRole
from tenants.permissions import HasPermissionCode
from tenants.rls import db_tenant_context
from tenants.scoping import TenantScopedViewMixin

from .engine import (
    assign_challenge_for_skill,
    dispatch_to_assessment_runner,
    evaluate_integrity_signals,
    generate_randomized_attempt_questions,
    score_attempt_deterministically,
    verify_runner_signature,
)
from .models import (
    AssessmentAssignment,
    AssessmentAttempt,
    PracticalAssessment,
    QuestionBankItem,
)
from .serializers import (
    AssessmentAssignmentSerializer,
    AssessmentAttemptSerializer,
    AssessmentDefenseSubmitSerializer,
    AssessmentReviewSerializer,
    AssessmentSubmitSerializer,
    PracticalAssessmentCreateSerializer,
    PracticalAssessmentSerializer,
    QuestionBankItemSerializer,
)


class QuestionBankGenerateRequestSerializer(serializers.Serializer):
    skill_name = serializers.CharField(max_length=120)
    difficulty = serializers.ChoiceField(
        choices=QuestionBankItem.Difficulty.choices,
        default=QuestionBankItem.Difficulty.INTERMEDIATE,
    )
    count = serializers.IntegerField(min_value=1, max_value=6, default=3)
    save_to_bank = serializers.BooleanField(default=True)
    context_summary = serializers.CharField(required=False, allow_blank=True, default="")


class AssignmentCreateSerializer(serializers.Serializer):
    student_id = serializers.UUIDField()
    target_skill = serializers.CharField(max_length=120)
    difficulty = serializers.ChoiceField(
        choices=QuestionBankItem.Difficulty.choices,
        default=QuestionBankItem.Difficulty.INTERMEDIATE,
    )
    trigger_reason = serializers.ChoiceField(
        choices=AssessmentAssignment.TriggerReason.choices,
        default=AssessmentAssignment.TriggerReason.MANUAL,
    )


class IntegrityDecisionSerializer(serializers.Serializer):
    integrity_status = serializers.ChoiceField(
        choices=["clean", "advisory_flag", "human_reviewed", "cleared"]
    )
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class QuestionBankListCreateView(TenantScopedViewMixin, APIView):
    """Lists or creates institution-scoped versioned QuestionBank items (staff/admin only)."""

    permission_by_method = {
        "GET": "assessment.bank.view",
        "POST": "assessment.bank.manage",
    }
    permission_classes = [IsAuthenticated, HasPermissionCode]
    serializer_class = QuestionBankItemSerializer

    @extend_schema(
        operation_id="v1_question_bank_list",
        responses=QuestionBankItemSerializer(many=True),
    )
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        qs = QuestionBankItem.objects.filter(institution_id=membership.institution_id)
        skill = (request.query_params.get("skill") or "").strip()
        if skill:
            qs = qs.filter(skill_name__icontains=skill)
        difficulty = (request.query_params.get("difficulty") or "").strip()
        if difficulty:
            qs = qs.filter(difficulty=difficulty)
        active_only = (request.query_params.get("active_only") or "").lower()
        if active_only in {"1", "true"}:
            qs = qs.filter(is_active=True)
        return Response(self.serializer_class(qs[:100], many=True).data)

    @extend_schema(
        operation_id="v1_question_bank_create",
        request=QuestionBankItemSerializer,
        responses={201: QuestionBankItemSerializer},
    )
    def post(self, request, institution_id):
        membership = self.get_verified_membership()
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        item = serializer.save(
            institution=membership.institution,
            created_by=request.user,
        )
        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="assessment.question_bank_created",
            entity_type="QuestionBankItem",
            entity_id=str(item.id),
            summary=f"Added QuestionBank item '{item.title}' ({item.skill_name} · {item.difficulty})",
        )
        return Response(self.serializer_class(item).data, status=status.HTTP_201_CREATED)


class QuestionBankDetailView(TenantScopedViewMixin, APIView):
    """Updates, versions, or toggles active status on a QuestionBankItem."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("assessment.bank.manage")]
    serializer_class = QuestionBankItemSerializer

    @extend_schema(operation_id="v1_question_bank_update")
    def patch(self, request, institution_id, item_id):
        membership = self.get_verified_membership()
        item = get_object_or_404(
            QuestionBankItem,
            id=item_id,
            institution_id=membership.institution_id,
        )
        serializer = self.serializer_class(item, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        bump_version = bool(
            {"prompt_template", "expected_outcomes", "hidden_test_suite", "parameter_pool"}
            & set(request.data.keys())
        )
        updated = serializer.save(version=item.version + (1 if bump_version else 0))
        return Response(self.serializer_class(updated).data)


class QuestionBankGenerateView(TenantScopedViewMixin, APIView):
    """Uses LangGraph Agent API to draft taxonomy-linked parameterized questions cleanly."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("assessment.bank.manage")]

    @extend_schema(operation_id="v1_question_bank_generate")
    def post(self, request, institution_id):
        membership = self.get_verified_membership()
        req_ser = QuestionBankGenerateRequestSerializer(data=request.data)
        req_ser.is_valid(raise_exception=True)
        data = req_ser.validated_data

        agent_res = call_agent_endpoint(
            "/api/v1/orchestration/generate-questions",
            {
                "tenant_id": str(membership.institution_id),
                "skill_name": data["skill_name"],
                "difficulty": data["difficulty"],
                "count": data["count"],
                "context_summary": data["context_summary"],
            },
        )
        if agent_res is None:
            agent_res = {
                "skill_name": data["skill_name"],
                "difficulty": data["difficulty"],
                "inference_mode": "deterministic_dev_adapter",
                "questions": [
                    {
                        "skill_name": data["skill_name"],
                        "subskill": "Tenant Security & Query Optimization",
                        "question_type": "sql_orm",
                        "difficulty": data["difficulty"],
                        "title": f"{data['skill_name']}: Tenant-Scoped Query Optimization",
                        "prompt_template": (
                            f"Implement a tenant-scoped `{data['skill_name']}` handler for `{{{{entity}}}}` "
                            "that eliminates N+1 queries and validates `institution_id`."
                        ),
                        "parameter_pool": {"entity": ["StudentProfile", "EvidenceArtifact", "DriveApplication"]},
                        "starter_code": "def solve(queryset, institution_id):\n    raise NotImplementedError\n",
                        "expected_outcomes": ["institution_id", "select_related", "filter"],
                        "evaluation_rubric": ["Filters by institution_id", "Avoids N+1 queries"],
                        "time_limit_seconds": 600,
                        "max_marks": 30,
                    }
                ],
            }

        saved_items = []
        if data["save_to_bank"]:
            taxonomy = CompetencyTaxonomy.objects.filter(
                institution=membership.institution,
                skill_name__iexact=data["skill_name"],
            ).first()
            for q in agent_res.get("questions", []):
                created = QuestionBankItem.objects.create(
                    institution=membership.institution,
                    taxonomy_item=taxonomy,
                    skill_name=q.get("skill_name", data["skill_name"])[:120],
                    subskill=str(q.get("subskill", ""))[:120],
                    difficulty=q.get("difficulty", data["difficulty"]),
                    question_type=q.get("question_type", "practical"),
                    title=str(q.get("title", "Generated Question"))[:200],
                    prompt_template=str(q.get("prompt_template", "")),
                    parameter_pool=q.get("parameter_pool") or {},
                    starter_code=str(q.get("starter_code", "")),
                    expected_outcomes=q.get("expected_outcomes") or [],
                    evaluation_rubric=q.get("evaluation_rubric") or [],
                    time_limit_seconds=int(q.get("time_limit_seconds", 600)),
                    max_marks=int(q.get("max_marks", 25)),
                    created_by=request.user,
                )
                saved_items.append(created)
            AuditEvent.record(
                institution=membership.institution,
                actor=request.user,
                action="assessment.questions_ai_generated",
                entity_type="QuestionBankItem",
                entity_id=str(saved_items[0].id if saved_items else membership.institution_id),
                summary=f"Generated {len(saved_items)} QuestionBank item(s) for {data['skill_name']} ({agent_res.get('inference_mode')})",
            )

        return Response(
            {
                "inference_mode": agent_res.get("inference_mode", "deterministic_dev_adapter"),
                "generated_questions": agent_res.get("questions", []),
                "saved_items": QuestionBankItemSerializer(saved_items, many=True).data,
            },
            status=status.HTTP_201_CREATED if saved_items else status.HTTP_200_OK,
        )


class PracticalAssessmentListCreateView(TenantScopedViewMixin, APIView):
    """Lists active practical assessments or creates one (staff only)."""

    permission_by_method = {
        "GET": "assessment.view",
        "POST": "assessment.manage",
    }
    permission_classes = [IsAuthenticated, HasPermissionCode]
    serializer_class = PracticalAssessmentSerializer

    @extend_schema(
        operation_id="v1_assessments_list",
        responses=PracticalAssessmentSerializer(many=True),
    )
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        items = PracticalAssessment.objects.filter(
            institution_id=membership.institution_id,
            is_active=True,
        ).prefetch_related("questions")
        return Response(self.serializer_class(items, many=True).data)

    @extend_schema(
        operation_id="v1_assessments_create",
        request=PracticalAssessmentCreateSerializer,
        responses={201: PracticalAssessmentSerializer},
    )
    def post(self, request, institution_id):
        membership = self.get_verified_membership()
        serializer = PracticalAssessmentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        assessment = PracticalAssessment.objects.create(
            institution=membership.institution,
            created_by=request.user,
            **serializer.validated_data,
        )
        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="assessment.created",
            entity_type="PracticalAssessment",
            entity_id=str(assessment.id),
            summary=f"Created practical assessment: {assessment.title}",
        )
        return Response(
            self.serializer_class(assessment).data,
            status=status.HTTP_201_CREATED,
        )


class AssessmentAssignmentListCreateView(TenantScopedViewMixin, APIView):
    """Lists student/cohort verification assignments or manually assigns a skill challenge."""

    permission_by_method = {
        "GET": "assessment.view",
        "POST": "assessment.manage",
    }
    permission_classes = [IsAuthenticated, HasPermissionCode]
    serializer_class = AssessmentAssignmentSerializer
    recruiter_filter = {"student__is_recruiter_visible": True, "status": AssessmentAssignment.Status.COMPLETED}

    @extend_schema(
        operation_id="v1_assessment_assignments_list",
        responses=AssessmentAssignmentSerializer(many=True),
    )
    def get(self, request, institution_id):
        qs = AssessmentAssignment.objects.select_related("student", "student__user", "assessment")
        scoped = self.scope_queryset(qs)
        return Response(self.serializer_class(scoped, many=True).data)

    @extend_schema(operation_id="v1_assessment_assignments_create")
    def post(self, request, institution_id):
        membership = self.get_verified_membership()
        ser = AssignmentCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data

        student = get_object_or_404(
            StudentProfile,
            id=data["student_id"],
            institution_id=membership.institution_id,
        )
        comp = SkillCompetency.objects.filter(
            institution=membership.institution,
            student=student,
            skill_name__iexact=data["target_skill"],
        ).first()
        assignment = assign_challenge_for_skill(
            institution=membership.institution,
            student=student,
            user=student.user,
            competency=comp,
            target_skill=data["target_skill"],
            trigger_reason=data["trigger_reason"],
            difficulty=data["difficulty"],
            created_by=request.user,
        )
        if assignment is None:
            return Response(
                {"detail": f"No active QuestionBank or PracticalAssessment configured for '{data['target_skill']}'."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        dispatch_notification(
            institution=membership.institution,
            recipient=student.user,
            category=Notification.Category.ASSESSMENT,
            title=f"Assessment Assigned: {assignment.target_skill}",
            body=f"Complete your randomized {assignment.target_skill} practical challenge ({assignment.max_attempts} attempt(s) max).",
            entity_type="AssessmentAssignment",
            entity_id=str(assignment.id),
            idempotency_key=f"assign:{assignment.id}:{assignment.attempts_used}",
        )
        return Response(self.serializer_class(assignment).data, status=status.HTTP_201_CREATED)


class AssessmentStartView(TenantScopedViewMixin, APIView):
    """Starts a cryptographically randomized timed AssessmentAttempt for a student."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("assessment.attempt.submit")]
    serializer_class = AssessmentAttemptSerializer

    @extend_schema(
        operation_id="v1_assessment_assignment_start",
        request=None,
        responses=AssessmentAttemptSerializer,
    )
    def post(self, request, institution_id, assignment_id):
        membership = self.get_verified_membership()
        if membership.role != MembershipRole.STUDENT:
            raise PermissionDenied("Only student members can start assigned assessments.")

        student = get_object_or_404(
            StudentProfile, institution_id=membership.institution_id, user=request.user
        )
        now = timezone.now()
        with transaction.atomic():
            assignment = get_object_or_404(
                AssessmentAssignment.objects.select_for_update(of=("self",)).select_related("assessment"),
                id=assignment_id,
                institution_id=membership.institution_id,
                student=student,
            )
            if assignment.due_at and now > assignment.due_at:
                assignment.status = AssessmentAssignment.Status.EXPIRED
                assignment.save(update_fields=["status", "updated_at"])
                return Response(
                    {"detail": "This assessment assignment window has expired; request reassessment from your T&P Officer."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            existing_open = AssessmentAttempt.objects.select_for_update(of=("self",)).filter(
                institution_id=membership.institution_id,
                assignment=assignment,
                status=AssessmentAttempt.Status.ASSIGNED,
            ).first()
            if existing_open:
                if existing_open.expires_at and now > existing_open.expires_at:
                    existing_open.status = AssessmentAttempt.Status.NEEDS_WORK
                    existing_open.evaluator_notes = "Attempt timer expired before submission."
                    existing_open.save(update_fields=["status", "evaluator_notes", "updated_at"])
                else:
                    return Response(
                        self.serializer_class(existing_open, context={"viewer_role": membership.role}).data
                    )

            if assignment.attempts_used >= assignment.max_attempts:
                assignment.status = AssessmentAssignment.Status.EXPIRED
                assignment.save(update_fields=["status", "updated_at"])
                return Response(
                    {"detail": f"Maximum attempt limit ({assignment.max_attempts}) reached for this assignment."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            quota_ok, quota_meta = check_quota(membership.institution, "assessments", increment=1)
            if not quota_ok:
                return Response(
                    {"detail": quota_meta["reason"], "quota": quota_meta},
                    status=402,
                )

            assessment = assignment.assessment
            if assessment is None:
                return Response(
                    {"detail": "Assignment has no linked assessment configuration."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            student_qs, hidden_qs, total_time = generate_randomized_attempt_questions(
                institution=membership.institution,
                target_skill=assignment.target_skill,
                difficulty=assignment.difficulty,
                assessment=assessment,
                count=assignment.question_count,
            )
            attempt_num = assignment.attempts_used + 1
            assignment.attempts_used = attempt_num
            assignment.status = AssessmentAssignment.Status.IN_PROGRESS
            assignment.time_limit_seconds = total_time
            assignment.save(update_fields=["attempts_used", "status", "time_limit_seconds", "updated_at"])

            attempt = AssessmentAttempt.objects.create(
                institution=membership.institution,
                assignment=assignment,
                assessment=assessment,
                user=request.user,
                student=student,
                attempt_number=attempt_num,
                config_version="v2-randomized-bank",
                question_snapshot=student_qs,
                hidden_test_snapshot=hidden_qs,
                time_limit_seconds=total_time,
                started_at=now,
                expires_at=now + timedelta(seconds=total_time),
                execution_mode="randomized_hybrid",
                status=AssessmentAttempt.Status.ASSIGNED,
            )
            record_usage(membership.institution, "assessments", delta=1, reference_id=str(attempt.id))
            AuditEvent.record(
                institution=membership.institution,
                actor=request.user,
                action="assessment.started",
                entity_type="AssessmentAttempt",
                entity_id=str(attempt.id),
                summary=f"Started randomized attempt #{attempt_num} for '{assignment.target_skill}'",
            )
        return Response(
            self.serializer_class(attempt, context={"viewer_role": membership.role}).data,
            status=status.HTTP_201_CREATED,
        )


def _finalize_submission_pipeline(
    *,
    attempt: AssessmentAttempt,
    membership,
    request_user,
    submitted_code: str,
    submission_url: str,
    submission_notes: str,
    submitted_answers: dict,
    telemetry: dict,
) -> AssessmentAttempt:
    t0 = timezone.now()
    canonical_blob = f"{submitted_code}\n{submission_notes}\n{submitted_answers}"
    sha256 = hashlib.sha256(canonical_blob.encode("utf-8")).hexdigest()

    plagiarism_pct, plagiarism_report, flags, integrity_stat = evaluate_integrity_signals(
        institution_id=membership.institution_id,
        attempt=attempt,
        submitted_code=submitted_code,
        telemetry=telemetry,
    )

    runner_job_id = None
    runner_res: dict = {}
    has_coding = bool((submitted_code or "").strip())
    if has_coding:
        runner_job_id, runner_res = dispatch_to_assessment_runner(
            attempt=attempt,
            submitted_code=submitted_code,
        )

    score, breakdown = score_attempt_deterministically(
        question_snapshot=attempt.question_snapshot,
        hidden_test_snapshot=attempt.hidden_test_snapshot,
        submitted_answers=submitted_answers,
        submitted_code=submitted_code,
        runner_result=runner_res if runner_res else None,
    )

    defense_questions = []
    if has_coding:
        def_res = call_agent_endpoint(
            "/api/v1/orchestration/code-defense/generate",
            {
                "tenant_id": str(membership.institution_id),
                "target_skill": attempt.assessment.target_skill,
                "submitted_code": submitted_code,
                "prompt_summary": attempt.assessment.prompt_spec,
                "count": 3,
            },
        )
        if def_res and isinstance(def_res.get("questions"), list):
            defense_questions = def_res["questions"]
        else:
            defense_questions = [
                {
                    "id": "def-1",
                    "code_reference": "Submitted solution",
                    "focus_concept": "tenant_isolation_rbac",
                    "question": "Explain how your code enforces institutional tenant isolation and handles invalid input.",
                },
                {
                    "id": "def-2",
                    "code_reference": "Submitted solution",
                    "focus_concept": "edge_cases_and_failure_modes",
                    "question": "What automated test cases prove your implementation handles edge cases reliably?",
                },
            ]

    attempt.submission_url = submission_url
    attempt.submission_notes = submission_notes
    attempt.submitted_code = submitted_code
    attempt.submitted_answers = submitted_answers
    attempt.submission_sha256 = sha256
    attempt.execution_mode = (
        runner_res.get("status", "deterministic_scored")
        if has_coding
        else "deterministic_scored"
    )
    attempt.environment_version = "python-3.12-sandbox-contract-v1"
    attempt.duration_ms = int(runner_res.get("duration_ms", 0) or 0)
    attempt.deterministic_score = score
    attempt.weighted_breakdown = breakdown
    attempt.score = score
    attempt.runner_job_id = runner_job_id
    attempt.runner_result = runner_res
    attempt.plagiarism_score = plagiarism_pct
    attempt.plagiarism_signals = plagiarism_report
    attempt.integrity_telemetry = {**telemetry, "telemetry_disclosed": True}
    attempt.integrity_flags = flags
    attempt.integrity_status = integrity_stat
    attempt.code_defense_questions = defense_questions
    attempt.status = AssessmentAttempt.Status.SUBMITTED
    attempt.submitted_at = t0
    attempt.save()

    if attempt.assignment_id:
        assignment = attempt.assignment
        assignment.status = AssessmentAssignment.Status.COMPLETED
        assignment.save(update_fields=["status", "updated_at"])

    # Advance competency from claimed / assessment_pending -> assessed or pending_human_approval (NEVER verified!)
    comp = SkillCompetency.objects.filter(
        institution_id=membership.institution_id,
        student=attempt.student,
        skill_name__iexact=attempt.assessment.target_skill,
    ).first()
    if comp:
        comp.last_assessment_attempt = attempt
        comp.save(update_fields=["last_assessment_attempt", "updated_at"])
        next_state = (
            SkillCompetency.VerificationState.ASSESSED
            if has_coding and defense_questions
            else SkillCompetency.VerificationState.PENDING_HUMAN_APPROVAL
        )
        if comp.verification_state in {
            SkillCompetency.VerificationState.CLAIMED,
            SkillCompetency.VerificationState.AI_INFERRED,
            SkillCompetency.VerificationState.ASSESSMENT_PENDING,
            SkillCompetency.VerificationState.REASSESSMENT_REQUIRED,
        }:
            comp.transition_to(
                next_state,
                actor=request_user,
                actor_type="system",
                confidence_score=score,
                rationale=(
                    f"Completed attempt #{attempt.attempt_number} for '{attempt.assessment.title}' "
                    f"(deterministic score {score}/100; integrity {integrity_stat})."
                ),
            )

    AuditEvent.record(
        institution=membership.institution,
        actor=request_user,
        action="assessment.submitted",
        entity_type="AssessmentAttempt",
        entity_id=str(attempt.id),
        summary=f"Submitted attempt #{attempt.attempt_number} for '{attempt.assessment.title}' (score {score}/100)",
        payload={
            "submission_sha256": sha256,
            "plagiarism_score": plagiarism_pct,
            "integrity_status": integrity_stat,
        },
    )
    return attempt


class AssessmentAttemptListCreateView(TenantScopedViewMixin, APIView):
    """Lists role-scoped assessment attempts or submits a direct/legacy assessment solution."""

    permission_by_method = {
        "GET": "assessment.view",
        "POST": "assessment.attempt.submit",
    }
    permission_classes = [IsAuthenticated, HasPermissionCode]
    serializer_class = AssessmentAttemptSerializer
    recruiter_filter = {
        "student__is_recruiter_visible": True,
        "status": AssessmentAttempt.Status.PASSED,
    }

    @extend_schema(
        operation_id="v1_assessment_attempts_list",
        responses=AssessmentAttemptSerializer(many=True),
    )
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        qs = AssessmentAttempt.objects.select_related(
            "assessment", "student", "student__user", "reviewed_by", "assignment"
        )
        scoped = self.scope_queryset(qs)
        return Response(
            self.serializer_class(
                scoped, many=True, context={"viewer_role": membership.role}
            ).data
        )

    @extend_schema(
        operation_id="v1_assessment_attempts_submit",
        request=AssessmentSubmitSerializer,
        responses={201: AssessmentAttemptSerializer},
    )
    def post(self, request, institution_id):
        membership = self.get_verified_membership()
        if membership.role != MembershipRole.STUDENT:
            return Response(
                {"detail": "Only student members can submit assessment attempts."},
                status=status.HTTP_403_FORBIDDEN,
            )
        student = get_object_or_404(
            StudentProfile, institution_id=membership.institution_id, user=request.user
        )
        serializer = AssessmentSubmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        if not data.get("assessment_id"):
            return Response(
                {"detail": "assessment_id is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        assessment = get_object_or_404(
            PracticalAssessment,
            id=data["assessment_id"],
            institution_id=membership.institution_id,
            is_active=True,
        )
        student_qs, hidden_qs, total_time = generate_randomized_attempt_questions(
            institution=membership.institution,
            target_skill=assessment.target_skill,
            difficulty=assessment.difficulty,
            assessment=assessment,
            count=3,
        )
        attempt = AssessmentAttempt.objects.create(
            institution=membership.institution,
            assessment=assessment,
            user=request.user,
            student=student,
            question_snapshot=student_qs,
            hidden_test_snapshot=hidden_qs,
            time_limit_seconds=total_time,
            started_at=timezone.now(),
            status=AssessmentAttempt.Status.ASSIGNED,
        )
        attempt = _finalize_submission_pipeline(
            attempt=attempt,
            membership=membership,
            request_user=request.user,
            submitted_code=data.get("submitted_code", ""),
            submission_url=data.get("submission_url", ""),
            submission_notes=data.get("submission_notes", ""),
            submitted_answers=data.get("submitted_answers", {}),
            telemetry=data.get("integrity_telemetry", {}),
        )
        return Response(
            self.serializer_class(attempt, context={"viewer_role": membership.role}).data,
            status=status.HTTP_201_CREATED,
        )


class AssessmentAttemptSubmitView(TenantScopedViewMixin, APIView):
    """Submits answers & code for an already-started randomized AssessmentAttempt."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("assessment.attempt.submit")]
    serializer_class = AssessmentAttemptSerializer

    @extend_schema(
        operation_id="v1_assessment_attempt_submit_existing",
        request=AssessmentSubmitSerializer,
        responses=AssessmentAttemptSerializer,
    )
    def post(self, request, institution_id, attempt_id):
        membership = self.get_verified_membership()
        if membership.role != MembershipRole.STUDENT:
            raise PermissionDenied("Only student members can submit attempts.")
        student = get_object_or_404(
            StudentProfile, institution_id=membership.institution_id, user=request.user
        )
        serializer = AssessmentSubmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        with transaction.atomic():
            attempt = get_object_or_404(
                AssessmentAttempt.objects.select_for_update(of=("self",)).select_related("assessment", "assignment"),
                id=attempt_id,
                institution_id=membership.institution_id,
                student=student,
            )
            if attempt.status != AssessmentAttempt.Status.ASSIGNED:
                return Response(
                    {"detail": "This assessment attempt has already been submitted."},
                    status=status.HTTP_409_CONFLICT,
                )
            if attempt.expires_at and timezone.now() > attempt.expires_at:
                attempt.status = AssessmentAttempt.Status.NEEDS_WORK
                attempt.evaluator_notes = "Timed out after attempt expiry window."
                attempt.save(update_fields=["status", "evaluator_notes", "updated_at"])
                return Response(
                    {"detail": "Assessment timer expired before submission; start a remaining attempt or request reassessment."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            attempt = _finalize_submission_pipeline(
                attempt=attempt,
                membership=membership,
                request_user=request.user,
                submitted_code=data.get("submitted_code", ""),
                submission_url=data.get("submission_url", ""),
                submission_notes=data.get("submission_notes", ""),
                submitted_answers=data.get("submitted_answers", {}),
                telemetry=data.get("integrity_telemetry", {}),
            )
        return Response(
            self.serializer_class(attempt, context={"viewer_role": membership.role}).data
        )


class AssessmentAttemptDefenseView(TenantScopedViewMixin, APIView):
    """Submits student Code Defense answers, runs rubric evaluation, and queues TPO human approval."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("assessment.attempt.submit")]
    serializer_class = AssessmentAttemptSerializer

    @extend_schema(
        operation_id="v1_assessment_attempt_defense",
        request=AssessmentDefenseSubmitSerializer,
        responses=AssessmentAttemptSerializer,
    )
    def post(self, request, institution_id, attempt_id):
        membership = self.get_verified_membership()
        student = get_object_or_404(
            StudentProfile, institution_id=membership.institution_id, user=request.user
        )
        attempt = get_object_or_404(
            AssessmentAttempt.objects.select_related("assessment"),
            id=attempt_id,
            institution_id=membership.institution_id,
            student=student,
        )
        ser = AssessmentDefenseSubmitSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        answers = ser.validated_data["answers"]

        eval_res = call_agent_endpoint(
            "/api/v1/orchestration/code-defense/evaluate",
            {
                "tenant_id": str(membership.institution_id),
                "target_skill": attempt.assessment.target_skill,
                "submitted_code": attempt.submitted_code,
                "questions": attempt.code_defense_questions,
                "answers": answers,
            },
        )
        if eval_res is None:
            defense_score = 70 if all(str(a.get("answer", "")).strip() for a in answers) else 40
            eval_res = {
                "overall_score": defense_score,
                "recommendation": "human_review",
                "summary": "Recorded Code Defense answers deterministically; queued for officer evaluation.",
                "inference_mode": "deterministic_dev_adapter",
                "needs_human_review": True,
            }

        attempt.code_defense_answers = answers
        attempt.code_defense_evaluation = eval_res
        # Combine deterministic + defense advisory score cleanly while preserving human gate
        blended = round((attempt.deterministic_score * 0.7) + (int(eval_res.get("overall_score", 0)) * 0.3))
        attempt.score = max(0, min(100, blended))
        if eval_res.get("needs_human_review") and attempt.integrity_status == "clean":
            attempt.integrity_status = "advisory_flag"
        attempt.save(
            update_fields=[
                "code_defense_answers",
                "code_defense_evaluation",
                "score",
                "integrity_status",
                "updated_at",
            ]
        )

        comp = SkillCompetency.objects.filter(
            institution_id=membership.institution_id,
            student=student,
            skill_name__iexact=attempt.assessment.target_skill,
        ).first()
        if comp and comp.verification_state in {
            SkillCompetency.VerificationState.ASSESSED,
            SkillCompetency.VerificationState.CLAIMED,
            SkillCompetency.VerificationState.ASSESSMENT_PENDING,
        }:
            comp.transition_to(
                SkillCompetency.VerificationState.PENDING_HUMAN_APPROVAL,
                actor=request.user,
                actor_type="user",
                confidence_score=attempt.score,
                rationale=f"Submitted Code Defense for '{attempt.assessment.title}'; awaiting T&P verification.",
            )

        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="assessment.code_defense_submitted",
            entity_type="AssessmentAttempt",
            entity_id=str(attempt.id),
            summary=f"Submitted Code Defense for '{attempt.assessment.title}'",
        )
        return Response(
            self.serializer_class(attempt, context={"viewer_role": membership.role}).data
        )


class AssessmentAttemptIntegrityView(TenantScopedViewMixin, APIView):
    """T&P Officer inspection & clearing/flagging of AST plagiarism and telemetry signals."""

    permission_classes = [
        IsAuthenticated,
        HasPermissionCode.for_code("assessment.review.integrity"),
    ]
    serializer_class = AssessmentAttemptSerializer

    @extend_schema(operation_id="v1_assessment_attempt_integrity_get")
    def get(self, request, institution_id, attempt_id):
        membership = self.get_verified_membership()
        attempt = get_object_or_404(
            AssessmentAttempt,
            id=attempt_id,
            institution_id=membership.institution_id,
        )
        return Response(
            {
                "attempt_id": str(attempt.id),
                "submission_sha256": attempt.submission_sha256,
                "plagiarism_score": attempt.plagiarism_score,
                "plagiarism_signals": attempt.plagiarism_signals,
                "integrity_telemetry": attempt.integrity_telemetry,
                "integrity_flags": attempt.integrity_flags,
                "integrity_status": attempt.integrity_status,
                "code_defense_questions": attempt.code_defense_questions,
                "code_defense_answers": attempt.code_defense_answers,
                "code_defense_evaluation": attempt.code_defense_evaluation,
            }
        )

    @extend_schema(operation_id="v1_assessment_attempt_integrity_post")
    def post(self, request, institution_id, attempt_id):
        membership = self.get_verified_membership()
        attempt = get_object_or_404(
            AssessmentAttempt,
            id=attempt_id,
            institution_id=membership.institution_id,
        )
        ser = IntegrityDecisionSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        attempt.integrity_status = ser.validated_data["integrity_status"]
        if ser.validated_data["notes"]:
            attempt.evaluator_notes = (
                f"{attempt.evaluator_notes}\n[Integrity Review] {ser.validated_data['notes']}".strip()
            )
        attempt.reviewed_by = request.user
        attempt.save(update_fields=["integrity_status", "evaluator_notes", "reviewed_by", "updated_at"])
        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="assessment.integrity_reviewed",
            entity_type="AssessmentAttempt",
            entity_id=str(attempt.id),
            summary=f"Set integrity status '{attempt.integrity_status}' on attempt {attempt.id}",
        )
        return Response(
            self.serializer_class(attempt, context={"viewer_role": membership.role}).data
        )


class AssessmentRunnerCallbackView(APIView):
    """HMAC-verified callback receiver for asynchronous sandbox execution results."""

    permission_classes = [AllowAny]

    @extend_schema(operation_id="v1_assessment_runner_callback")
    def post(self, request, institution_id=None):
        sig = request.headers.get("X-Runner-Signature", "")
        if not verify_runner_signature(request.data, sig):
            return Response(
                {"detail": "Invalid runner callback signature."},
                status=status.HTTP_403_FORBIDDEN,
            )

        submission_id = request.data.get("submission_id")
        if not submission_id:
            return Response({"detail": "submission_id required."}, status=status.HTTP_400_BAD_REQUEST)

        tenant_id = (
            institution_id
            or request.headers.get("X-Institution-Id")
            or request.query_params.get("institution_id")
            or request.data.get("tenant_id")
        )
        if not tenant_id:
            return Response(
                {"detail": "institution_id query parameter or X-Institution-Id header is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            resolved_tenant = uuid.UUID(str(tenant_id))
        except ValueError:
            return Response({"detail": "Invalid institution_id UUID."}, status=status.HTTP_400_BAD_REQUEST)

        with db_tenant_context(resolved_tenant):
            attempt = AssessmentAttempt.objects.select_related("assessment").filter(id=submission_id).first()
            if attempt is None:
                return Response({"detail": "Submission attempt not found."}, status=status.HTTP_404_NOT_FOUND)
            attempt.runner_result = dict(request.data)
            attempt.duration_ms = int(request.data.get("duration_ms", 0) or 0)
            attempt.execution_mode = str(request.data.get("status", "runner_callback"))
            score, breakdown = score_attempt_deterministically(
                question_snapshot=attempt.question_snapshot,
                hidden_test_snapshot=attempt.hidden_test_snapshot,
                submitted_answers=attempt.submitted_answers,
                submitted_code=attempt.submitted_code,
                runner_result=attempt.runner_result,
            )
            attempt.deterministic_score = score
            attempt.weighted_breakdown = breakdown
            attempt.score = score
            attempt.save()
            AuditEvent.record(
                institution=attempt.institution,
                actor_type=AuditEvent.ActorType.SYSTEM,
                action="assessment.runner_callback",
                entity_type="AssessmentAttempt",
                entity_id=str(attempt.id),
                summary=f"Runner completed ({attempt.execution_mode}) with deterministic score {score}/100",
            )
        return Response({"detail": "Callback recorded.", "score": attempt.score})


class AssessmentAttemptReviewView(TenantScopedViewMixin, APIView):
    """T&P Officer human-in-the-loop review of a practical assessment attempt."""

    permission_classes = [
        IsAuthenticated,
        HasPermissionCode.for_code("assessment.attempt.review"),
    ]
    serializer_class = AssessmentAttemptSerializer

    @extend_schema(
        operation_id="v1_assessment_attempts_review",
        request=AssessmentReviewSerializer,
        responses=AssessmentAttemptSerializer,
    )
    def post(self, request, institution_id, attempt_id):
        membership = self.get_verified_membership()
        serializer = AssessmentReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        with transaction.atomic():
            attempt = get_object_or_404(
                AssessmentAttempt.objects.select_for_update(of=("self",)).select_related(
                    "assessment", "student", "student__user"
                ),
                id=attempt_id,
            )
            self.check_object_permissions(request, attempt)
            if attempt.status == AssessmentAttempt.Status.ASSIGNED:
                return Response(
                    {"detail": "Cannot review an unsubmitted assessment attempt."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            attempt.status = data["status"]
            attempt.score = data["score"]
            attempt.evaluator_notes = data["evaluator_notes"]
            attempt.reviewed_by = request.user
            attempt.save()

            comp, _ = SkillCompetency.objects.select_for_update().get_or_create(
                institution=membership.institution,
                student=attempt.student,
                skill_name=attempt.assessment.target_skill,
                defaults={
                    "user": attempt.user,
                    "claimed_level": SkillCompetency.Proficiency.INTERMEDIATE,
                },
            )
            comp.last_assessment_attempt = attempt
            if attempt.status == AssessmentAttempt.Status.PASSED:
                target_state = SkillCompetency.VerificationState.VERIFIED
                allowed = comp.ALLOWED_TRANSITIONS.get(comp.verification_state, frozenset())
                if (
                    comp.verification_state != target_state
                    and target_state in allowed
                ):
                    comp.verified_by = request.user
                    comp.verified_at = timezone.now()
                    comp.verified_level = comp.verified_level or comp.claimed_level
                    comp.appeal_status = SkillCompetency.AppealStatus.RESOLVED
                    comp.rejection_reason = ""
                    comp.save()
                    comp.transition_to(
                        target_state,
                        actor=request.user,
                        actor_type="user",
                        confidence_score=max(comp.confidence_score, attempt.score),
                        rationale=f"T&P Officer verified '{attempt.assessment.title}' ({attempt.score}/100).",
                    )
                else:
                    comp.save(update_fields=["last_assessment_attempt", "updated_at"])
            else:
                target_state = (
                    SkillCompetency.VerificationState.REASSESSMENT_REQUIRED
                    if data.get("require_reassessment")
                    else SkillCompetency.VerificationState.FAILED
                )
                if data.get("require_reassessment"):
                    comp.reassessment_count += 1
                comp.rejection_reason = data["evaluator_notes"]
                comp.save()
                if target_state in comp.ALLOWED_TRANSITIONS.get(comp.verification_state, frozenset()):
                    comp.transition_to(
                        target_state,
                        actor=request.user,
                        actor_type="user",
                        confidence_score=attempt.score,
                        rationale=data["evaluator_notes"] or f"Attempt marked {attempt.status} ({attempt.score}/100).",
                    )
                if data.get("require_reassessment"):
                    assign_challenge_for_skill(
                        institution=membership.institution,
                        student=attempt.student,
                        user=attempt.user,
                        competency=comp,
                        target_skill=attempt.assessment.target_skill,
                        trigger_reason=AssessmentAssignment.TriggerReason.REASSESSMENT,
                        difficulty=attempt.assessment.difficulty,
                        created_by=request.user,
                    )

        if attempt.status == AssessmentAttempt.Status.PASSED:
            from badges.engine import evaluate_badges_for_student

            evaluate_badges_for_student(
                institution=membership.institution,
                student=attempt.student,
                actor=request.user,
            )

        dispatch_notification(
            institution=membership.institution,
            recipient=attempt.student.user,
            category=Notification.Category.VERIFICATION,
            title=f"Assessment {attempt.status.upper()}: {attempt.assessment.target_skill}",
            body=f"Officer review complete for {attempt.assessment.title}: score {attempt.score}/100 ({attempt.status}).",
            entity_type="AssessmentAttempt",
            entity_id=str(attempt.id),
            idempotency_key=f"review:{attempt.id}:{attempt.status}:{attempt.score}",
        )

        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action=f"assessment.{attempt.status}",
            entity_type="AssessmentAttempt",
            entity_id=str(attempt.id),
            summary=f"Reviewed '{attempt.assessment.title}': {attempt.status} ({attempt.score}/100)",
            payload={"score": attempt.score},
        )
        return Response(
            self.serializer_class(attempt, context={"viewer_role": membership.role}).data
        )
