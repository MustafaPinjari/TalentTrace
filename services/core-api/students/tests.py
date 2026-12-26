"""M1 tests for Department, StudentImportBatch, StudentProfile lifecycle, and RBAC."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase

from students.models import Department, EducationRecord, StudentImportBatch, StudentProfile
from tenants.models import Institution, InstitutionMembership, MembershipRole
from tenants.permission_codes import role_has_permission
from tenants.rls import db_tenant_context

User = get_user_model()


class StudentM1SchemaAndPermissionTests(TestCase):
    """Verifies M1 student schema additions, tenant invariants, and student.profile.manage RBAC."""

    def setUp(self) -> None:
        self.inst_a = Institution.objects.create(
            name="M1 Student Alpha", slug="m1-stud-a", code="M1SA"
        )
        self.inst_b = Institution.objects.create(
            name="M1 Student Beta", slug="m1-stud-b", code="M1SB"
        )
        self.user_a = User.objects.create_user(
            email="m1.stud.a@example.edu", password="Password!2026", full_name="Student A"
        )
        self.user_b = User.objects.create_user(
            email="m1.stud.b@example.edu", password="Password!2026", full_name="Student B"
        )
        self.tpo_a = User.objects.create_user(
            email="m1.tpo.a@example.edu", password="Password!2026", full_name="TPO A"
        )

    def test_department_normalization_uniqueness_and_profile_sync(self) -> None:
        with db_tenant_context(self.inst_a.id):
            dept_a = Department.objects.create(
                institution=self.inst_a,
                code=" cse ",
                name=" Computer Science & Engineering ",
            )
            self.assertEqual(dept_a.code, "CSE")
            self.assertEqual(dept_a.name, "Computer Science & Engineering")

            with self.assertRaises(IntegrityError):
                Department.objects.create(
                    institution=self.inst_a,
                    code="CSE",
                    name="Duplicate CSE",
                )

            profile = StudentProfile.objects.create(
                institution=self.inst_a,
                user=self.user_a,
                department_ref=dept_a,
                enrollment_number="M1001",
                graduation_year=2026,
                cgpa=Decimal("8.50"),
                is_recruiter_visible=True,
                created_by=self.tpo_a,
            )
            self.assertEqual(profile.department, "Computer Science & Engineering")
            self.assertEqual(profile.status, StudentProfile.Status.ACTIVE)

            edu = EducationRecord.objects.create(
                institution=self.inst_a,
                user=self.user_a,
                student=profile,
                degree="B.Tech",
                institution_name=self.inst_a.name,
                start_year=2022,
            )
            self.assertTrue(edu.is_recruiter_visible)

            # Suspended student profile blocks recruiter visibility automatically
            profile.status = StudentProfile.Status.SUSPENDED
            profile.save(update_fields=["status", "updated_at"])
            edu.refresh_from_db()
            self.assertFalse(edu.is_recruiter_visible)

        # Same code "CSE" is permitted in another institution
        with db_tenant_context(self.inst_b.id):
            dept_b = Department.objects.create(
                institution=self.inst_b,
                code="CSE",
                name="Computer Science",
            )
            self.assertEqual(dept_b.code, "CSE")

    def test_cross_tenant_department_rejected_by_model_clean(self) -> None:
        with db_tenant_context(self.inst_b.id):
            dept_b = Department.objects.create(
                institution=self.inst_b,
                code="ECE",
                name="Electronics",
            )
        with db_tenant_context(self.inst_a.id):
            invalid_profile = StudentProfile(
                institution=self.inst_a,
                user=self.user_a,
                department_ref=dept_b,
                enrollment_number="M1999",
                department="Electronics",
            )
            with self.assertRaises(ValidationError):
                invalid_profile.clean()

    def test_student_import_batch_and_permission_code_matrix(self) -> None:
        with db_tenant_context(self.inst_a.id):
            batch = StudentImportBatch.objects.create(
                institution=self.inst_a,
                uploaded_by=self.tpo_a,
                filename="cohort_2026.csv",
                total_rows=10,
                created_count=9,
                error_count=1,
                errors_summary=[{"row": 4, "error": "Invalid CGPA"}],
                status=StudentImportBatch.Status.COMPLETED,
            )
            self.assertEqual(batch.institution_id, self.inst_a.id)
            self.assertEqual(batch.created_count, 9)

        self.assertTrue(role_has_permission(MembershipRole.TP_OFFICER, "student.profile.manage"))
        self.assertFalse(role_has_permission(MembershipRole.STUDENT, "student.profile.manage"))
        self.assertFalse(role_has_permission(MembershipRole.RECRUITER, "student.profile.manage"))
        self.assertFalse(
            role_has_permission(MembershipRole.UNIVERSITY_ADMIN, "student.profile.manage")
        )
