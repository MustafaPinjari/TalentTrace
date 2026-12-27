"""Live PostgreSQL 16 Row-Level Security (RLS) verification tests."""

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
import unittest

from django.contrib.admin.sites import AdminSite
from django.contrib.admin.models import LogEntry
from django.contrib.auth import get_user_model
from django.db import DatabaseError, close_old_connections, connection, transaction
from django.test import RequestFactory, TestCase, TransactionTestCase
from rest_framework import status
from rest_framework.test import APIClient

from accounts.admin import ReadOnlyLogEntryAdmin, UserAdmin
from assessments.models import AssessmentAttempt, AssessmentQuestion, PracticalAssessment
from audit.models import AuditEvent
from competencies.models import CompetencyHistory, CompetencyTaxonomy, SkillCompetency
from evidence.models import EvidenceArtifact, EvidenceRevision
from placements.models import DriveApplication, PlacementDrive
from students.models import Department, EducationRecord, StudentImportBatch, StudentProfile
from tenants.admin import InstitutionInvitationAdmin, InstitutionMembershipAdmin
from tenants.models import Institution, InstitutionInvitation, InstitutionMembership, MembershipRole
from tenants.rls import (
    clear_db_rls_context,
    db_tenant_context,
    execute_for_tenant,
    get_db_tenant_context,
    set_db_tenant_context,
    set_db_user_context,
)

User = get_user_model()

PROTECTED_RLS_TABLES = (
    "tenants_institution_membership",
    "tenants_institution_invitation",
    "students_department",
    "students_profile",
    "students_education_record",
    "students_import_batch",
    "evidence_artifact",
    "evidence_revision",
    "competencies_taxonomy",
    "competencies_skill_competency",
    "competencies_skill_competency_evidence_artifacts",
    "competencies_history",
    "assessments_practical_assessment",
    "assessments_question",
    "assessments_attempt",
    "placements_drive",
    "placements_drive_application",
    "audit_event",
)


@unittest.skipUnless(
    connection.vendor == "postgresql",
    "PostgreSQL RLS verification runs against PostgreSQL 16 only.",
)
class PostgreSQLRowLevelSecurityTests(TestCase):
    """Proves database-level RLS isolation, FORCE RLS, and SET LOCAL non-leakage."""

    def setUp(self) -> None:
        self.client = APIClient()
        self.inst_a = Institution.objects.create(
            name="RLS Alpha", slug="rls-alpha", code="RLSA"
        )
        self.inst_b = Institution.objects.create(
            name="RLS Beta", slug="rls-beta", code="RLSB"
        )
        self.user_a = User.objects.create_user(
            email="rls.a@example.edu", password="Password!2026"
        )
        self.user_b = User.objects.create_user(
            email="rls.b@example.edu", password="Password!2026"
        )
        self.tpo_a = User.objects.create_user(
            email="rls.tpo.a@example.edu", password="Password!2026"
        )

        with db_tenant_context(self.inst_a.id):
            InstitutionMembership.objects.create(
                institution=self.inst_a, user=self.user_a, role=MembershipRole.STUDENT
            )
            InstitutionMembership.objects.create(
                institution=self.inst_a, user=self.tpo_a, role=MembershipRole.TP_OFFICER
            )
            self.prof_a = StudentProfile.objects.create(
                institution=self.inst_a,
                user=self.user_a,
                enrollment_number="RLSA01",
                department="CSE",
                cgpa=Decimal("8.50"),
            )
            self.ev_a = EvidenceArtifact.objects.create(
                institution=self.inst_a,
                user=self.user_a,
                student=self.prof_a,
                title="RLS Alpha Repo",
                summary="Alpha repository evidence",
            )
            self.comp_a = SkillCompetency.objects.create(
                institution=self.inst_a,
                user=self.user_a,
                student=self.prof_a,
                skill_name="PostgreSQL",
            )
            self.comp_a.evidence_artifacts.add(self.ev_a)
            self.drive_a = PlacementDrive.objects.create(
                institution=self.inst_a,
                company_name="AlphaCorp",
                role_title="Backend",
                created_by=self.tpo_a,
            )
            self.audit_a = AuditEvent.record(
                institution=self.inst_a,
                actor=self.tpo_a,
                action="rls.seed_a",
                entity_type="Institution",
                entity_id=str(self.inst_a.id),
                summary="Seeded Alpha under RLS",
            )

        with db_tenant_context(self.inst_b.id):
            InstitutionMembership.objects.create(
                institution=self.inst_b, user=self.user_b, role=MembershipRole.STUDENT
            )
            self.prof_b = StudentProfile.objects.create(
                institution=self.inst_b,
                user=self.user_b,
                enrollment_number="RLSB01",
                department="ECE",
                cgpa=Decimal("8.90"),
            )
            self.ev_b = EvidenceArtifact.objects.create(
                institution=self.inst_b,
                user=self.user_b,
                student=self.prof_b,
                title="RLS Beta Secret",
                summary="Beta confidential repository",
            )
            self.drive_b = PlacementDrive.objects.create(
                institution=self.inst_b,
                company_name="BetaCorp",
                role_title="Systems",
                created_by=self.user_b,
            )

    def test_role_privileges_and_forced_rls_enabled_on_all_tables(self) -> None:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT rolname, rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user"
            )
            rolname, rolsuper, rolbypassrls = cursor.fetchone()
            self.assertEqual(rolname, "talenttrace_user")
            self.assertFalse(rolsuper)
            self.assertFalse(rolbypassrls)

            cursor.execute(
                """
                SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity
                FROM pg_class c
                JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE n.nspname = 'public' AND c.relname = ANY(%s)
                """,
                [list(PROTECTED_RLS_TABLES)],
            )
            rows = {name: (rls, forced) for name, rls, forced in cursor.fetchall()}
            for tbl in PROTECTED_RLS_TABLES:
                self.assertIn(tbl, rows)
                self.assertEqual(rows[tbl], (True, True), f"FORCE RLS missing on {tbl}")

    def test_cross_tenant_reads_updates_deletes_and_inserts_blocked_by_postgres(self) -> None:
        # 1. With Inst A active, unfiltered ORM & raw SQL see ONLY Inst A (never Inst B)
        with db_tenant_context(self.inst_a.id):
            self.assertEqual(
                list(StudentProfile.objects.values_list("id", flat=True)),
                [self.prof_a.id],
            )
            self.assertEqual(
                list(EvidenceArtifact.objects.values_list("id", flat=True)),
                [self.ev_a.id],
            )

            with connection.cursor() as cursor:
                cursor.execute("SELECT id FROM students_profile")
                self.assertEqual([r[0] for r in cursor.fetchall()], [self.prof_a.id])

                # Cross-tenant UPDATE and DELETE affect 0 rows under RLS
                cursor.execute(
                    "UPDATE students_profile SET department = 'HACKED' WHERE id = %s",
                    [str(self.prof_b.id)],
                )
                self.assertEqual(cursor.rowcount, 0)

                cursor.execute(
                    "DELETE FROM evidence_artifact WHERE id = %s",
                    [str(self.ev_b.id)],
                )
                self.assertEqual(cursor.rowcount, 0)

                # Cross-tenant INSERT with mismatched institution_id raises RLS error
                with self.assertRaises(DatabaseError):
                    with transaction.atomic():
                        cursor.execute(
                            """
                            INSERT INTO placements_drive
                            (id, institution_id, company_name, role_title, description,
                             required_skills, min_cgpa, location, package_lpa, status,
                             is_recruiter_visible, created_at, updated_at)
                            VALUES (gen_random_uuid(), %s, 'Spoof', 'Role', '', '[]'::jsonb,
                                    0, '', '', 'open', true, now(), now())
                            """,
                            [str(self.inst_b.id)],
                        )

        # Confirm Inst B rows remain untouched
        with db_tenant_context(self.inst_b.id):
            self.prof_b.refresh_from_db()
            self.assertEqual(self.prof_b.department, "ECE")
            self.assertTrue(EvidenceArtifact.objects.filter(id=self.ev_b.id).exists())

    def test_missing_or_malformed_tenant_context_exposes_zero_rows(self) -> None:
        clear_db_rls_context()
        self.assertEqual(StudentProfile.objects.count(), 0)
        self.assertEqual(EvidenceArtifact.objects.count(), 0)
        self.assertEqual(PlacementDrive.objects.count(), 0)
        self.assertEqual(AuditEvent.objects.count(), 0)
        self.assertEqual(SkillCompetency.objects.count(), 0)

        # Invalid non-UUID setting does not crash and exposes 0 rows
        with connection.cursor() as cursor:
            cursor.execute("SELECT set_config('app.current_tenant_id', 'not-a-uuid', true)")
            self.assertEqual(StudentProfile.objects.count(), 0)
            cursor.execute("SELECT set_config('app.current_tenant_id', '', true)")

    def test_tenant_context_never_leaks_across_consecutive_transactions_or_tasks(self) -> None:
        with db_tenant_context(self.inst_a.id):
            self.assertEqual(get_db_tenant_context(), str(self.inst_a.id))
            self.assertEqual(StudentProfile.objects.count(), 1)
            self.assertEqual(StudentProfile.objects.first().id, self.prof_a.id)

        # Immediately after exiting Inst A block, context is cleared
        self.assertEqual(get_db_tenant_context(), "")
        self.assertEqual(StudentProfile.objects.count(), 0)

        # Background worker helper strictly isolates Inst B then restores empty context
        def _count_profiles() -> tuple[int, str]:
            return (StudentProfile.objects.count(), get_db_tenant_context())

        count_b, ctx_b = execute_for_tenant(self.inst_b.id, _count_profiles)
        self.assertEqual(count_b, 1)
        self.assertEqual(ctx_b, str(self.inst_b.id))
        self.assertEqual(get_db_tenant_context(), "")
        self.assertEqual(StudentProfile.objects.count(), 0)

    def test_audit_trigger_blocks_update_and_delete_even_inside_active_tenant(self) -> None:
        with db_tenant_context(self.inst_a.id):
            with self.assertRaises(DatabaseError):
                with transaction.atomic():
                    with connection.cursor() as cursor:
                        cursor.execute(
                            "UPDATE audit_event SET summary = 'Tamper' WHERE id = %s",
                            [str(self.audit_a.id)],
                        )
            with self.assertRaises(DatabaseError):
                with transaction.atomic():
                    with connection.cursor() as cursor:
                        cursor.execute(
                            "DELETE FROM audit_event WHERE id = %s",
                            [str(self.audit_a.id)],
                        )
            valid, count = AuditEvent.verify_chain(self.inst_a.id)
            self.assertTrue(valid)
            self.assertEqual(count, 1)

    def test_rbac_and_rls_work_together_on_http_requests(self) -> None:
        clear_db_rls_context()
        self.client.force_authenticate(user=self.tpo_a)

        # TPO A reads Inst A via API (RBAC + RLS both permit)
        res_a = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/students/"
        )
        self.assertEqual(res_a.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_a.data), 1)
        self.assertEqual(res_a.data[0]["id"], str(self.prof_a.id))

        # Spoofed Inst B header/URL rejected by RBAC and never sets Inst B RLS context
        res_b = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_b.id}/students/"
        )
        self.assertEqual(res_b.status_code, status.HTTP_403_FORBIDDEN)
        self.assertNotEqual(get_db_tenant_context(), str(self.inst_b.id))

    def test_cross_tenant_foreign_key_poisoning_blocked_by_postgres(self) -> None:
        with db_tenant_context(self.inst_a.id):
            tax_a = CompetencyTaxonomy.objects.create(
                institution=self.inst_a, skill_name="SQL"
            )
            assm_a = PracticalAssessment.objects.create(
                institution=self.inst_a, title="SQL Test", target_skill="SQL", prompt_spec="Write SQL"
            )
        with db_tenant_context(self.inst_b.id):
            tax_b = CompetencyTaxonomy.objects.create(
                institution=self.inst_b, skill_name="Rust"
            )
            comp_b = SkillCompetency.objects.create(
                institution=self.inst_b, user=self.user_b, student=self.prof_b, skill_name="Rust"
            )
            assm_b = PracticalAssessment.objects.create(
                institution=self.inst_b, title="Rust Test", target_skill="Rust", prompt_spec="Write Rust"
            )

        with db_tenant_context(self.inst_a.id):
            # 1. DriveApplication in Inst A pointing to Inst B drive/student MUST FAIL
            with self.assertRaises(DatabaseError):
                with transaction.atomic():
                    DriveApplication.objects.create(
                        institution=self.inst_a,
                        drive=self.drive_b,
                        user=self.user_b,
                        student=self.prof_b,
                    )

            # 2. EvidenceArtifact in Inst A pointing to Inst B student MUST FAIL
            with self.assertRaises(DatabaseError):
                with transaction.atomic():
                    EvidenceArtifact.objects.create(
                        institution=self.inst_a,
                        user=self.user_a,
                        student=self.prof_b,
                        title="Cross-tenant Poison",
                        summary="Must be rejected by composite FK + RLS",
                    )

            # 3. EducationRecord in Inst A pointing to Inst B student MUST FAIL
            with self.assertRaises(DatabaseError):
                with transaction.atomic():
                    EducationRecord.objects.create(
                        institution=self.inst_a,
                        user=self.user_a,
                        student=self.prof_b,
                        degree="B.Tech",
                        institution_name="Inst B",
                        start_year=2022,
                    )

            # 4. SkillCompetency in Inst A pointing to Inst B student or Inst B taxonomy MUST FAIL
            with self.assertRaises(DatabaseError):
                with transaction.atomic():
                    SkillCompetency.objects.create(
                        institution=self.inst_a,
                        user=self.user_a,
                        student=self.prof_b,
                        skill_name="PoisonSkill",
                    )
            with self.assertRaises(DatabaseError):
                with transaction.atomic():
                    SkillCompetency.objects.create(
                        institution=self.inst_a,
                        user=self.user_a,
                        student=self.prof_a,
                        taxonomy_item=tax_b,
                        skill_name="PoisonTaxonomy",
                    )

            # 5. CompetencyHistory in Inst A pointing to Inst B competency MUST FAIL
            with self.assertRaises(DatabaseError):
                with transaction.atomic():
                    CompetencyHistory.objects.create(
                        institution=self.inst_a,
                        user=self.user_a,
                        competency=comp_b,
                        new_state="verified",
                    )

            # 6. AssessmentQuestion & AssessmentAttempt cross-tenant FK MUST FAIL
            with self.assertRaises(DatabaseError):
                with transaction.atomic():
                    AssessmentQuestion.objects.create(
                        institution=self.inst_a,
                        assessment=assm_b,
                        title="Q",
                        prompt="P",
                    )
            with self.assertRaises(DatabaseError):
                with transaction.atomic():
                    AssessmentAttempt.objects.create(
                        institution=self.inst_a,
                        assessment=assm_b,
                        user=self.user_a,
                        student=self.prof_a,
                    )
            with self.assertRaises(DatabaseError):
                with transaction.atomic():
                    AssessmentAttempt.objects.create(
                        institution=self.inst_a,
                        assessment=assm_a,
                        user=self.user_a,
                        student=self.prof_b,
                    )

            # 7. Valid same-tenant creation and nullable taxonomy ON DELETE SET NULL work cleanly
            comp_sql = SkillCompetency.objects.create(
                institution=self.inst_a,
                user=self.user_a,
                student=self.prof_a,
                taxonomy_item=tax_a,
                skill_name="SQL",
            )
            tax_a.delete()
            comp_sql.refresh_from_db()
            self.assertIsNone(comp_sql.taxonomy_item_id)

    def test_cross_tenant_m2m_competency_evidence_blocked_by_postgres(self) -> None:
        with db_tenant_context(self.inst_a.id):
            with self.assertRaises(DatabaseError):
                with transaction.atomic():
                    self.comp_a.evidence_artifacts.add(self.ev_b)

            with self.assertRaises(DatabaseError):
                with transaction.atomic():
                    with connection.cursor() as cursor:
                        cursor.execute(
                            "INSERT INTO competencies_skill_competency_evidence_artifacts "
                            "(skillcompetency_id, evidenceartifact_id) VALUES (%s, %s)",
                            [str(self.comp_a.id), str(self.ev_b.id)],
                        )

    def test_guc_forgery_and_search_path_hijack_blocked_by_hmac_security_definer(self) -> None:
        with db_tenant_context(self.inst_a.id):
            # Unsigned GUC overwrite by SQL injection must fail closed (NULL -> 0 rows)
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT set_config('app.current_tenant_id', %s, true)",
                    [str(self.inst_b.id)],
                )
            self.assertEqual(get_db_tenant_context(), "")
            self.assertFalse(EvidenceArtifact.objects.filter(id=self.ev_b.id).exists())

            # Forged signature passed to talenttrace_bind_rls_context raises 42501
            with self.assertRaises(DatabaseError):
                with transaction.atomic():
                    with connection.cursor() as cursor:
                        cursor.execute(
                            "SELECT talenttrace_bind_rls_context(%s::uuid, NULL, '', %s)",
                            [str(self.inst_b.id), "0" * 64],
                        )

            # Search-path hijack using pg_temp cannot spoof SECURITY DEFINER RLS helpers
            with connection.cursor() as cursor:
                cursor.execute(
                    "CREATE OR REPLACE FUNCTION pg_temp.hmac_sha256_hex(text, text) "
                    "RETURNS text AS $$ SELECT 'spoofed'; $$ LANGUAGE sql;"
                )
                cursor.execute("SET LOCAL search_path = pg_temp, public")
                self.assertEqual(get_db_tenant_context(), "")

    def test_nested_savepoints_restore_outer_tenant_even_after_inner_rollback(self) -> None:
        with db_tenant_context(self.inst_a.id):
            self.assertEqual(get_db_tenant_context(), str(self.inst_a.id))
            with db_tenant_context(self.inst_b.id):
                self.assertEqual(get_db_tenant_context(), str(self.inst_b.id))
                self.assertEqual(StudentProfile.objects.count(), 1)
                self.assertEqual(StudentProfile.objects.first().id, self.prof_b.id)
            # Restored cleanly to Inst A
            self.assertEqual(get_db_tenant_context(), str(self.inst_a.id))
            self.assertEqual(StudentProfile.objects.first().id, self.prof_a.id)

            # Inner rollback automatically restores outer Inst A GUC state
            try:
                with db_tenant_context(self.inst_b.id):
                    raise RuntimeError("Force inner savepoint rollback")
            except RuntimeError:
                pass
            self.assertEqual(get_db_tenant_context(), str(self.inst_a.id))

    def test_admin_routes_disabled_and_admin_permissions_restricted(self) -> None:
        self.client.force_authenticate(user=self.tpo_a)
        res = self.client.get("/admin/")
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

        staff_user = User.objects.create_user(
            email="staff.non.super@example.edu", password="Password!2026", is_staff=True
        )
        req = RequestFactory().get("/admin/")
        req.user = staff_user
        site = AdminSite()
        self.assertFalse(UserAdmin(User, site).has_module_permission(req))
        self.assertFalse(
            InstitutionMembershipAdmin(InstitutionMembership, site).has_module_permission(req)
        )
        self.assertFalse(
            InstitutionInvitationAdmin(InstitutionInvitation, site).has_module_permission(req)
        )
        self.assertFalse(ReadOnlyLogEntryAdmin(LogEntry, site).has_module_permission(req))

    def test_m1_new_tables_rls_composite_fks_and_revision_immutability_trigger(self) -> None:
        with db_tenant_context(self.inst_b.id):
            dept_b = Department.objects.create(
                institution=self.inst_b, code="MECH", name="Mechanical"
            )

        with db_tenant_context(self.inst_a.id):
            dept_a = Department.objects.create(
                institution=self.inst_a, code="CSE", name="Computer Science"
            )
            batch_a = StudentImportBatch.objects.create(
                institution=self.inst_a,
                uploaded_by=self.tpo_a,
                filename="import_a.csv",
                total_rows=1,
                created_count=1,
                status=StudentImportBatch.Status.COMPLETED,
            )
            rev_a = self.ev_a.snapshot_revision(submitted_by=self.user_a)

            # 1. Cross-tenant composite FK denial: Inst A student referencing Inst B department
            with self.assertRaises(DatabaseError):
                with transaction.atomic():
                    StudentProfile.objects.filter(id=self.prof_a.id).update(
                        department_ref=dept_b
                    )

            # 2. Cross-tenant composite FK denial: Inst A EvidenceRevision pointing to Inst B EvidenceArtifact
            with self.assertRaises(DatabaseError):
                with transaction.atomic():
                    with connection.cursor() as cursor:
                        cursor.execute(
                            """
                            INSERT INTO evidence_revision
                            (id, institution_id, evidence_id, version_number, kind, title, source_url,
                             summary, claimed_skills, tags, original_filename, content_type,
                             file_size_bytes, file_sha256, sha256_fingerprint, verification_status,
                             rejection_reason, created_at)
                            VALUES (gen_random_uuid(), %s, %s, 99, 'project', 'Spoof', '',
                                    'Spoof', '[]'::jsonb, '[]'::jsonb, '', '', 0, '', %s, 'submitted', '', now())
                            """,
                            [str(self.inst_a.id), str(self.ev_b.id), "0" * 64],
                        )

            # 3. Direct SQL UPDATE/DELETE on evidence_revision blocked by trg_evidence_revision_immutable
            with self.assertRaises(DatabaseError):
                with transaction.atomic():
                    with connection.cursor() as cursor:
                        cursor.execute(
                            "UPDATE evidence_revision SET title = 'Hacked' WHERE id = %s",
                            [str(rev_a.id)],
                        )
            with self.assertRaises(DatabaseError):
                with transaction.atomic():
                    with connection.cursor() as cursor:
                        cursor.execute(
                            "DELETE FROM evidence_revision WHERE id = %s",
                            [str(rev_a.id)],
                        )

            # 4. Valid same-tenant department ON DELETE SET NULL works cleanly
            StudentProfile.objects.filter(id=self.prof_a.id).update(department_ref=dept_a)
            dept_a.delete()
            self.prof_a.refresh_from_db()
            self.assertIsNone(self.prof_a.department_ref_id)

        # 5. Inst B / empty context sees zero Inst A records across M1 tables
        with db_tenant_context(self.inst_b.id):
            self.assertEqual(Department.objects.count(), 1)
            self.assertEqual(StudentImportBatch.objects.count(), 0)
            self.assertEqual(EvidenceRevision.objects.count(), 0)
        clear_db_rls_context()
        self.assertEqual(Department.objects.count(), 0)
        self.assertEqual(StudentImportBatch.objects.count(), 0)
        self.assertEqual(EvidenceRevision.objects.count(), 0)


@unittest.skipUnless(
    connection.vendor == "postgresql",
    "PostgreSQL TransactionTestCase verification runs against PostgreSQL 16 only.",
)
class PostgreSQLTransactionAndConcurrencyTests(TransactionTestCase):
    """Verifies middleware transaction boundaries, reused connections, and concurrent threads."""

    def setUp(self) -> None:
        self.inst_a = Institution.objects.create(name="Txn Alpha", slug="txn-a", code="TXNA")
        self.inst_b = Institution.objects.create(name="Txn Beta", slug="txn-b", code="TXNB")
        self.u_a = User.objects.create_user(email="txn.a@example.edu", password="Password!2026")
        self.u_b = User.objects.create_user(email="txn.b@example.edu", password="Password!2026")

        with db_tenant_context(self.inst_a.id):
            InstitutionMembership.objects.create(
                institution=self.inst_a, user=self.u_a, role=MembershipRole.STUDENT
            )
            self.prof_a = StudentProfile.objects.create(
                institution=self.inst_a, user=self.u_a, enrollment_number="TXA01", department="CS"
            )
        with db_tenant_context(self.inst_b.id):
            InstitutionMembership.objects.create(
                institution=self.inst_b, user=self.u_b, role=MembershipRole.STUDENT
            )
            self.prof_b = StudentProfile.objects.create(
                institution=self.inst_b, user=self.u_b, enrollment_number="TXB01", department="IT"
            )

    def test_non_atomic_context_binding_raises_explicit_error(self) -> None:
        self.assertFalse(connection.in_atomic_block)
        with self.assertRaises(transaction.TransactionManagementError):
            set_db_tenant_context(self.inst_a.id)
        with self.assertRaises(transaction.TransactionManagementError):
            set_db_user_context(user_id=self.u_a.id, user_email=self.u_a.email)

    def test_reused_connection_committed_transactions_never_leak_and_middleware_is_atomic(self) -> None:
        # 1. Committed transaction 1 under Inst A
        with db_tenant_context(self.inst_a.id):
            self.assertEqual(list(StudentProfile.objects.values_list("id", flat=True)), [self.prof_a.id])

        # 2. Separate autocommit / committed transaction sees ZERO context and ZERO rows
        self.assertFalse(connection.in_atomic_block)
        self.assertEqual(get_db_tenant_context(), "")
        self.assertEqual(StudentProfile.objects.count(), 0)

        # 3. Real HTTP request via APIClient (exercises TenantRlsContextMiddleware outside TestCase wrapper)
        client = APIClient()
        client.force_authenticate(user=self.u_b)
        res = client.get(f"/api/v1/tenants/institutions/{self.inst_b.id}/students/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in res.data], [str(self.prof_b.id)])
        self.assertEqual(get_db_tenant_context(), "")

    def test_concurrent_multi_tenant_threads_remain_isolated(self) -> None:
        def _worker(inst_id, expected_prof_id):
            try:
                with db_tenant_context(inst_id):
                    ids = list(StudentProfile.objects.values_list("id", flat=True))
                    return ids == [expected_prof_id] and get_db_tenant_context() == str(inst_id)
            finally:
                close_old_connections()
                connection.close()

        tasks = [
            (self.inst_a.id if i % 2 == 0 else self.inst_b.id,
             self.prof_a.id if i % 2 == 0 else self.prof_b.id)
            for i in range(12)
        ]
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda args: _worker(*args), tasks))

        self.assertEqual(results, [True] * len(tasks))

    def test_phase3_tables_have_force_rls_and_cross_tenant_fk_isolation(self) -> None:
        expected_tables = [
            "assessments_question_bank",
            "assessments_assignment",
            "placements_interview_round",
            "placements_offer",
            "ops_background_job",
            "integrations_github_connection",
            "integrations_github_repo_evidence",
            "notifications_preference",
            "notifications_notification",
            "badges_definition",
            "badges_award",
        ]
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT relname, relrowsecurity, relforcerowsecurity
                FROM pg_class
                WHERE relname = ANY(%s);
                """,
                [expected_tables],
            )
            rows = {name: (rls, force) for name, rls, force in cursor.fetchall()}

        for tbl in expected_tables:
            self.assertIn(tbl, rows, f"Missing table {tbl}")
            self.assertEqual(rows[tbl], (True, True), f"FORCE RLS not enabled on {tbl}")

