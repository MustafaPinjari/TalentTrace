# Mobile Authentication & RBAC Architecture (`apps/mobile`, Phase 6)

**Framework:** Flutter 3.47 (`flutter_riverpod` + `dio` + `go_router`)

---

## 1. Security & Routing Architecture

```mermaid
flowchart LR
    Login["LoginScreen (/login)"] --> Repo["MobileApiRepository (/accounts/csrf/ + /accounts/login/)"]
    Repo --> Jar["SessionCookieJar (sessionid + X-CSRFToken)"]
    Jar --> Me["GET /api/v1/accounts/me/ (Verified Memberships + Permissions)"]
    Me --> Router["GoRouter Guard (appRouterProvider)"]
    Router -->|student| S["StudentDashboardScreen"]
    Router -->|tp_officer| T["TpoDashboardScreen"]
    Router -->|recruiter| R["RecruiterDashboardScreen"]
    Router -->|university_admin| A["AdminDashboardScreen"]
    Router -->|401 Session Expired| Login
```

---

## 2. Implemented Capabilities

- **Centralized `Dio` Auth Client ([api_client.dart](../../apps/mobile/lib/core/networking/api_client.dart)):** Automatically absorbs `Set-Cookie` (`sessionid`, `csrftoken`), injects `Cookie` and `X-CSRFToken` on state-changing requests, translates HTTP `401` into session expiration (clearing local session state and redirecting to `/login`), and surfaces HTTP `403` RBAC denials cleanly.
- **Verified Membership & Multi-Institution Context ([auth_provider.dart](../../apps/mobile/lib/features/authentication/auth_provider.dart)):** Resolves active role and permission codes strictly from `/accounts/me/` and supports institution switching with automatic route re-evaluation via [app_router.dart](../../apps/mobile/lib/core/routing/app_router.dart).
- **Four Distinct Role Dashboards ([role_dashboards.dart](../../apps/mobile/lib/features/profile/role_dashboards.dart), [role_dashboard_scaffold.dart](../../apps/mobile/lib/shared/role_dashboard_scaffold.dart)):** Queries live `/tenants/institutions/<id>/dashboard/` metrics using `X-Institution-Id`, renders granted server permission codes, enforces role-route parity (`403` mismatch guard), and displays honest status notices for downstream mobile screens.

## 3. Verified Scope vs. Remaining Mobile Work

- **Verified:** `flutter analyze --no-pub` (`No issues found`) and 2 widget/state tests (`Unauthenticated user lands on TalentTrace sign-in screen`, `Role routing, multi-institution switching, and 401 session expiration`) in [widget_test.dart](../../apps/mobile/test/widget_test.dart).
- **Remaining Mobile Work (`SCAFFOLDED`):** Interactive mobile forms for evidence submission, skill-gap drilldowns, and offline/secure-enclave credential persistence (`flutter_secure_storage`) remain pending for full mobile feature parity.
