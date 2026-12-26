# Production Authentication Security Design (Phase 4)

**Active Mechanism:** Django `SessionAuthentication` (`accounts/views.py`, `config/settings.py`)

---

## 1. Implemented Authentication Controls

| Control | Configuration (`services/core-api/config/settings.py`) | Verification |
|---|---|---|
| **HttpOnly & SameSite Cookies** | `SESSION_COOKIE_HTTPONLY = True`, `SESSION_COOKIE_SAMESITE = "Lax"` | Verified in `accounts.tests` (`sessionid` cookie assertion) |
| **Session Expiration** | `SESSION_COOKIE_AGE = 28800` (8 hours configurable via env) | Configured |
| **CSRF Protection** | `CsrfViewMiddleware`, `/api/v1/accounts/csrf/`, `CSRF_COOKIE_SAMESITE = "Lax"`, `CSRF_TRUSTED_ORIGINS` | Verified via SPA & Flutter cookie/CSRF client |
| **Brute-Force Throttling** | `LoginRateThrottle` (`ScopedRateThrottle`, scope `"login"`, default `15/min`) on `EmailLoginView` + DRF `AnonRateThrottle` / `UserRateThrottle` | Verified (`429 Too Many Requests` test in `accounts.tests`) |
| **Secure Logout & Audit** | `logout(request)` invalidates session server-side; login/failure/logout emit sanitized `AuditEvent` records | Verified (`accounts.tests`) |
| **HTTPS / HSTS / Browser Headers** | `SECURE_CONTENT_TYPE_NOSNIFF = True`, `X_FRAME_OPTIONS = "DENY"`, `SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"`; `SECURE_SSL_REDIRECT`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, and `SECURE_HSTS_SECONDS=31536000` default enabled whenever `DJANGO_DEBUG=False` | Enforced via environment settings |
| **Password Validation** | All 4 Django `AUTH_PASSWORD_VALIDATORS` + `UserManager.create_user()` `full_clean()` | Active |

---

## 2. Architectural Evaluation: Session vs. JWT, OIDC/SAML, and MFA

1. **Why `SessionAuthentication` is Retained:**
   - TalentTrace's primary web portal (`apps/web`) uses same-origin Next.js API rewrites (`/api/core/*`), enabling immediate server-side session revocation on logout, membership deactivation, or password reset without storing bearer JWTs in browser `localStorage` or managing distributed token blacklists.
   - Mobile (`apps/mobile`) communicates cleanly over HTTPS/cookies via `Dio` `SessionCookieJar`.
2. **Recommended Future Additions (`PLANNED`):**
   - **Institutional SSO (OIDC / SAML 2.0):** Add university identity federation for campus rollout (`accounts` adapter) mapping verified university email claims cleanly to `InstitutionMembership`.
   - **MFA (TOTP / WebAuthn):** Recommended specifically for privileged `tp_officer` and `university_admin` memberships prior to multi-institution production onboarding.
   - **JWT Bearer Option (Scoped Mobile/Partner API):** Only needed if external HRIS/ATS webhooks or stateless mobile clients later require short-lived opaque/JWT tokens backed by refresh-token rotation.
