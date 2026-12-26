# Authentication & Identity Module

> **Status Summary:**
> - Custom email-first `accounts.User` model, `UserManager`, password hashing, `is_active` enforcement, profile endpoints (`/login/`, `/logout/`, `/me/`), and multi-institution `tenants` membership resolution: `IMPLEMENTED_AND_TESTED` (SQLite test DB).
> - PostgreSQL 16 integration verification: `IMPLEMENTED_NOT_FULLY_VERIFIED`.
> - Stateless JWT/token auth, MFA, rate limiting, institutional SSO (OIDC/SAML), and invitation HTTP endpoints: `PLANNED`.
> - Frontend web/mobile auth UI flows (`apps/web/src/features/authentication`, `apps/mobile/lib/features/authentication`): `SCAFFOLDED` (empty `.gitkeep` folders).

## Scope

- Django apps: `services/core-api/accounts`, `services/core-api/tenants`
- Web feature folder: `apps/web/src/features/authentication` (`SCAFFOLDED`)
- Mobile feature folder: `apps/mobile/lib/features/authentication` (`SCAFFOLDED`)

## Implemented Capabilities (`IMPLEMENTED_AND_TESTED`)

1. **Email-Based Authentication:** `accounts.User` sets `USERNAME_FIELD = "email"` with `REQUIRED_FIELDS = []`, normalizing emails to lowercase in `UserManager.normalize_email` and `User.clean()`.
2. **Secure Password Handling:** `UserManager.create_user()` and `create_superuser()` hash passwords via Django's `set_password()` and enforce `AUTH_PASSWORD_VALIDATORS`.
3. **Session Login / Logout & Active Status Enforcement:** `EmailLoginView` (`POST /api/v1/accounts/login/`) and `LogoutView` (`POST /api/v1/accounts/logout/`) manage Django session cookies; inactive accounts (`is_active=False`) are rejected with `401 Unauthorized` on login and `403 Forbidden` on tenant resolution.
4. **User Profile Metadata:** `full_name`, `phone_number`, `headline`, and `updated_at` on `accounts.User` exposed via `GET`/`PATCH /api/v1/accounts/me/`.
5. **Multi-Institution Memberships & Invitations:** Users can hold distinct roles across multiple `tenants.Institution` records (`tenants.InstitutionMembership`), and `tenants.InstitutionInvitation` supports SHA-256 `token_hash` issuance and atomic acceptance at the model/service layer.

## Known Gaps & Planned Enhancements (`PLANNED`)

- **JWT / Token Authentication:** Current API uses Django `SessionAuthentication` only; stateless JWT issuance, refresh rotation, and revocation are not implemented.
- **MFA & Institutional SSO:** Not implemented.
- **Rate Limiting & Lockout:** No DRF throttling or login brute-force lockout configured.
- **Invitation HTTP Endpoints:** `InstitutionInvitation.issue()` and `.accept()` exist as model methods only; no REST endpoints are exposed yet.
