from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import connection
from django.test import RequestFactory, TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.test import APIClient

from tenants.models import (
    Institution,
    InstitutionInvitation,
    InstitutionMembership,
    InvitationStatus,
    MembershipRole,
    MembershipStatus,
)
from tenants.rls import db_tenant_context, db_user_context
from tenants.scoping import resolve_verified_membership, scope_queryset_for_membership

User = get_user_model()


class MultiTenantModelsAndScopingTests(TestCase):
    """Tests for institutions, multi-institution memberships, invitations, and scoping."""

    def setUp(self) -> None:
        self.inst_alpha = Institution.objects.create(
            name="Alpha Institute of Technology",
            slug="alpha-tech",
            code="ALPHA",
            domain="alpha.example.edu",
        )
        self.inst_beta = Institution.objects.create(
            name="Beta Engineering College",
            slug="beta-eng",
            code="BETA",
            domain="beta.example.edu",
        )
        self.multi_user = User.objects.create_user(
            email="multi@example.edu",
            password="Password!2026",
            full_name="Multi Tenant User",
        )
        self.factory = RequestFactory()

    def test_single_user_can_hold_different_roles_across_multiple_institutions(self) -> None:
        with db_tenant_context(self.inst_alpha.id):
            m_alpha = InstitutionMembership.objects.create(
                institution=self.inst_alpha,
                user=self.multi_user,
                role=MembershipRole.STUDENT,
            )
        with db_tenant_context(self.inst_beta.id):
            m_beta = InstitutionMembership.objects.create(
                institution=self.inst_beta,
                user=self.multi_user,
                role=MembershipRole.TP_OFFICER,
            )
        with db_user_context(user_id=self.multi_user.id, user_email=self.multi_user.email):
            self.assertEqual(self.multi_user.institution_memberships.count(), 2)
        self.assertEqual(m_alpha.role, MembershipRole.STUDENT)
        self.assertEqual(m_beta.role, MembershipRole.TP_OFFICER)

    def test_inactive_membership_excluded_from_active_manager_and_scoping(self) -> None:
        with db_tenant_context(self.inst_alpha.id):
            membership = InstitutionMembership.objects.create(
                institution=self.inst_alpha,
                user=self.multi_user,
                role=MembershipRole.STUDENT,
            )
            self.assertTrue(membership.is_effective)
            self.assertEqual(InstitutionMembership.objects.active().count(), 1)

            membership.deactivate(MembershipStatus.INACTIVE)
            membership.refresh_from_db()
            self.assertFalse(membership.is_effective)
            self.assertEqual(InstitutionMembership.objects.active().count(), 0)
            self.assertEqual(
                scope_queryset_for_membership(
                    InstitutionMembership.objects.all(), membership
                ).count(),
                0,
            )

    def test_invitation_lifecycle_and_validations(self) -> None:
        invited_user = User.objects.create_user(
            email="invitee@alpha.example.edu",
            password="Password!2026",
        )
        other_user = User.objects.create_user(
            email="wrong@alpha.example.edu",
            password="Password!2026",
        )

        with db_tenant_context(self.inst_alpha.id):
            invitation, raw_token = InstitutionInvitation.issue(
                institution=self.inst_alpha,
                email="Invitee@Alpha.Example.Edu",
                role=MembershipRole.TP_OFFICER,
                invited_by=self.multi_user,
            )
        self.assertEqual(
            invitation.token_hash, InstitutionInvitation.hash_token(raw_token)
        )

        # Wrong user email cannot accept invitation
        with self.assertRaises(ValidationError):
            invitation.accept(other_user)

        membership = invitation.accept(invited_user)
        with db_tenant_context(self.inst_alpha.id):
            invitation.refresh_from_db()
        self.assertEqual(invitation.status, InvitationStatus.ACCEPTED)
        self.assertTrue(membership.is_effective)
        self.assertEqual(membership.role, MembershipRole.TP_OFFICER)

        # Expired invitation cannot be accepted
        with db_tenant_context(self.inst_beta.id):
            expired_inv, _ = InstitutionInvitation.issue(
                institution=self.inst_beta,
                email="other@beta.example.edu",
                role=MembershipRole.RECRUITER,
            )
            expired_inv.expires_at = timezone.now() - timedelta(hours=1)
            expired_inv.save(update_fields=["expires_at"])
        with self.assertRaises(ValidationError):
            expired_inv.accept(
                User.objects.create_user(
                    email="other@beta.example.edu",
                    password="Password!2026",
                )
            )

    def test_client_supplied_tenant_selector_is_never_trusted_without_membership(self) -> None:
        with db_tenant_context(self.inst_alpha.id):
            InstitutionMembership.objects.create(
                institution=self.inst_alpha,
                user=self.multi_user,
                role=MembershipRole.STUDENT,
            )

        # Spoofing Beta's UUID in X-Institution-Id is denied
        req = self.factory.get(
            "/api/v1/tenants/institutions/",
            HTTP_X_INSTITUTION_ID=str(self.inst_beta.id),
        )
        req.user = self.multi_user
        with self.assertRaises(PermissionDenied):
            resolve_verified_membership(req)

        # Ambiguous multi-institution user without selector is denied
        with db_tenant_context(self.inst_beta.id):
            InstitutionMembership.objects.create(
                institution=self.inst_beta,
                user=self.multi_user,
                role=MembershipRole.TP_OFFICER,
            )
        req_ambiguous = self.factory.get("/api/v1/tenants/institutions/")
        req_ambiguous.user = self.multi_user
        with self.assertRaises(PermissionDenied):
            resolve_verified_membership(req_ambiguous)

        # Valid selector resolves the exact verified membership
        req_valid = self.factory.get(
            "/api/v1/tenants/institutions/",
            HTTP_X_INSTITUTION_ID=str(self.inst_beta.id),
        )
        req_valid.user = self.multi_user
        resolved = resolve_verified_membership(req_valid)
        self.assertEqual(resolved.institution_id, self.inst_beta.id)
        self.assertEqual(resolved.role, MembershipRole.TP_OFFICER)


class TenantAPIPermissionAndIsolationTests(TestCase):
    """End-to-end DRF API permission and cross-tenant isolation tests."""

    def setUp(self) -> None:
        self.client = APIClient()

        self.inst_a = Institution.objects.create(
            name="University A", slug="univ-a", code="UNIVA"
        )
        self.inst_b = Institution.objects.create(
            name="University B", slug="univ-b", code="UNIVB"
        )

        self.admin_a = User.objects.create_user(
            email="admin.a@example.edu", password="Password!2026"
        )
        self.officer_a = User.objects.create_user(
            email="officer.a@example.edu", password="Password!2026"
        )
        self.student_a1 = User.objects.create_user(
            email="student.a1@example.edu", password="Password!2026"
        )
        self.student_a2 = User.objects.create_user(
            email="student.a2@example.edu", password="Password!2026"
        )
        self.recruiter_a = User.objects.create_user(
            email="recruiter.a@example.edu", password="Password!2026"
        )
        self.admin_b = User.objects.create_user(
            email="admin.b@example.edu", password="Password!2026"
        )
        self.unassigned_user = User.objects.create_user(
            email="outsider@example.edu", password="Password!2026"
        )

        with db_tenant_context(self.inst_a.id):
            self.m_admin_a = InstitutionMembership.objects.create(
                institution=self.inst_a,
                user=self.admin_a,
                role=MembershipRole.UNIVERSITY_ADMIN,
            )
            self.m_officer_a = InstitutionMembership.objects.create(
                institution=self.inst_a,
                user=self.officer_a,
                role=MembershipRole.TP_OFFICER,
                is_recruiter_visible=True,
            )
            self.m_student_a1 = InstitutionMembership.objects.create(
                institution=self.inst_a,
                user=self.student_a1,
                role=MembershipRole.STUDENT,
                is_recruiter_visible=False,
            )
            self.m_student_a2 = InstitutionMembership.objects.create(
                institution=self.inst_a,
                user=self.student_a2,
                role=MembershipRole.STUDENT,
                is_recruiter_visible=True,
            )
            self.m_recruiter_a = InstitutionMembership.objects.create(
                institution=self.inst_a,
                user=self.recruiter_a,
                role=MembershipRole.RECRUITER,
            )
        with db_tenant_context(self.inst_b.id):
            self.m_admin_b = InstitutionMembership.objects.create(
                institution=self.inst_b,
                user=self.admin_b,
                role=MembershipRole.UNIVERSITY_ADMIN,
            )

    def test_student_can_access_only_own_records_within_institution(self) -> None:
        self.client.force_authenticate(user=self.student_a1)

        # List endpoint returns strictly student_a1's own membership
        list_res = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/memberships/"
        )
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_res.data), 1)
        self.assertEqual(list_res.data[0]["id"], str(self.m_student_a1.id))

        # Self detail succeeds
        own_res = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/memberships/{self.m_student_a1.id}/"
        )
        self.assertEqual(own_res.status_code, status.HTTP_200_OK)

        # Another student's detail in same institution is denied
        peer_res = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/memberships/{self.m_student_a2.id}/"
        )
        self.assertEqual(peer_res.status_code, status.HTTP_403_FORBIDDEN)

        # Student cannot assign memberships or view recruiter directory
        assign_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/memberships/",
            {"user_id": str(self.unassigned_user.id), "role": MembershipRole.STUDENT},
            format="json",
        )
        self.assertEqual(assign_res.status_code, status.HTTP_403_FORBIDDEN)

        dir_res = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/directory/"
        )
        self.assertEqual(dir_res.status_code, status.HTTP_403_FORBIDDEN)

    def test_tp_officer_has_institutional_read_visibility_and_cross_tenant_denial(self) -> None:
        self.client.force_authenticate(user=self.officer_a)

        list_res = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/memberships/"
        )
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_res.data), 5)

        student_detail = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/memberships/{self.m_student_a1.id}/"
        )
        self.assertEqual(student_detail.status_code, status.HTTP_200_OK)

        # T&P officer cannot assign roles (University Admin only)
        assign_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/memberships/",
            {"user_id": str(self.unassigned_user.id), "role": MembershipRole.STUDENT},
            format="json",
        )
        self.assertEqual(assign_res.status_code, status.HTTP_403_FORBIDDEN)

        # Cross-tenant access to University B is denied
        cross_res = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_b.id}/memberships/"
        )
        self.assertEqual(cross_res.status_code, status.HTTP_403_FORBIDDEN)

    def test_recruiter_has_explicitly_scoped_access_only(self) -> None:
        self.client.force_authenticate(user=self.recruiter_a)

        # Directory returns only self + explicitly recruiter-visible records
        dir_res = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/directory/"
        )
        self.assertEqual(dir_res.status_code, status.HTTP_200_OK)
        returned_ids = {item["id"] for item in dir_res.data}
        self.assertEqual(
            returned_ids,
            {
                str(self.m_recruiter_a.id),
                str(self.m_officer_a.id),
                str(self.m_student_a2.id),
            },
        )
        self.assertNotIn(str(self.m_student_a1.id), returned_ids)

        # Object-level check on recruiter-visible record succeeds
        visible_res = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/directory/{self.m_student_a2.id}/"
        )
        self.assertEqual(visible_res.status_code, status.HTTP_200_OK)

        # Object-level check on non-visible student record is denied
        hidden_res = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/directory/{self.m_student_a1.id}/"
        )
        self.assertEqual(hidden_res.status_code, status.HTTP_403_FORBIDDEN)

        # Recruiter cannot access private membership management endpoints
        priv_res = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/memberships/{self.m_student_a1.id}/"
        )
        self.assertEqual(priv_res.status_code, status.HTTP_403_FORBIDDEN)

    def test_university_admin_can_assign_and_manage_within_own_tenant_only(self) -> None:
        self.client.force_authenticate(user=self.admin_a)

        # Admin assigns unassigned_user to University A
        assign_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/memberships/",
            {
                "user_id": str(self.unassigned_user.id),
                "role": MembershipRole.STUDENT,
                "is_recruiter_visible": False,
            },
            format="json",
        )
        self.assertEqual(assign_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(assign_res.data["institution_id"], str(self.inst_a.id))

        # Admin cannot inject another tenant_id in payload
        spoof_payload_res = self.client.post(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/memberships/",
            {
                "tenant_id": str(self.inst_b.id),
                "user_id": str(self.unassigned_user.id),
                "role": MembershipRole.STUDENT,
            },
            format="json",
        )
        self.assertEqual(spoof_payload_res.status_code, status.HTTP_403_FORBIDDEN)

        # Admin A cannot read or modify University B or University B's memberships
        cross_inst_res = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_b.id}/"
        )
        self.assertEqual(cross_inst_res.status_code, status.HTTP_403_FORBIDDEN)

        cross_obj_res = self.client.patch(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/memberships/{self.m_admin_b.id}/",
            {"role": MembershipRole.STUDENT},
            format="json",
        )
        # PostgreSQL RLS hides cross-tenant object existence (404); app RBAC denies 403
        expected_cross_obj_status = (
            status.HTTP_404_NOT_FOUND
            if connection.vendor == "postgresql"
            else status.HTTP_403_FORBIDDEN
        )
        self.assertEqual(cross_obj_res.status_code, expected_cross_obj_status)

    def test_deactivated_membership_and_conflicting_headers_are_denied(self) -> None:
        self.client.force_authenticate(user=self.officer_a)

        # Conflicting X-Institution-Id header vs URL kwarg is rejected
        conflict_res = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/memberships/",
            HTTP_X_INSTITUTION_ID=str(self.inst_b.id),
        )
        self.assertEqual(conflict_res.status_code, status.HTTP_403_FORBIDDEN)

        # Deactivating officer_a's membership immediately revokes API access
        with db_tenant_context(self.inst_a.id):
            self.m_officer_a.deactivate(MembershipStatus.REVOKED)
        revoked_res = self.client.get(
            f"/api/v1/tenants/institutions/{self.inst_a.id}/memberships/"
        )
        self.assertEqual(revoked_res.status_code, status.HTTP_403_FORBIDDEN)
