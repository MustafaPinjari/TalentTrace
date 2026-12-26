"""M1 tests for Department, StudentImportBatch, StudentProfile lifecycle, and RBAC."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from audit.models import AuditEvent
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
                with transaction.atomic():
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


class StudentLifecycleAndImportAPITests(TestCase):
    """M2 API tests for onboarding, departments, filtering, pagination, CSV import, education & analytics."""

    def setUp(self) -> None:
        self.client = APIClient()
        self.inst_a = Institution.objects.create(name="M2 Alpha", slug="m2-a", code="M2A")
        self.inst_b = Institution.objects.create(name="M2 Beta", slug="m2-b", code="M2B")

        self.tpo_a = User.objects.create_user(email="m2.tpo.a@example.edu", password="Password!2026")
        self.admin_a = User.objects.create_user(email="m2.admin.a@example.edu", password="Password!2026")
        self.rec_a = User.objects.create_user(email="m2.rec.a@example.edu", password="Password!2026")
        self.unonboarded_stud = User.objects.create_user(
            email="m2.newstud@example.edu", password="Password!2026", full_name="New Student"
        )
        self.existing_stud = User.objects.create_user(
            email="m2.existstud@example.edu", password="Password!2026", full_name="Existing Student"
        )
        self.tpo_b = User.objects.create_user(email="m2.tpo.b@example.edu", password="Password!2026")

        with db_tenant_context(self.inst_a.id):
            InstitutionMembership.objects.create(
                institution=self.inst_a, user=self.tpo_a, role=MembershipRole.TP_OFFICER
            )
            InstitutionMembership.objects.create(
                institution=self.inst_a, user=self.admin_a, role=MembershipRole.UNIVERSITY_ADMIN
            )
            InstitutionMembership.objects.create(
                institution=self.inst_a, user=self.rec_a, role=MembershipRole.RECRUITER
            )
            InstitutionMembership.objects.create(
                institution=self.inst_a, user=self.unonboarded_stud, role=MembershipRole.STUDENT
            )
            InstitutionMembership.objects.create(
                institution=self.inst_a, user=self.existing_stud, role=MembershipRole.STUDENT
            )
            self.dept_cse = Department.objects.create(
                institution=self.inst_a, code="CSE", name="Computer Science"
            )
            self.prof_exist = StudentProfile.objects.create(
                institution=self.inst_a,
                user=self.existing_stud,
                department_ref=self.dept_cse,
                department=self.dept_cse.name,
                enrollment_number="M2EX01",
                graduation_year=2026,
                cgpa=Decimal("8.90"),
                is_recruiter_visible=True,
            )

        with db_tenant_context(self.inst_b.id):
            InstitutionMembership.objects.create(
                institution=self.inst_b, user=self.tpo_b, role=MembershipRole.TP_OFFICER
            )
            self.dept_b = Department.objects.create(
                institution=self.inst_b, code="BIO", name="Biotech"
            )

    def test_department_crud_and_cross_tenant_isolation(self) -> None:
        self.client.force_authenticate(user=self.tpo_a)
        create_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/departments/",
            {"code": "it", "name": "Information Tech"},
            format="json",
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(create_res.data["code"], "IT")
        dept_it_id = create_res.data["id"]

        # Patch CSE name syncs existing StudentProfile.department display string
        patch_res = self.client.patch(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/departments/{self.dept_cse.id}/",
            {"name": "Computer Science & AI"},
            format="json",
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        with db_tenant_context(self.inst_a.id):
            self.prof_exist.refresh_from_db()
        self.assertEqual(self.prof_exist.department, "Computer Science & AI")

        # Student & Admin cannot manage departments
        for unauthorized in (self.unonboarded_stud, self.admin_a, self.rec_a):
            self.client.force_authenticate(user=unauthorized)
            res = self.client.post(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/departments/",
                {"code": "EEE", "name": "Electrical"},
                format="json",
            )
            self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

        # Cross-tenant department access rejected
        self.client.force_authenticate(user=self.tpo_a)
        self.assertIn(
            self.client.get(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/departments/{self.dept_b.id}/"
            ).status_code,
            (status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND),
        )
        self.assertEqual(
            len(
                self.client.get(
                    f"/api/v1/tenants/institutions/{self.inst_a.id}/departments/"
                ).data
            ),
            2,
        )
        self.assertIsNotNone(dept_it_id)

    def test_student_onboarding_tpo_provisioning_and_suspended_recruiter_block(self) -> None:
        # 1. Unonboarded student self-onboards cleanly (cgpa locked to 0.00)
        self.client.force_authenticate(user=self.unonboarded_stud)
        onboard_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/students/onboard/",
            {
                "enrollment_number": "M2NEW01",
                "department_ref": str(self.dept_cse.id),
                "graduation_year": 2027,
                "github_username": "new-stud",
            },
            format="json",
        )
        self.assertEqual(onboard_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(onboard_res.data["cgpa"], "0.00")
        self.assertFalse(onboard_res.data["is_recruiter_visible"])

        # Duplicate self-onboard rejected 409
        dup_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/students/onboard/",
            {"enrollment_number": "M2NEW02", "department": "CSE"},
            format="json",
        )
        self.assertEqual(dup_res.status_code, status.HTTP_409_CONFLICT)

        # 2. TPO provisions another brand-new student user & profile
        self.client.force_authenticate(user=self.tpo_a)
        prov_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/students/",
            {
                "email": "m2.provisioned@example.edu",
                "full_name": "Provisioned Student",
                "enrollment_number": "M2PROV01",
                "department_ref": str(self.dept_cse.id),
                "graduation_year": 2026,
                "cgpa": "9.15",
                "is_recruiter_visible": True,
            },
            format="json",
        )
        self.assertEqual(prov_res.status_code, status.HTTP_201_CREATED)
        prov_id = prov_res.data["id"]

        # 3. TPO updates CGPA & suspends student; student cannot PATCH academic endpoint
        self.client.force_authenticate(user=self.unonboarded_stud)
        self.assertEqual(
            self.client.patch(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/students/{prov_id}/",
                {"cgpa": "9.99"},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.client.force_authenticate(user=self.tpo_a)
        acad_patch = self.client.patch(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/students/{prov_id}/",
            {"cgpa": "9.25", "status": StudentProfile.Status.SUSPENDED},
            format="json",
        )
        self.assertEqual(acad_patch.status_code, status.HTTP_200_OK)
        self.assertEqual(acad_patch.data["status"], "suspended")

        # Recruiter cannot see suspended student even when is_recruiter_visible=True
        self.client.force_authenticate(user=self.rec_a)
        rec_list = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/students/"
        )
        self.assertEqual([s["id"] for s in rec_list.data], [str(self.prof_exist.id)])
        self.assertEqual(
            self.client.get(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/students/{prov_id}/"
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_search_filter_pagination_and_analytics_endpoint(self) -> None:
        self.client.force_authenticate(user=self.tpo_a)
        self.client.post(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/students/",
            {
                "email": "m2.filter1@example.edu",
                "full_name": "Aarav Filter",
                "enrollment_number": "M2FILT01",
                "department": "Data Science",
                "graduation_year": 2027,
                "cgpa": "7.40",
            },
            format="json",
        )
        # Filter by min_cgpa + search query
        res = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/students/?min_cgpa=8.5&q=Existing"
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual([s["enrollment_number"] for s in res.data], ["M2EX01"])

        # Explicit pagination envelope when page_size supplied
        paged = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/students/?page=1&page_size=1&ordering=-cgpa"
        )
        self.assertEqual(paged.status_code, status.HTTP_200_OK)
        self.assertEqual(paged.data["count"], 2)
        self.assertEqual(len(paged.data["results"]), 1)
        self.assertEqual(paged.data["results"][0]["enrollment_number"], "M2EX01")

        # Analytics accessible to TPO and Admin, denied to Student/Recruiter
        analytics_res = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/students/analytics/"
        )
        self.assertEqual(analytics_res.status_code, status.HTTP_200_OK)
        self.assertEqual(analytics_res.data["total_students"], 2)

        self.client.force_authenticate(user=self.admin_a)
        self.assertEqual(
            self.client.get(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/students/analytics/"
            ).status_code,
            status.HTTP_200_OK,
        )
        self.client.force_authenticate(user=self.rec_a)
        self.assertEqual(
            self.client.get(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/students/analytics/"
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_csv_bulk_import_dry_run_formula_neutralization_and_commit(self) -> None:
        self.client.force_authenticate(user=self.tpo_a)
        csv_payload = (
            "email,full_name,enrollment_number,department_code,department,graduation_year,cgpa\n"
            "csv.one@example.edu,=CMD|Alice,M2CSV01,CSE,Computer Science,2026,8.80\n"
            "csv.two@example.edu,Bob Rao,M2CSV02,ECE,Electronics,2026,8.10\n"
        ).encode("utf-8")

        # 1. Dry-run validates without mutating StudentProfile
        dry_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/students/import/",
            {"file": SimpleUploadedFile("cohort.csv", csv_payload, content_type="text/csv"), "dry_run": "true"},
            format="multipart",
        )
        self.assertEqual(dry_res.status_code, status.HTTP_200_OK)
        self.assertEqual(dry_res.data["status"], "dry_run")
        self.assertEqual(dry_res.data["created_count"], 2)
        with db_tenant_context(self.inst_a.id):
            self.assertFalse(StudentProfile.objects.filter(enrollment_number="M2CSV01").exists())

        # 2. Invalid CSV fails atomically with 400 and rolls back partial row 1
        bad_csv = (
            "email,full_name,enrollment_number,department_code,department,graduation_year,cgpa\n"
            "csv.three@example.edu,Charlie,M2CSV03,CSE,Computer Science,2026,8.50\n"
            "not-an-email,Bad Row,M2CSV04,CSE,Computer Science,2026,12.50\n"
        ).encode("utf-8")
        bad_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/students/import/?dry_run=false",
            {"file": SimpleUploadedFile("bad.csv", bad_csv, content_type="text/csv")},
            format="multipart",
        )
        self.assertEqual(bad_res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(bad_res.data["status"], "failed")
        with db_tenant_context(self.inst_a.id):
            self.assertFalse(StudentProfile.objects.filter(enrollment_number="M2CSV03").exists())

        # 3. Live commit persists sanitized names (= stripped) and logs AuditEvent
        commit_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/students/import/?dry_run=false",
            {"file": SimpleUploadedFile("cohort.csv", csv_payload, content_type="text/csv")},
            format="multipart",
        )
        self.assertEqual(commit_res.status_code, status.HTTP_200_OK)
        self.assertEqual(commit_res.data["status"], "completed")
        self.assertEqual(commit_res.data["created_count"], 2)
        with db_tenant_context(self.inst_a.id):
            alice = StudentProfile.objects.select_related("user").get(enrollment_number="M2CSV01")
            self.assertFalse(alice.user.full_name.startswith("="))
            self.assertTrue(
                AuditEvent.objects.filter(
                    institution=self.inst_a, action="student.import_completed"
                ).exists()
            )

    def test_education_record_edit_delete_and_verification_lock(self) -> None:
        self.client.force_authenticate(user=self.existing_stud)
        created = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/students/education/",
            {"degree": "High School", "institution_name": "City High", "start_year": 2020, "end_year": 2022},
            format="json",
        )
        edu_id = created.data["id"]

        # Student can edit unverified record (cannot self-verify)
        patched = self.client.patch(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/students/education/{edu_id}/",
            {"grade": "94%", "is_verified_by_institution": True},
            format="json",
        )
        self.assertEqual(patched.status_code, status.HTTP_200_OK)
        self.assertFalse(patched.data["is_verified_by_institution"])
        self.assertEqual(patched.data["grade"], "94%")

        # TPO verifies record -> student locked out with 409 on edit or delete
        self.client.force_authenticate(user=self.tpo_a)
        verify_res = self.client.patch(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/students/education/{edu_id}/",
            {"is_verified_by_institution": True},
            format="json",
        )
        self.assertEqual(verify_res.status_code, status.HTTP_200_OK)
        self.assertTrue(verify_res.data["is_verified_by_institution"])

        self.client.force_authenticate(user=self.existing_stud)
        self.assertEqual(
            self.client.patch(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/students/education/{edu_id}/",
                {"grade": "99%"},
                format="json",
            ).status_code,
            status.HTTP_409_CONFLICT,
        )
        self.assertEqual(
            self.client.delete(
                f"/api/v1/tenants/institutions/{self.inst_a.id}/students/education/{edu_id}/"
            ).status_code,
            status.HTTP_409_CONFLICT,
        )
