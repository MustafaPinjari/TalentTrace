"""Idempotent demo data seeder for local TalentTrace evaluation."""

from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from assessments.models import (
    AssessmentAssignment,
    AssessmentAttempt,
    PracticalAssessment,
    QuestionBankItem,
)
from audit.models import AuditEvent
from competencies.models import CompetencyTaxonomy, SkillCompetency
from evidence.models import EvidenceArtifact
from notifications.models import Notification
from placements.models import (
    DriveApplication,
    InterviewRound,
    PlacementDrive,
    PlacementOffer,
)
from students.models import EducationRecord, StudentProfile
from students.digital_id import ensure_student_digital_credential
from tenants.models import Institution, InstitutionMembership, MembershipRole
from tenants.rls import db_tenant_context, set_db_tenant_context

User = get_user_model()


class Command(BaseCommand):
    help = "Seeds a rich Quasar Institute of Technology workspace across all 4 roles."

    @transaction.atomic
    def handle(self, *args, **options):
        institution, _ = Institution.objects.get_or_create(
            code="QUASAR",
            defaults={
                "name": "Quasar Institute of Technology",
                "slug": "quasar-tech",
                "domain": "quasar.edu",
                "is_active": True,
            },
        )
        set_db_tenant_context(institution.id)

        demo_password = "DemoPassword!2026"
        users_spec = [
            ("student@quasar.edu", "Aarav Deshmukh", MembershipRole.STUDENT, "Final Year Computer Engineering"),
            ("rohan@quasar.edu", "Rohan Kulkarni", MembershipRole.STUDENT, "Final Year Computer Science"),
            ("ananya@quasar.edu", "Ananya Verma", MembershipRole.STUDENT, "Final Year Data Science"),
            ("peer@quasar.edu", "Priya Nair", MembershipRole.STUDENT, "Final Year Information Technology"),
            ("officer@quasar.edu", "Dr. Meera Joshi", MembershipRole.TP_OFFICER, "Training & Placement Officer"),
            ("recruiter@quasar.edu", "Vikram Rao", MembershipRole.RECRUITER, "Technical Hiring Partner, Acme Cloud"),
            ("admin@quasar.edu", "Prof. Suresh Iyer", MembershipRole.UNIVERSITY_ADMIN, "Dean of Academic Governance"),
        ]

        users = {}
        for email, full_name, role, headline in users_spec:
            user = User.objects.filter(email=email).first()
            if user is None:
                user = User.objects.create_user(
                    email=email,
                    password=demo_password,
                    full_name=full_name,
                    headline=headline,
                    is_active=True,
                )

            InstitutionMembership.objects.get_or_create(
                institution=institution,
                user=user,
                defaults={
                    "role": role,
                    "is_active": True,
                    "is_recruiter_visible": role != MembershipRole.STUDENT or email != "peer@quasar.edu",
                    "joined_at": timezone.now(),
                },
            )
            users[email] = user

        # Student Profiles (3 consented + 1 private)
        aarav, _ = StudentProfile.objects.get_or_create(
            institution=institution,
            user=users["student@quasar.edu"],
            defaults={
                "enrollment_number": "QIT2026CS014",
                "department": "Computer Engineering",
                "graduation_year": 2026,
                "cgpa": Decimal("8.75"),
                "github_username": "aarav-deshmukh",
                "linkedin_url": "https://linkedin.com/in/aarav-deshmukh",
                "portfolio_url": "https://aarav.dev",
                "identity_verified": True,
                "identity_verified_at": timezone.now(),
                "identity_verified_by": users["officer@quasar.edu"],
                "bio": "Backend engineer focused on Django, PostgreSQL query optimization, and multi-tenant APIs.",
                "is_recruiter_visible": True,
            },
        )
        if (
            not aarav.identity_verified
            or not aarav.linkedin_url
            or not aarav.portfolio_url
            or "github.com" in aarav.portfolio_url
        ):
            aarav.identity_verified = True
            aarav.identity_verified_at = aarav.identity_verified_at or timezone.now()
            aarav.identity_verified_by = aarav.identity_verified_by or users["officer@quasar.edu"]
            aarav.linkedin_url = aarav.linkedin_url or "https://linkedin.com/in/aarav-deshmukh"
            if not aarav.portfolio_url or "github.com" in aarav.portfolio_url:
                aarav.portfolio_url = "https://aarav.dev"
            aarav.save(update_fields=["identity_verified", "identity_verified_at", "identity_verified_by", "linkedin_url", "portfolio_url", "updated_at"])

        rohan, _ = StudentProfile.objects.get_or_create(
            institution=institution,
            user=users["rohan@quasar.edu"],
            defaults={
                "enrollment_number": "QIT2026CS042",
                "department": "Computer Science",
                "graduation_year": 2026,
                "cgpa": Decimal("9.05"),
                "github_username": "rohan-k",
                "portfolio_url": "https://github.com/rohan-k",
                "identity_verified": True,
                "identity_verified_at": timezone.now(),
                "identity_verified_by": users["officer@quasar.edu"],
                "bio": "Distributed systems & Python developer building fault-tolerant task workers and PostgreSQL services.",
                "is_recruiter_visible": True,
            },
        )
        ananya, _ = StudentProfile.objects.get_or_create(
            institution=institution,
            user=users["ananya@quasar.edu"],
            defaults={
                "enrollment_number": "QIT2026DS019",
                "department": "Data Science",
                "graduation_year": 2026,
                "cgpa": Decimal("8.55"),
                "github_username": "ananya-v",
                "portfolio_url": "https://github.com/ananya-v",
                "identity_verified": True,
                "identity_verified_at": timezone.now(),
                "identity_verified_by": users["officer@quasar.edu"],
                "bio": "Full-stack engineer working with FastAPI, TypeScript, and observability pipelines.",
                "is_recruiter_visible": True,
            },
        )
        priya, _ = StudentProfile.objects.get_or_create(
            institution=institution,
            user=users["peer@quasar.edu"],
            defaults={
                "enrollment_number": "QIT2026IT029",
                "department": "Information Technology",
                "graduation_year": 2026,
                "cgpa": Decimal("8.40"),
                "github_username": "priya-nair",
                "bio": "Full-stack TypeScript & Python developer building analytics dashboards (profile kept private).",
                "is_recruiter_visible": False,
            },
        )

        # Evidence Artifacts across Verified, Analyzed, and Submitted states
        ev_aarav_1, _ = EvidenceArtifact.objects.get_or_create(
            institution=institution,
            student=aarav,
            title="Multi-Tenant Placement Ledger API",
            defaults={
                "user": users["student@quasar.edu"],
                "kind": EvidenceArtifact.Kind.REPOSITORY,
                "source_url": "https://github.com/aarav-deshmukh/tenant-ledger-api",
                "summary": "Implemented PostgreSQL row-scoped Django REST endpoints with RBAC permission tests.",
                "claimed_skills": ["Python", "Django", "PostgreSQL"],
                "verification_status": EvidenceArtifact.VerificationStatus.VERIFIED,
                "verified_by": users["officer@quasar.edu"],
                "verified_at": timezone.now(),
                "ai_analysis_notes": {
                    "detected_signals": ["Python", "Django", "PostgreSQL", "RBAC"],
                    "suggested_confidence": 88,
                    "summary": "Repository summary and claimed stack align with backend architecture deliverables.",
                    "requires_human_approval": True,
                },
            },
        )
        EvidenceArtifact.objects.get_or_create(
            institution=institution,
            student=aarav,
            title="PostgreSQL Indexing & Query Tuning Lab",
            defaults={
                "user": users["student@quasar.edu"],
                "kind": EvidenceArtifact.Kind.PROJECT,
                "source_url": "https://github.com/aarav-deshmukh/pg-tuning-lab",
                "summary": "Benchmarked B-Tree vs partial indexes across 250k synthetic student records with EXPLAIN ANALYZE.",
                "claimed_skills": ["PostgreSQL", "System Design"],
                "verification_status": EvidenceArtifact.VerificationStatus.ANALYZED,
                "ai_analysis_notes": {
                    "detected_signals": ["PostgreSQL", "System Design", "SQL"],
                    "suggested_confidence": 78,
                    "summary": "Detected PostgreSQL and query tuning benchmarks; awaiting T&P officer verification.",
                    "requires_human_approval": True,
                },
            },
        )
        EvidenceArtifact.objects.get_or_create(
            institution=institution,
            student=aarav,
            title="Backend Engineering Internship — FinStack Labs",
            defaults={
                "user": users["student@quasar.edu"],
                "kind": EvidenceArtifact.Kind.INTERNSHIP,
                "source_url": "https://github.com/aarav-deshmukh/finstack-notes",
                "summary": "8-week summer internship building automated pytest integration suites and webhook retries.",
                "claimed_skills": ["Python", "Testing"],
                "verification_status": EvidenceArtifact.VerificationStatus.SUBMITTED,
            },
        )
        ev_rohan_1, _ = EvidenceArtifact.objects.get_or_create(
            institution=institution,
            student=rohan,
            title="Idempotent Task Worker & Dead-Letter Queue",
            defaults={
                "user": users["rohan@quasar.edu"],
                "kind": EvidenceArtifact.Kind.REPOSITORY,
                "source_url": "https://github.com/rohan-k/idempotent-worker",
                "summary": "Built reliable Python & PostgreSQL job scheduler with exponential backoff and unit tests.",
                "claimed_skills": ["Python", "PostgreSQL", "System Design", "Testing"],
                "verification_status": EvidenceArtifact.VerificationStatus.VERIFIED,
                "verified_by": users["officer@quasar.edu"],
                "verified_at": timezone.now(),
                "ai_analysis_notes": {
                    "detected_signals": ["Python", "PostgreSQL", "System Design", "Testing"],
                    "suggested_confidence": 92,
                    "summary": "Strong systems & testing evidence verified by faculty review.",
                    "requires_human_approval": True,
                },
            },
        )
        EvidenceArtifact.objects.get_or_create(
            institution=institution,
            student=ananya,
            title="FastAPI Telemetry Collector & Next.js Console",
            defaults={
                "user": users["ananya@quasar.edu"],
                "kind": EvidenceArtifact.Kind.PROJECT,
                "source_url": "https://github.com/ananya-v/telemetry-console",
                "summary": "Real-time FastAPI ingestion API paired with TypeScript React metrics dashboard.",
                "claimed_skills": ["FastAPI", "TypeScript", "React"],
                "verification_status": EvidenceArtifact.VerificationStatus.ANALYZED,
                "ai_analysis_notes": {
                    "detected_signals": ["FastAPI", "TypeScript", "React"],
                    "suggested_confidence": 81,
                    "summary": "Full-stack telemetry signals extracted; ready for officer verification.",
                    "requires_human_approval": True,
                },
            },
        )

        # Competencies
        competency_seed = [
            (aarav, users["student@quasar.edu"], "Python", "Backend", SkillCompetency.VerificationState.VERIFIED, 90, ev_aarav_1),
            (aarav, users["student@quasar.edu"], "Django", "Backend", SkillCompetency.VerificationState.VERIFIED, 88, ev_aarav_1),
            (aarav, users["student@quasar.edu"], "PostgreSQL", "Database", SkillCompetency.VerificationState.VERIFIED, 85, ev_aarav_1),
            (aarav, users["student@quasar.edu"], "System Design", "Architecture", SkillCompetency.VerificationState.CLAIMED, 58, None),
            (rohan, users["rohan@quasar.edu"], "Python", "Backend", SkillCompetency.VerificationState.VERIFIED, 94, ev_rohan_1),
            (rohan, users["rohan@quasar.edu"], "PostgreSQL", "Database", SkillCompetency.VerificationState.VERIFIED, 91, ev_rohan_1),
            (rohan, users["rohan@quasar.edu"], "System Design", "Architecture", SkillCompetency.VerificationState.VERIFIED, 89, ev_rohan_1),
            (rohan, users["rohan@quasar.edu"], "Testing", "Quality", SkillCompetency.VerificationState.VERIFIED, 87, ev_rohan_1),
            (rohan, users["rohan@quasar.edu"], "Django", "Backend", SkillCompetency.VerificationState.ASSESSED, 76, ev_rohan_1),
            (ananya, users["ananya@quasar.edu"], "FastAPI", "Backend", SkillCompetency.VerificationState.VERIFIED, 84, None),
            (ananya, users["ananya@quasar.edu"], "TypeScript", "Frontend", SkillCompetency.VerificationState.VERIFIED, 86, None),
            (ananya, users["ananya@quasar.edu"], "React", "Frontend", SkillCompetency.VerificationState.CLAIMED, 72, None),
            (priya, users["peer@quasar.edu"], "TypeScript", "Frontend", SkillCompetency.VerificationState.CLAIMED, 60, None),
        ]
        for stud, usr, skill, cat, state, score, ev_link in competency_seed:
            comp, _ = SkillCompetency.objects.get_or_create(
                institution=institution,
                student=stud,
                skill_name=skill,
                defaults={
                    "user": usr,
                    "category": cat,
                    "claimed_level": SkillCompetency.Proficiency.ADVANCED if score >= 85 else SkillCompetency.Proficiency.INTERMEDIATE,
                    "verified_level": SkillCompetency.Proficiency.INTERMEDIATE if state == SkillCompetency.VerificationState.VERIFIED else "",
                    "confidence_score": score,
                    "verification_state": state,
                    "verified_by": users["officer@quasar.edu"] if state == SkillCompetency.VerificationState.VERIFIED else None,
                },
            )
            if ev_link is not None:
                comp.evidence_artifacts.add(ev_link)

        # Practical Assessments & Attempts (passed + submitted awaiting review)
        ass_1, _ = PracticalAssessment.objects.get_or_create(
            institution=institution,
            title="Tenant Isolation & Permission Guard Challenge",
            defaults={
                "target_skill": "Django",
                "difficulty": "intermediate",
                "prompt_spec": "Implement a DRF permission class that rejects cross-tenant object IDs even when authenticated.",
                "evaluation_rubric": [
                    "Checks institution_id equality on object",
                    "Covers negative cross-tenant test case",
                    "Never trusts client-supplied tenant headers",
                ],
                "created_by": users["officer@quasar.edu"],
            },
        )
        ass_2, _ = PracticalAssessment.objects.get_or_create(
            institution=institution,
            title="PostgreSQL Query Plan & Composite Index Audit",
            defaults={
                "target_skill": "PostgreSQL",
                "difficulty": "intermediate",
                "prompt_spec": "Optimize a multi-tenant filter query using composite B-Tree indexing and verify with EXPLAIN ANALYZE.",
                "evaluation_rubric": [
                    "Eliminates sequential scan on 100k+ rows",
                    "Includes migration and query benchmark notes",
                ],
                "created_by": users["officer@quasar.edu"],
            },
        )
        ass_3, _ = PracticalAssessment.objects.get_or_create(
            institution=institution,
            title="Idempotent API Webhook & Audit Ledger Design",
            defaults={
                "target_skill": "System Design",
                "difficulty": "advanced",
                "prompt_spec": "Design an append-only event log with SHA-256 hash chaining and idempotency keys.",
                "evaluation_rubric": [
                    "Detects retrospective mutation",
                    "Handles duplicate delivery safely",
                ],
                "created_by": users["officer@quasar.edu"],
            },
        )

        if not AssessmentAttempt.objects.filter(
            institution=institution, assessment=ass_1, student=aarav
        ).exists():
            AssessmentAttempt.objects.create(
                institution=institution,
                assessment=ass_1,
                student=aarav,
                user=users["student@quasar.edu"],
                submission_url="https://github.com/aarav-deshmukh/tenant-ledger-api/pull/4",
                submission_notes="Added IsActiveTenantMember object check and cross-tenant regression tests.",
                score=92,
                status=AssessmentAttempt.Status.PASSED,
                evaluator_notes="Clean implementation and thorough negative test assertions.",
                reviewed_by=users["officer@quasar.edu"],
                submitted_at=timezone.now(),
            )
        if not AssessmentAttempt.objects.filter(
            institution=institution, assessment=ass_2, student=aarav
        ).exists():
            AssessmentAttempt.objects.create(
                institution=institution,
                assessment=ass_2,
                student=aarav,
                user=users["student@quasar.edu"],
                submission_url="https://github.com/aarav-deshmukh/pg-tuning-lab/pull/2",
                submission_notes="Added composite (institution_id, created_at) index; reduced lookup latency in benchmark.",
                score=0,
                status=AssessmentAttempt.Status.SUBMITTED,
                submitted_at=timezone.now(),
            )
        if not AssessmentAttempt.objects.filter(
            institution=institution, assessment=ass_3, student=rohan
        ).exists():
            AssessmentAttempt.objects.create(
                institution=institution,
                assessment=ass_3,
                student=rohan,
                user=users["rohan@quasar.edu"],
                submission_url="https://github.com/rohan-k/idempotent-worker/pull/7",
                submission_notes="Implemented SHA-256 event hash chaining with atomic lock.",
                score=95,
                status=AssessmentAttempt.Status.PASSED,
                evaluator_notes="Verified hash chain integrity tests.",
                reviewed_by=users["officer@quasar.edu"],
                submitted_at=timezone.now(),
            )

        # Placement Drives
        drive_acme, _ = PlacementDrive.objects.get_or_create(
            institution=institution,
            company_name="Acme Cloud Systems",
            role_title="Backend Software Engineer (Campus 2026)",
            defaults={
                "description": "Build resilient multi-tenant REST APIs and data pipelines in Python, Django, and PostgreSQL.",
                "required_skills": ["Python", "Django", "PostgreSQL", "System Design", "Testing"],
                "min_cgpa": Decimal("7.50"),
                "location": "Bengaluru / Hybrid",
                "package_lpa": "14 LPA",
                "status": PlacementDrive.Status.OPEN,
                "created_by": users["recruiter@quasar.edu"],
            },
        )
        drive_fingrid, _ = PlacementDrive.objects.get_or_create(
            institution=institution,
            company_name="FinGrid Payments",
            role_title="Platform Reliability Engineer",
            defaults={
                "description": "Design observable distributed services, PostgreSQL storage engines, and automated verification checks.",
                "required_skills": ["Python", "PostgreSQL", "System Design", "Testing"],
                "min_cgpa": Decimal("8.00"),
                "location": "Pune",
                "package_lpa": "16 LPA",
                "status": PlacementDrive.Status.OPEN,
                "created_by": users["recruiter@quasar.edu"],
            },
        )
        drive_veritas, _ = PlacementDrive.objects.get_or_create(
            institution=institution,
            company_name="Veritas Analytics",
            role_title="Full-Stack Product Engineer",
            defaults={
                "description": "Develop TypeScript/React workspaces backed by FastAPI and PostgreSQL.",
                "required_skills": ["TypeScript", "React", "FastAPI", "PostgreSQL"],
                "min_cgpa": Decimal("7.25"),
                "location": "Mumbai / Hybrid",
                "package_lpa": "12 LPA",
                "status": PlacementDrive.Status.OPEN,
                "created_by": users["officer@quasar.edu"],
            },
        )

        # Drive Applications (mix of approved for recruiter visibility + pending for officer review)
        app_rohan_acme, _ = DriveApplication.objects.get_or_create(
            drive=drive_acme,
            student=rohan,
            defaults={
                "institution": institution,
                "user": users["rohan@quasar.edu"],
                "ai_advisory_score": 86,
                "ai_advisory_rationale": {
                    "advisory_score": 86,
                    "matched_verified_skills": ["Python", "PostgreSQL", "System Design", "Testing"],
                    "cgpa_meets_threshold": True,
                    "requires_human_approval": True,
                },
                "human_decision": DriveApplication.HumanDecision.APPROVED,
                "decided_by": users["officer@quasar.edu"],
                "decision_reason": "4 of 5 core skills verified with 95/100 assessment pass.",
                "decided_at": timezone.now(),
            },
        )
        app_rohan_fingrid, _ = DriveApplication.objects.get_or_create(
            drive=drive_fingrid,
            student=rohan,
            defaults={
                "institution": institution,
                "user": users["rohan@quasar.edu"],
                "ai_advisory_score": 94,
                "ai_advisory_rationale": {
                    "advisory_score": 94,
                    "matched_verified_skills": ["Python", "PostgreSQL", "System Design", "Testing"],
                    "cgpa_meets_threshold": True,
                    "requires_human_approval": True,
                },
                "human_decision": DriveApplication.HumanDecision.APPROVED,
                "decided_by": users["officer@quasar.edu"],
                "decision_reason": "All 4 required competencies verified and assessed.",
                "decided_at": timezone.now(),
            },
        )
        app_aarav_acme, _ = DriveApplication.objects.get_or_create(
            drive=drive_acme,
            student=aarav,
            defaults={
                "institution": institution,
                "user": users["student@quasar.edu"],
                "ai_advisory_score": 68,
                "ai_advisory_rationale": {
                    "advisory_score": 68,
                    "matched_verified_skills": ["Python", "Django", "PostgreSQL"],
                    "cgpa_meets_threshold": True,
                    "requires_human_approval": True,
                },
                "human_decision": DriveApplication.HumanDecision.PENDING,
            },
        )
        DriveApplication.objects.get_or_create(
            drive=drive_fingrid,
            student=aarav,
            defaults={
                "institution": institution,
                "user": users["student@quasar.edu"],
                "ai_advisory_score": 60,
                "ai_advisory_rationale": {
                    "advisory_score": 60,
                    "matched_verified_skills": ["Python", "PostgreSQL"],
                    "cgpa_meets_threshold": True,
                    "requires_human_approval": True,
                },
                "human_decision": DriveApplication.HumanDecision.PENDING,
            },
        )
        DriveApplication.objects.get_or_create(
            drive=drive_veritas,
            student=ananya,
            defaults={
                "institution": institution,
                "user": users["ananya@quasar.edu"],
                "ai_advisory_score": 60,
                "ai_advisory_rationale": {
                    "advisory_score": 60,
                    "matched_verified_skills": ["FastAPI", "TypeScript"],
                    "cgpa_meets_threshold": True,
                    "requires_human_approval": True,
                },
                "human_decision": DriveApplication.HumanDecision.PENDING,
            },
        )
        DriveApplication.objects.get_or_create(
            drive=drive_acme,
            student=priya,
            defaults={
                "institution": institution,
                "user": users["peer@quasar.edu"],
                "ai_advisory_score": 32,
                "ai_advisory_rationale": {
                    "advisory_score": 32,
                    "matched_verified_skills": [],
                    "cgpa_meets_threshold": True,
                    "requires_human_approval": True,
                },
                "human_decision": DriveApplication.HumanDecision.PENDING,
            },
        )

        # Competency Taxonomy & Question Bank
        tax_django, _ = CompetencyTaxonomy.objects.get_or_create(
            institution=institution,
            skill_name="Django",
            defaults={
                "category": "Backend Engineering",
                "description": "Multi-tenant Django REST Framework APIs, ORM optimization, and RBAC.",
                "benchmark_criteria": ["N+1 elimination", "RBAC enforcement", "Atomic transactions"],
            },
        )
        tax_pg, _ = CompetencyTaxonomy.objects.get_or_create(
            institution=institution,
            skill_name="PostgreSQL",
            defaults={
                "category": "Database",
                "description": "Composite indexing, Row-Level Security, and query optimization.",
                "benchmark_criteria": ["Composite index", "RLS policies", "EXPLAIN ANALYZE"],
            },
        )
        QuestionBankItem.objects.get_or_create(
            institution=institution,
            skill_name="Django",
            title="Django: Tenant-Scoped ORM & N+1 Query Elimination",
            defaults={
                "taxonomy_item": tax_django,
                "subskill": "ORM Performance",
                "difficulty": QuestionBankItem.Difficulty.INTERMEDIATE,
                "question_type": QuestionBankItem.QuestionType.SQL_ORM,
                "prompt_template": (
                    "Implement `fetch_{{resource}}(institution_id)` returning active `{{model}}` records "
                    "with related `{{relation}}` in constant queries, strictly filtered by `institution_id`."
                ),
                "parameter_pool": {
                    "resource": ["applications", "artifacts", "attempts"],
                    "model": ["DriveApplication", "EvidenceArtifact", "AssessmentAttempt"],
                    "relation": ["student__user", "reviewed_by"],
                },
                "starter_code": (
                    "def fetch_records(queryset, institution_id):\n"
                    "    # Filter strictly by institution_id and eliminate N+1 lookups\n"
                    "    return queryset.filter(institution_id=institution_id).select_related('student__user')\n"
                ),
                "expected_outcomes": ["institution_id", "select_related", "filter"],
                "evaluation_rubric": ["Filters strictly by institution_id", "Uses select_related / prefetch_related"],
                "hidden_test_suite": {
                    "reference_solution": (
                        "def fetch_records(queryset, institution_id):\n"
                        "    return queryset.filter(institution_id=institution_id).select_related('student__user')\n"
                    ),
                    "unittest_code": (
                        "import unittest\nfrom solution import fetch_records\n\n"
                        "class TestSolution(unittest.TestCase):\n"
                        "    def test_callable(self):\n"
                        "        self.assertTrue(callable(fetch_records))\n"
                    ),
                },
                "time_limit_seconds": 600,
                "max_marks": 40,
                "created_by": users["officer@quasar.edu"],
            },
        )
        QuestionBankItem.objects.get_or_create(
            institution=institution,
            skill_name="Django",
            title="Django: Cross-Tenant Object Authorization Guard",
            defaults={
                "taxonomy_item": tax_django,
                "subskill": "RBAC & IDOR Defense",
                "difficulty": QuestionBankItem.Difficulty.INTERMEDIATE,
                "question_type": QuestionBankItem.QuestionType.SECURITY,
                "prompt_template": (
                    "An endpoint receives `{{vector}}` alongside a URL `institution_id`. "
                    "Explain how to resolve membership server-side and reject cross-tenant access with HTTP 403."
                ),
                "parameter_pool": {
                    "vector": ["forged X-Institution-Id header", "spoofed body institution UUID", "foreign object ID"],
                },
                "expected_outcomes": ["membership", "institution_id", "403", "check_object_permissions"],
                "evaluation_rubric": ["Ignores client-supplied tenant IDs", "Enforces check_object_permissions"],
                "time_limit_seconds": 450,
                "max_marks": 30,
                "created_by": users["officer@quasar.edu"],
            },
        )
        QuestionBankItem.objects.get_or_create(
            institution=institution,
            skill_name="PostgreSQL",
            title="PostgreSQL: Composite Tenant Index & RLS Policy",
            defaults={
                "taxonomy_item": tax_pg,
                "subskill": "Indexing & RLS",
                "difficulty": QuestionBankItem.Difficulty.INTERMEDIATE,
                "question_type": QuestionBankItem.QuestionType.SQL_ORM,
                "prompt_template": (
                    "Design a composite index and FORCE ROW LEVEL SECURITY `WITH CHECK` policy "
                    "for `{{table_name}}` keyed by `institution_id`."
                ),
                "parameter_pool": {
                    "table_name": ["placements_offer", "evidence_artifact", "assessments_attempt"],
                },
                "expected_outcomes": ["FORCE ROW LEVEL SECURITY", "WITH CHECK", "institution_id"],
                "evaluation_rubric": ["Enforces USING and WITH CHECK", "Includes institution_id first in index"],
                "time_limit_seconds": 600,
                "max_marks": 35,
                "created_by": users["officer@quasar.edu"],
            },
        )

        # Ensure at least one active demo challenge is available for interactive assessment testing
        if not AssessmentAssignment.objects.filter(
            institution=institution,
            student=aarav,
            status__in=[
                AssessmentAssignment.Status.PENDING,
                AssessmentAssignment.Status.IN_PROGRESS,
            ],
        ).exists():
            AssessmentAssignment.objects.create(
                institution=institution,
                student=aarav,
                target_skill="Django",
                trigger_reason=AssessmentAssignment.TriggerReason.SKILL_CLAIM,
                user=users["student@quasar.edu"],
                assessment=ass_1,
                difficulty="intermediate",
                question_count=2,
                time_limit_seconds=1050,
                max_attempts=3,
                status=AssessmentAssignment.Status.PENDING,
                due_at=timezone.now() + timedelta(days=7),
                created_by=users["officer@quasar.edu"],
            )

        # Sample Interview Round & Offer (only for officer-approved candidates)
        if not InterviewRound.objects.filter(
            institution=institution,
            application=app_rohan_acme,
            round_number=1,
        ).exists():
            InterviewRound.objects.create(
                institution=institution,
                application=app_rohan_acme,
                round_number=1,
                drive=drive_acme,
                student=rohan,
                stage=InterviewRound.Stage.TECHNICAL,
                status=InterviewRound.Status.SCHEDULED,
                scheduled_at=timezone.now() + timedelta(days=2),
                duration_minutes=45,
                location_or_link="Campus Room T-204 / Meet",
                interviewer_name="Vikram Rao",
                interviewer_email="recruiter@quasar.edu",
                notes="Focus on distributed queues, PostgreSQL transactions, and verified worker repo.",
                created_by=users["recruiter@quasar.edu"],
            )
        if not PlacementOffer.objects.filter(
            institution=institution,
            application=app_rohan_fingrid,
            role_title="Platform Reliability Engineer",
        ).exists():
            PlacementOffer.objects.create(
                institution=institution,
                application=app_rohan_fingrid,
                role_title="Platform Reliability Engineer",
                drive=drive_fingrid,
                student=rohan,
                compensation_lpa="16 LPA",
                compensation_details="Base 14 LPA + 2 LPA performance bonus (Quasar 2026 graduate cohort).",
                status=PlacementOffer.Status.RELEASED,
                offered_by=users["recruiter@quasar.edu"],
                approved_by=users["officer@quasar.edu"],
                decision_notes="Approved by T&P Office after competency & assessment verification.",
            )
        Notification.objects.get_or_create(
            institution=institution,
            recipient=users["student@quasar.edu"],
            idempotency_key="demo-welcome-django-assign",
            defaults={
                "category": Notification.Category.ASSESSMENT,
                "title": "Verification Challenge Ready: Django",
                "body": "Complete your randomized Django practical challenge and Code Defense to advance verification.",
                "entity_type": "AssessmentAssignment",
                "email_status": "skipped_unconfigured",
            },
        )

        # Initial Audit Ledger Events (only if empty for this institution)
        if not AuditEvent.objects.filter(institution=institution).exists():
            AuditEvent.record(
                institution=institution,
                actor=users["admin@quasar.edu"],
                action="tenant.seeded",
                entity_type="Institution",
                entity_id=str(institution.id),
                summary=f"Initialized tenant ledger for {institution.name}",
            )
            AuditEvent.record(
                institution=institution,
                actor=users["officer@quasar.edu"],
                action="evidence.verified",
                entity_type="EvidenceArtifact",
                entity_id=str(ev_aarav_1.id),
                summary=f"Verified '{ev_aarav_1.title}' for {aarav.enrollment_number}",
                payload={"sha256_fingerprint": ev_aarav_1.sha256_fingerprint},
            )
            AuditEvent.record(
                institution=institution,
                actor=users["officer@quasar.edu"],
                action="evidence.verified",
                entity_type="EvidenceArtifact",
                entity_id=str(ev_rohan_1.id),
                summary=f"Verified '{ev_rohan_1.title}' for {rohan.enrollment_number}",
                payload={"sha256_fingerprint": ev_rohan_1.sha256_fingerprint},
            )
            AuditEvent.record(
                institution=institution,
                actor=users["officer@quasar.edu"],
                actor_type=AuditEvent.ActorType.AGENT,
                action="placement.advisory_shortlist_generated",
                entity_type="DriveApplication",
                entity_id=str(app_aarav_acme.id),
                summary=f"Advisory score {app_aarav_acme.ai_advisory_score}/100 recorded; awaiting human sign-off",
                payload={"requires_human_approval": True},
            )
            AuditEvent.record(
                institution=institution,
                actor=users["officer@quasar.edu"],
                action="placement.human_approved",
                entity_type="DriveApplication",
                entity_id=str(app_rohan_acme.id),
                summary=f"Officer approved {rohan.enrollment_number} for Acme Cloud Systems",
                payload={"decision_reason": app_rohan_acme.decision_reason},
            )
            AuditEvent.record(
                institution=institution,
                actor=users["officer@quasar.edu"],
                action="placement.human_approved",
                entity_type="DriveApplication",
                entity_id=str(app_rohan_fingrid.id),
                summary=f"Officer approved {rohan.enrollment_number} for FinGrid Payments",
                payload={"decision_reason": app_rohan_fingrid.decision_reason},
            )

        # Dual-institution demo user (Student at Quasar Tech, T&P Officer at Zenith Engineering)
        zenith, _ = Institution.objects.get_or_create(
            code="ZENITH",
            defaults={
                "name": "Zenith Institute of Engineering",
                "slug": "zenith-eng",
                "domain": "zenith.edu",
                "is_active": True,
            },
        )
        dual_user = User.objects.filter(email="dual@quasar.edu").first()
        if dual_user is None:
            dual_user = User.objects.create_user(
                email="dual@quasar.edu",
                password=demo_password,
                full_name="Meera Deshpande (Dual Context)",
                headline="Student at Quasar · Visiting T&P Officer at Zenith",
                is_active=True,
            )
        with db_tenant_context(institution.id):
            InstitutionMembership.objects.get_or_create(
                institution=institution,
                user=dual_user,
                defaults={
                    "role": MembershipRole.STUDENT,
                    "is_active": True,
                    "is_recruiter_visible": True,
                    "joined_at": timezone.now(),
                },
            )
            StudentProfile.objects.get_or_create(
                institution=institution,
                user=dual_user,
                defaults={
                    "enrollment_number": "QIT2026DUAL01",
                    "department": "Computer Engineering",
                    "graduation_year": 2026,
                    "cgpa": Decimal("8.60"),
                    "github_username": "dual-quasar",
                    "bio": "Dual-institution test persona for verified context switching.",
                    "is_recruiter_visible": True,
                },
            )

        with db_tenant_context(zenith.id):
            InstitutionMembership.objects.get_or_create(
                institution=zenith,
                user=dual_user,
                defaults={
                    "role": MembershipRole.TP_OFFICER,
                    "is_active": True,
                    "is_recruiter_visible": False,
                    "joined_at": timezone.now(),
                },
            )

        # Evaluate verified Achievement Badges strictly from verified competency/assessment/evidence records
        from badges.engine import ensure_badge_catalog, evaluate_badges_for_student

        ensure_badge_catalog(institution)
        for st in (aarav, rohan, ananya, priya):
            evaluate_badges_for_student(
                institution=institution,
                student=st,
                actor=users["officer@quasar.edu"],
                notify=False,
            )

        EducationRecord.objects.get_or_create(
            institution=institution,
            student=aarav,
            degree="B.Tech",
            defaults={
                "user": users["student@quasar.edu"],
                "institution_name": institution.name,
                "field_of_study": "Computer Engineering",
                "start_year": 2022,
                "end_year": 2026,
                "grade": "8.75 CGPA",
                "is_verified_by_institution": True,
            },
        )
        for st in (aarav, rohan, ananya):
            ensure_student_digital_credential(
                institution=institution,
                student=st,
                actor=users["officer@quasar.edu"],
            )

        self.stdout.write(self.style.SUCCESS("Seeded Quasar Institute of Technology demo workspace."))
