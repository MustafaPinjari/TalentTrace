"""Server-side tenant resolution and queryset scoping utilities.

Never trusts client-supplied tenant IDs without verifying an active
InstitutionMembership record for the authenticated user.
"""

from __future__ import annotations

import uuid
from typing import Any

from rest_framework.exceptions import PermissionDenied

from .models import InstitutionMembership, MembershipRole
from .rls import set_db_tenant_context, set_db_user_context


def _parse_uuid(raw_value: Any, label: str) -> uuid.UUID:
    if isinstance(raw_value, uuid.UUID):
        return raw_value
    try:
        return uuid.UUID(str(raw_value))
    except (TypeError, ValueError) as exc:
        raise PermissionDenied(f"Invalid {label} identifier.") from exc


def get_object_institution_id(obj: Any) -> uuid.UUID | None:
    """Extract the institution UUID from a tenant-owned object if present."""
    if hasattr(obj, "institution_id"):
        return obj.institution_id
    institution = getattr(obj, "institution", None)
    if institution is not None and hasattr(institution, "id"):
        return institution.id
    # Support Institution instances directly
    if obj.__class__.__name__ == "Institution" and hasattr(obj, "id"):
        return obj.id
    return None


def get_object_owner_id(obj: Any) -> uuid.UUID | None:
    """Extract the owning user UUID from a user-scoped object if present."""
    if hasattr(obj, "user_id"):
        return obj.user_id
    user = getattr(obj, "user", None)
    if user is not None and hasattr(user, "id"):
        return user.id
    if hasattr(obj, "created_by_id"):
        return obj.created_by_id
    created_by = getattr(obj, "created_by", None)
    if created_by is not None and hasattr(created_by, "id"):
        return created_by.id
    return None


def resolve_verified_membership(
    request,
    view=None,
) -> InstitutionMembership:
    """Resolve and cache the authenticated user's verified InstitutionMembership.

    Client-supplied selectors (URL kwargs or X-Institution-Id header) are treated
    strictly as disambiguators and verified against active database memberships.
    """
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated or not user.is_active:
        raise PermissionDenied("Authentication with an active account is required.")

    kwarg_institution_id = None
    if view is not None and hasattr(view, "kwargs"):
        kwarg_institution_id = view.kwargs.get("institution_id")

    header_institution_id = request.META.get("HTTP_X_INSTITUTION_ID")

    selected_id: uuid.UUID | None = None
    if kwarg_institution_id is not None and header_institution_id is not None:
        parsed_kwarg = _parse_uuid(kwarg_institution_id, "institution")
        parsed_header = _parse_uuid(header_institution_id, "X-Institution-Id")
        if parsed_kwarg != parsed_header:
            raise PermissionDenied("Conflicting institution context selectors.")
        selected_id = parsed_kwarg
    elif kwarg_institution_id is not None:
        selected_id = _parse_uuid(kwarg_institution_id, "institution")
    elif header_institution_id is not None:
        selected_id = _parse_uuid(header_institution_id, "X-Institution-Id")

    cache_key = (user.id, selected_id)
    cached = getattr(request, "_verified_membership_cache", None)
    if cached is not None and cached[0] == cache_key:
        set_db_tenant_context(
            cached[1].institution_id,
            user_id=user.id,
            user_email=getattr(user, "email", ""),
        )
        return cached[1]

    set_db_user_context(user_id=user.id, user_email=getattr(user, "email", ""))
    active_memberships = InstitutionMembership.objects.active().select_related(
        "institution", "user"
    ).filter(user=user)

    if selected_id is not None:
        membership = active_memberships.filter(institution_id=selected_id).first()
        if membership is None:
            raise PermissionDenied(
                "You do not have an active membership for this institution."
            )
    else:
        candidates = list(active_memberships[:2])
        if not candidates:
            raise PermissionDenied(
                "No active institution membership found for this user."
            )
        if len(candidates) > 1:
            raise PermissionDenied(
                "Multiple active institution memberships found; specify an authorized institution."
            )
        membership = candidates[0]

    set_db_tenant_context(
        membership.institution_id,
        user_id=user.id,
        user_email=getattr(user, "email", ""),
    )
    request._verified_membership_cache = (cache_key, membership)
    return membership


def scope_queryset_for_membership(
    queryset,
    membership: InstitutionMembership,
    *,
    owner_field: str = "user",
    recruiter_filter: dict[str, Any] | None = None,
):
    """Apply mandatory tenant and role-based filtering to a QuerySet."""
    if not membership.is_effective:
        return queryset.none()

    scoped = queryset.filter(institution_id=membership.institution_id)
    if membership.role in {
        MembershipRole.UNIVERSITY_ADMIN,
        MembershipRole.TP_OFFICER,
    }:
        return scoped
    if membership.role == MembershipRole.STUDENT:
        return scoped.filter(**{owner_field: membership.user})
    if membership.role == MembershipRole.RECRUITER:
        if recruiter_filter:
            return scoped.filter(**recruiter_filter)
        return scoped.none()
    return queryset.none()


class TenantScopedViewMixin:
    """Mixin for DRF views operating within a verified institution context."""

    owner_field = "user"
    recruiter_filter: dict[str, Any] | None = None

    def get_verified_membership(self) -> InstitutionMembership:
        return resolve_verified_membership(self.request, view=self)

    def scope_queryset(self, queryset):
        membership = self.get_verified_membership()
        return scope_queryset_for_membership(
            queryset,
            membership,
            owner_field=self.owner_field,
            recruiter_filter=self.recruiter_filter,
        )
