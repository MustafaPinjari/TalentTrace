"""Phase 3A/3B automated tests: QuestionBank, randomization, AST plagiarism, runner HMAC, and Code Defense."""

from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from assessments.engine import sign_runner_payload
from assessments.models import AssessmentAttempt, QuestionBankItem
from competencies.models import SkillCompetency
from students.models import StudentProfile
from tenants.models import Institution, InstitutionMembership, MembershipRole
from tenants.rls import db_tenant_context


@override_settings(
    SECURE_SSL_REDIRECT=False,
    SESSION_COOKIE_SECURE=False,
    CSRF_COOKIE_SECURE=False,
)
class AssessmentEngineTests(APITestCase):
    def setUp(self) -> None:
        self.inst = Institution.objects.create(
            name="Quasar Assessments", slug="quasar-ass", code="QASS"
        )
        self.stu1_user = User.objects.create_user(
            email="stu1@qass.edu", password="Password!123", full_name="Stu One"
        )
        self.stu2_user = User.objects.create_user(
            email="stu2@qass.edu", password="Password!123", full_name="Stu Two"
        )
        self.tpo_user = User.objects.create_user(
            email="tpo@qass.edu", password="Password!123", full_name="TPO Ass"
        )
        self.rec_user = User.objects.create_user(
            email="rec@qass.edu", password="Password!123", full_name="Rec Ass"
        )
        with db_tenant_context(self.inst.id):
            InstitutionMembership.objects.create(
                institution=self.inst, user=self.stu1_user, role=MembershipRole.STUDENT
            )
            InstitutionMembership.objects.create(
                institution=self.inst, user=self.stu2_user, role=MembershipRole.STUDENT
            )
            InstitutionMembership.objects.create(
                institution=self.inst, user=self.tpo_user, role=MembershipRole.TP_OFFICER
            )
            InstitutionMembership.objects.create(
                institution=self.inst, user=self.rec_user, role=MembershipRole.RECRUITER
            )
            self.stu1 = StudentProfile.objects.create(
                institution=self.inst,
                user=self.stu1_user,
                enrollment_number="QA01",
                department="CS",
                graduation_year=2026,
            )
            self.stu2 = StudentProfile.objects.create(
                institution=self.inst,
                user=self.stu2_user,
                enrollment_number="QA02",
                department="CS",
                graduation_year=2026,
            )
            QuestionBankItem.objects.create(
                institution=self.inst,
                skill_name="Django",
                difficulty="intermediate",
                question_type="sql_orm",
                title="Optimize Tenant Query",
                prompt_template="Implement scoped query for {{entity}} preventing N+1.",
                parameter_pool={"entity": ["DriveApplication", "EvidenceArtifact", "Offer"]},
                expected_outcomes=["institution_id", "select_related"],
                hidden_test_suite={"secret_key_marker": "HIDDEN_DO_NOT_LEAK"},
                max_marks=60,
                created_by=self.tpo_user,
            )
            QuestionBankItem.objects.create(
                institution=self.inst,
                skill_name="Django",
                difficulty="intermediate",
                question_type="security",
                title="Enforce RBAC Boundary",
                prompt_template="Prevent {{attack}} across tenants.",
                parameter_pool={"attack": ["IDOR", "header spoofing"]},
                expected_outcomes=["membership", "403"],
                hidden_test_suite={"secret_marker": "HIDDEN_SECURITY_TEST"},
                max_marks=40,
                created_by=self.tpo_user,
            )

    def test_randomized_start_hides_secrets_plagiarism_defense_and_review(self) -> None:
        # 1. Student blocked from QuestionBank
        self.client.force_authenticate(user=self.stu1_user)
        qb_res = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst.id}/assessments/question-bank/"
        )
        self.assertEqual(qb_res.status_code, status.HTTP_403_FORBIDDEN)

        # 2. Student claims Django -> auto-assigns randomized assignment
        claim_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/competencies/",
            {"skill_name": "Django", "category": "Backend", "claimed_level": "intermediate"},
            format="json",
        )
        self.assertEqual(claim_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(claim_res.data["verification_state"], "assessment_pending")

        assign_res = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst.id}/assessments/assignments/"
        )
        self.assertEqual(assign_res.status_code, status.HTTP_200_OK)
        assignment_id = assign_res.data[0]["id"]

        # 3. Student starts timed randomized attempt & receives zero hidden tests
        start_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/assessments/assignments/{assignment_id}/start/"
        )
        self.assertEqual(start_res.status_code, status.HTTP_201_CREATED)
        attempt_id = start_res.data["id"]
        self.assertEqual(len(start_res.data["question_snapshot"]), 2)
        self.assertNotIn("HIDDEN_DO_NOT_LEAK", str(start_res.data))
        self.assertNotIn("HIDDEN_SECURITY_TEST", str(start_res.data))

        # 4. Submit answers & code
        sample_code = (
            "def load_scoped(queryset, institution_id):\n"
            "    return queryset.filter(institution_id=institution_id).select_related('student')\n"
        )
        q_answers = {
            str(q["id"]): "Uses membership server check and returns 403 on cross-tenant filter"
            for q in start_res.data["question_snapshot"]
        }
        sub_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/assessments/attempts/{attempt_id}/submit/",
            {
                "submitted_code": sample_code,
                "submitted_answers": q_answers,
                "integrity_telemetry": {"paste_events_count": 1, "largest_paste_chars": 300, "focus_switches": 1},
            },
            format="json",
        )
        self.assertEqual(sub_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(sub_res.data["submission_sha256"]), 64)
        self.assertGreaterEqual(len(sub_res.data["code_defense_questions"]), 2)
        self.assertEqual(sub_res.data["integrity_status"], "advisory_flag")

        # 5. Peer submits identical structure with renamed variables -> AST plagiarism detects overlap without leaking code
        self.client.force_authenticate(user=self.stu2_user)
        self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/competencies/",
            {"skill_name": "Django", "category": "Backend", "claimed_level": "intermediate"},
            format="json",
        )
        a2_list = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst.id}/assessments/assignments/"
        ).data
        st2 = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/assessments/assignments/{a2_list[0]['id']}/start/"
        ).data
        renamed_code = (
            "def fetch_rows(qs, tenant_uuid):\n"
            "    return qs.filter(institution_id=tenant_uuid).select_related('student')\n"
        )
        sub2 = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/assessments/attempts/{st2['id']}/submit/",
            {"submitted_code": renamed_code, "submitted_answers": {}},
            format="json",
        )
        self.assertEqual(sub2.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(sub2.data["plagiarism_score"], 75)
        self.assertNotIn("load_scoped", str(sub2.data))

        # 6. Student & Recruiter cannot view full integrity detail; TPO can
        int_stu = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst.id}/assessments/attempts/{st2['id']}/integrity/"
        )
        self.assertEqual(int_stu.status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(user=self.rec_user)
        int_rec = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst.id}/assessments/attempts/{st2['id']}/integrity/"
        )
        self.assertEqual(int_rec.status_code, status.HTTP_403_FORBIDDEN)

        # 7. Code defense submission by Student 1 -> pending_human_approval, then TPO verifies
        self.client.force_authenticate(user=self.stu1_user)
        def_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/assessments/attempts/{attempt_id}/defense/",
            {
                "answers": [
                    {
                        "question_id": q["id"],
                        "answer": "Used select_related with institution_id filter to avoid N+1 SQL queries and isolate tenant rows.",
                    }
                    for q in sub_res.data["code_defense_questions"]
                ]
            },
            format="json",
        )
        self.assertEqual(def_res.status_code, status.HTTP_200_OK)
        self.assertIn("overall_score", def_res.data["code_defense_evaluation"])

        # 8. Signed runner callback updates deterministic score; invalid signature blocked
        bad_cb = self.client.post(
            "/api/v1/assessments/runner-callback/",
            {"submission_id": attempt_id, "status": "passed", "tests_total": 4, "tests_passed": 4, "duration_ms": 120},
            format="json",
            HTTP_X_RUNNER_SIGNATURE="forged",
        )
        self.assertEqual(bad_cb.status_code, status.HTTP_403_FORBIDDEN)

        cb_payload = {
            "job_id": str(sub_res.data["runner_job_id"] or attempt_id),
            "submission_id": attempt_id,
            "status": "passed",
            "tests_total": 4,
            "tests_passed": 4,
            "duration_ms": 120,
            "completed_at": "2026-12-27T10:00:00Z",
        }
        good_cb = self.client.post(
            f"/api/v1/assessments/runner-callback/?institution_id={self.inst.id}",
            cb_payload,
            format="json",
            HTTP_X_RUNNER_SIGNATURE=sign_runner_payload(cb_payload),
        )
        self.assertEqual(good_cb.status_code, status.HTTP_200_OK)

        # 9. TPO reviews & passes attempt -> SkillCompetency becomes human verified
        self.client.force_authenticate(user=self.tpo_user)
        rev_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst.id}/assessments/attempts/{attempt_id}/review/",
            {"status": "passed", "score": 90, "evaluator_notes": "Solid Django ORM & Code Defense"},
            format="json",
        )
        self.assertEqual(rev_res.status_code, status.HTTP_200_OK)
        with db_tenant_context(self.inst.id):
            comp = SkillCompetency.objects.get(
                institution=self.inst, student=self.stu1, skill_name="Django"
            )
            self.assertEqual(comp.verification_state, SkillCompetency.VerificationState.VERIFIED)
            self.assertIsNotNone(comp.verified_at)
