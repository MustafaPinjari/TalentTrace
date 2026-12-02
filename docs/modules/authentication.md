# Authentication & Identity Module

> **Status:** Custom `accounts.User` model **Implemented**; token endpoints, institutional SSO, and MFA are **Planned**.

## Scope

- Django app: `services/core-api/accounts`
- Web feature folder: `apps/web/src/features/authentication`
- Mobile feature folder: `apps/mobile/lib/features/authentication`

## Responsibilities

1. Email-first authentication (`USERNAME_FIELD = "email"` on `accounts.User`).
2. Role assignment (`student`, `placement_officer`, `recruiter`, `institution_admin`).
3. Multi-tenant membership resolution via `tenants` (**Planned**).
4. Token issuance, rotation, and session revocation (**Planned**).
