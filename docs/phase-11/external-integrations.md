# Phase 11 — External Integrations, Communications & Identity

## 1. Institutional SSO (OIDC & SAML 2.0)

- Endpoints in [sso_views.py](file:///C:/Users/mustafa/Desktop/TalentTrace/services/core-api/tenants/sso_views.py):
  - `GET/POST /institutions/<id>/sso/providers/`
  - `GET /institutions/<id>/sso/authorize/`
  - `POST /institutions/<id>/sso/callback/`
  - `POST /institutions/<id>/sso/logout/` (session revocation + `AuditEvent`)
- Security controls: replay-protected signed state/nonce (`SSOStateNonce`), XML DTD/ENTITY rejection, X.509 metadata requirement for SAML, email domain allow-lists, and strict JIT default to `MembershipRole.STUDENT` (never allowing IdP claims to escalate roles).

## 2. GitHub OAuth & Contribution Provenance

- Implemented in [github_client.py](file:///C:/Users/mustafa/Desktop/TalentTrace/services/core-api/integrations/github_client.py) and `integrations/views.py`: encrypted OAuth tokens, signed state checks, revocation, public-repo scope enforcement, commit author + PR/merged-PR analysis.
- Linking a GitHub repo creates `EvidenceArtifact` context (`submitted`/`analyzed`) and **never** automatically marks a skill verified without practical assessment + T&P review.

## 3. Branded Transactional Emails

- Upgraded [notifications/templates.py](file:///C:/Users/mustafa/Desktop/TalentTrace/services/core-api/notifications/templates.py) with the official TalentTrace SVG emblem header and palette (`#F7F7F5`, `#151313`, `#FF5734`, `#BE94F5`, `#FCCC42`), covering:
  - `student_invitation`, `tp_officer_invitation`, `recruiter_invitation`, `university_admin_invitation`, `invitation`
  - `password_recovery` (`/api/v1/accounts/password-reset/`, non-enumerating, rate-limited)
  - `assessment`, `verification`, `badge`, `interview`, `interview_reminder`, `offer`, `integrity`, `security`, `system`
- Secret/password fields are filtered from rendered email metadata; SMTP unavailability gracefully reports `skipped_unconfigured` or queues retries in `ops`.

## 4. Push Notifications (FCM / APNs)

- Device token registration, refresh, listing, and revocation (`DELETE .../notifications/devices/`) with `talenttrace://verify/...` deep-link payloads via [notifications/push.py](file:///C:/Users/mustafa/Desktop/TalentTrace/services/core-api/notifications/push.py) and privacy-preserving bodies.

## 5. SIS / ERP Integration (`integrations/sis_erp.py`)

- Supports REST JSON polling (`fetch_sis_rest_records`), CSV (`parse_sis_csv`), and dependency-free OpenXML XLSX (`parse_sis_xlsx`), with duplicate-in-batch detection, CGPA/department/graduation-year reconciliation, discrepancy reports, and audited `SISSyncRun` history.
