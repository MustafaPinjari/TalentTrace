"""Phase 3A automated tests for competency lifecycle, auto-assignment, appeals, and RBAC."""

from django.core.exceptions import ValidationError
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from assessments.models import AssessmentAssignment, QuestionBankItem
from competencies.models import CompetencyTaxonomy, SkillCompetency
from students.models import StudentProfile
from tenants.models import Institution, InstitutionMembership, MembershipRole
from tenants.rls import db_tenant_context


@override_settings(
    SECURE_SSL_REDIRECT=False,
    SESSION_COOKIE_SECURE=False,
    CSRF_COOKIE_SECURE=False,
)
class CompetencyLifecycleTests(APITestCase):
    def setUp(self) -> None:
        self.inst = Institution.objects.create(
            name="Quasar Tech", slug="quasar-comp", code="QCOMP"
        )
        self.student_user = User.objects.create_user(
            email="stu.comp@q.edu", password="Password!123", full_name="Stu Comp"
        )
        self.tpo_user = User.objects.create_user(
            email="tpo.comp@q.edu", password="Password!123", full_name="TPO Comp"
        )
        self.recruiter_user = User.objects.create_user(
            email="rec.comp@q.edu", password="Password!123", full_name="Rec Comp"
        )
        with db_tenant_context(self.inst.id):
            InstitutionMembership.objects.create(
                institution=self.inst, user=self.student_user, role=MembershipRole.STUDENT
            )
            InstitutionMembership.objects.create(
                institution=self.inst, user=self.tpo_user, role=MembershipRole.TP_OFFICER
            )
            InstitutionMembership.objects.create(
                institution=self.inst, user=self.recruiter_user, role=MembershipRole.RECRUITER
            )
            self.student = StudentProfile.objects.create(
                institution=self.inst,
                user=self.student_user,
                enrollment_number="QC2026CS01",
                department="CS",
                graduation_year=2026,
            )
            self.tax = CompetencyTaxonomy.objects.create(
                institution=self.inst, skill_name="Django", category="Backend"
            )
            QuestionBankItem.objects.create(
                institution=self.inst,
                taxonomy_item=self.tax,
                skill_name="Django",
                difficulty="intermediate",
                question_type="sql_orm",
                title="Django N+1 Query Guard",
                prompt_template="Fix {{model}} N+1 query safely.",
                parameter_pool={"model": ["Order", "Invoice"]},
                expected_outcomes=["select_related", "institution_id"],
                max_marks=50,
            )

    def test_certificate_and_skill_claim_never_auto_verify_and_assign_challenge(self) -> None:
        self.client.force_authenticate(user=self.student_user)
        cert_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/evidence/",
            {
                "kind": "certificate",
                "title": "Django Backend Professional Certificate",
                "summary": "Completed external Django backend coursework certificate.",
                "claimed_skills": ["Django"],
            },
            format="json",
        )
        self.assertEqual(cert_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(cert_res.data["verification_status"], "submitted")

        with db_tenant_context(self.inst.id):
            comp = SkillCompetency.objects.get(
                institution=self.inst, student=self.student, skill_name="Django"
            )
            # Must move to assessment_pending (NEVER verified from certificate!)
            self.assertEqual(comp.verification_state, SkillCompetency.VerificationState.ASSESSMENT_PENDING)
            self.assertTrue(
                AssessmentAssignment.objects.filter(
                    institution=self.inst,
                    student=self.student,
                    target_skill="Django",
                    trigger_reason=AssessmentAssignment.TriggerReason.CERTIFICATE_UPLOAD,
                ).exists()
            )
            with self.assertRaises(ValidationError):
                comp.transition_to(
                    SkillCompetency.VerificationState.VERIFIED,
                    actor_type="certificate",
                    rationale="Illegal bypass",
                )

    def test_student_appeal_and_tpo_review_rbac(self) -> None:
        with db_tenant_context(self.inst.id):
            comp = SkillCompetency.objects.create(
                institution=self.inst,
                user=self.student_user,
                student=self.student,
                skill_name="PostgreSQL",
                verification_state=SkillCompetency.VerificationState.FAILED,
                confidence_score=42,
            )

        self.client.force_authenticate(user=self.student_user)
        # Student cannot verify own competency
        bad_rev = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/competencies/{comp.id}/review/",
            {"verification_state": "verified"},
            format="json",
        )
        self.assertEqual(bad_rev.status_code, status.HTTP_403_FORBIDDEN)

        # Student can submit appeal
        appeal_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/competencies/{comp.id}/appeal/",
            {"appeal_notes": "Fixed query plan and requesting second review."},
            format="json",
        )
        self.assertEqual(appeal_res.status_code, status.HTTP_200_OK)
        self.assertEqual(appeal_res.data["appeal_status"], "requested")

        # Recruiter cannot approve competency
        self.client.force_authenticate(user=self.recruiter_user)
        rec_rev = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/competencies/{comp.id}/review/",
            {"verification_state": "verified"},
            format="json",
        )
        self.assertEqual(rec_rev.status_code, status.HTTP_403_FORBIDDEN)

        # TPO can approve via pending_human_approval or trigger reassessment
        self.client.force_authenticate(user=self.tpo_user)
        tpo_rev = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/competencies/{comp.id}/review/",
            {
                "verification_state": "verified",
                "confidence_score": 88,
                "rationale": "Confirmed oral walkthrough and evidence artifacts.",
            },
            format="json",
        )
        self.assertEqual(tpo_rev.status_code, status.HTTP_200_OK)
        self.assertEqual(tpo_rev.data["verification_state"], "verified")
        self.assertEqual(tpo_rev.data["appeal_status"], "resolved")
