"""Reusable DRF permission classes for multi-tenant RBAC and cross-tenant isolation."""

from __future__ import annotations

from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import SAFE_METHODS, BasePermission

from .models import InstitutionMembership, MembershipRole
from .permission_codes import role_has_permission
from .scoping import (
    get_object_institution_id,
    get_object_owner_id,
    resolve_verified_membership,
)


def _safe_membership(request, view) -> InstitutionMembership | None:
    try:
        return resolve_verified_membership(request, view=view)
    except PermissionDenied:
        return None


def _matches_tenant(obj, membership: InstitutionMembership) -> bool:
    obj_institution_id = get_object_institution_id(obj)
    return obj_institution_id is not None and obj_institution_id == membership.institution_id


class DenyCrossTenantAccess(BasePermission):
    """Object-level safeguard verifying every object belongs to the verified tenant."""

    message = "Cross-tenant access is denied."

    def has_object_permission(self, request, view, obj) -> bool:
        membership = _safe_membership(request, view)
        if membership is None:
            return False
        return _matches_tenant(obj, membership)


class IsActiveTenantMember(BasePermission):
    """Requires an authenticated, active user with a verified active institution membership."""

    message = "Active institution membership is required."

    def has_permission(self, request, view) -> bool:
        return _safe_membership(request, view) is not None

    def has_object_permission(self, request, view, obj) -> bool:
        membership = _safe_membership(request, view)
        if membership is None:
            return False
        return _matches_tenant(obj, membership)


class HasInstitutionRole(BasePermission):
    """Requires the verified membership to hold one of the allowed institution roles."""

    allowed_roles: tuple[str, ...] = ()
    message = "You do not have the required institution role for this action."

    def get_allowed_roles(self, view) -> tuple[str, ...]:
        return getattr(view, "allowed_institution_roles", self.allowed_roles)

    def has_permission(self, request, view) -> bool:
        membership = _safe_membership(request, view)
        if membership is None:
            return False
        return membership.role in self.get_allowed_roles(view)

    def has_object_permission(self, request, view, obj) -> bool:
        membership = _safe_membership(request, view)
        if membership is None:
            return False
        return (
            membership.role in self.get_allowed_roles(view)
            and _matches_tenant(obj, membership)
        )


class IsUniversityAdmin(HasInstitutionRole):
    """Grants access only to university administrators of the verified institution."""

    allowed_roles = (MembershipRole.UNIVERSITY_ADMIN,)
    message = "University administrator role in this institution is required."


class IsTPOfficerOrUniversityAdmin(HasInstitutionRole):
    """Grants access to T&P officers and university administrators of the verified institution."""

    allowed_roles = (
        MembershipRole.TP_OFFICER,
        MembershipRole.UNIVERSITY_ADMIN,
    )
    message = "T&P officer or university administrator role in this institution is required."


class IsStudentSelfOrInstitutionStaff(BasePermission):
    """Students access only their own records; T&P officers & admins access tenant records."""

    message = "Access restricted to record owner or authorized institutional staff."

    def has_permission(self, request, view) -> bool:
        membership = _safe_membership(request, view)
        if membership is None:
            return False
        return membership.role in {
            MembershipRole.STUDENT,
            MembershipRole.TP_OFFICER,
            MembershipRole.UNIVERSITY_ADMIN,
        }

    def has_object_permission(self, request, view, obj) -> bool:
        membership = _safe_membership(request, view)
        if membership is None or not _matches_tenant(obj, membership):
            return False

        if membership.role in {
            MembershipRole.TP_OFFICER,
            MembershipRole.UNIVERSITY_ADMIN,
        }:
            return True

        if membership.role == MembershipRole.STUDENT:
            return get_object_owner_id(obj) == request.user.id

        return False


class IsScopedRecruiterOrInstitutionStaff(BasePermission):
    """Recruiters receive explicitly scoped read access within their verified institution.

    Non-recruiter-visible records remain denied to recruiters, while T&P officers
    and university administrators retain authorized institutional visibility.
    """

    message = "Access requires explicit recruiter scope or institutional staff role."

    def has_permission(self, request, view) -> bool:
        membership = _safe_membership(request, view)
        if membership is None:
            return False
        if membership.role in {
            MembershipRole.TP_OFFICER,
            MembershipRole.UNIVERSITY_ADMIN,
        }:
            return True
        if membership.role == MembershipRole.RECRUITER:
            return request.method in SAFE_METHODS
        return False

    def has_object_permission(self, request, view, obj) -> bool:
        membership = _safe_membership(request, view)
        if membership is None or not _matches_tenant(obj, membership):
            return False

        if membership.role in {
            MembershipRole.TP_OFFICER,
            MembershipRole.UNIVERSITY_ADMIN,
        }:
            return True

        if membership.role == MembershipRole.RECRUITER and request.method in SAFE_METHODS:
            return (
                get_object_owner_id(obj) == request.user.id
                or bool(getattr(obj, "is_recruiter_visible", False))
            )

        return False


class HasPermissionCode(BasePermission):
    """Enforces centralized RBAC permission codes against the verified institution membership.

    Views can define `required_permission = "code"` or `permission_by_method = {"GET": "...", "POST": "..."}`,
    or pass an explicit `permission_code` via `HasPermissionCode.for_code("...")`.
    """

    permission_code: str | None = None
    message = "You do not have the required permission in this institution."

    @classmethod
    def for_code(cls, code: str):
        class _BoundPermission(cls):
            permission_code = code

        _BoundPermission.__name__ = f"HasPermissionCode_{code.replace('.', '_')}"
        return _BoundPermission

    def resolve_required_code(self, request, view) -> str | None:
        if self.permission_code:
            return self.permission_code
        by_method = getattr(view, "permission_by_method", None)
        if isinstance(by_method, dict):
            return by_method.get(request.method)
        return getattr(view, "required_permission", None)

    def has_permission(self, request, view) -> bool:
        membership = _safe_membership(request, view)
        if membership is None:
            return False
        code = self.resolve_required_code(request, view)
        if not code:
            return False
        return role_has_permission(membership.role, code)

    def has_object_permission(self, request, view, obj) -> bool:
        membership = _safe_membership(request, view)
        if membership is None or not _matches_tenant(obj, membership):
            return False
        code = self.resolve_required_code(request, view)
        if not code or not role_has_permission(membership.role, code):
            return False
        if membership.role == MembershipRole.STUDENT:
            owner_id = get_object_owner_id(obj)
            if owner_id is not None and owner_id != request.user.id:
                return False
        return True
