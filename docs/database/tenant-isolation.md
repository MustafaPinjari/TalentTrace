# Multi-Tenant Isolation Strategy

> **Status Summary:** Application-layer multi-tenancy (`Institution`, `InstitutionMembership`, `InstitutionInvitation`, `TenantScopedModel`, `resolve_verified_membership`, `scope_queryset_for_membership`, and DRF object-level permissions) is `IMPLEMENTED_AND_TESTED` (9 tests in `tenants/tests.py` on SQLite test DB). Live PostgreSQL 16 verification is `IMPLEMENTED_NOT_FULLY_VERIFIED`, and database-enforced PostgreSQL Row-Level Security (RLS) is `PLANNED`.

## Isolation Architecture

1. **Multi-Institution Membership Model (`IMPLEMENTED_AND_TESTED`):**
   - One `accounts.User` can belong to multiple `tenants.Institution` records via `tenants.InstitutionMembership`, holding an institution-specific `MembershipRole` and active/inactive `MembershipStatus`.
   - `InstitutionMembership.objects.active()` filters strictly for `is_active=True`, `status='active'`, `institution__is_active=True`, and `user__is_active=True`.
2. **Server-Side Tenant Resolution — Never Trust Client Tenant IDs (`IMPLEMENTED_AND_TESTED`):**
   - URL kwargs (`<uuid:institution_id>`) and optional `X-Institution-Id` headers act solely as **selectors** to disambiguate which of a user's memberships is active for a request.
   - `tenants.scoping.resolve_verified_membership(request, view)` queries the database for an active `InstitutionMembership` belonging to `request.user`.
   - Requests with missing memberships, inactive memberships, invalid UUIDs, conflicting URL vs. header selectors, or multi-institution ambiguity without a selector fail with `403 Forbidden` (`PermissionDenied`).
   - Write endpoints (`_reject_mismatched_client_tenant`) reject request payloads containing `institution`, `institution_id`, or `tenant_id` values that differ from the verified membership's `institution_id`.
3. **Reusable QuerySet & Model Scoping (`IMPLEMENTED_AND_TESTED`):**
   - `tenants.models.TenantScopedModel` provides an abstract base class with an `institution` ForeignKey and `TenantScopedQuerySet` for downstream domain apps.
   - `tenants.scoping.scope_queryset_for_membership()` filters by `institution_id` and role:
     - `university_admin` / `tp_officer`: all rows within `membership.institution_id`.
     - `student`: rows within `membership.institution_id` matching `owner_field=membership.user`.
     - `recruiter`: rows within `membership.institution_id` matching an explicit `recruiter_filter` (or `.none()` if none provided).
4. **Object-Level Guardrails (`IMPLEMENTED_AND_TESTED`):**
   - Every DRF permission class in `tenants/permissions.py` checks `get_object_institution_id(obj) == membership.institution_id` in `has_object_permission`, preventing cross-tenant IDOR even if an object UUID from another institution is supplied in the URL.
5. **Known Isolation Gaps (`PLANNED`):**
   - PostgreSQL Row-Level Security (RLS) policies are not yet implemented; isolation relies on Django ORM scoping and DRF permission classes.
   - Downstream domain apps (`students`, `evidence`, `competencies`, `placements`, `assessments`, `audit`) do not yet have models wired to `TenantScopedModel`.

## Editable Multi-Tenant Scoping Flow

```mermaid
flowchart LR
    Req["Incoming Request<br/>(Authenticated User + Optional Selector)"]
    Verify["resolve_verified_membership()<br/>Queries active InstitutionMembership in DB"]
    Deny["403 Forbidden<br/>(No active membership / mismatch / ambiguous)"]
    Perm["DRF Role &amp; Object Permissions<br/>(tenants/permissions.py)"]
    Scope["scope_queryset_for_membership()<br/>Filters by verified institution_id &amp; role"]

    Req --> Verify
    Verify -- "Verified active membership" --> Perm
    Verify -- "Missing / inactive / spoofed" --> Deny
    Perm -- "Authorized &amp; same tenant" --> Scope
    Perm -- "Wrong role or cross-tenant" --> Deny
```
