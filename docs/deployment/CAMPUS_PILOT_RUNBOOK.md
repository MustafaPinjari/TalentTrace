# Campus Pilot Onboarding Runbook

## 1. Repeatable Provisioning Command

Use `manage.py onboard_campus` to provision a pilot university tenant idempotently without storing plain-text credentials:

```powershell
services\core-api\.venv\Scripts\python.exe services\core-api\manage.py onboard_campus `
  --name "Pilot Institute of Engineering" `
  --slug "pilot-institute" `
  --code "PILOT" `
  --domain "pilot.edu" `
  --admin-email "admin@pilot.edu" `
  --tpo-email "tpo@pilot.edu"
```

This creates/updates:
1. Active `Institution` record.
2. Active `University Admin` and `T&P Officer` memberships (`unusable_password` by default until SSO or admin reset).
3. Default `campus-starter` trial subscription (`billing_tenant_subscription`).
4. Full 113 Achievement Badge definition catalog (`badges_definition`) inside tenant RLS context.

## 2. Post-Provisioning Pilot Checklist

- [ ] Configure institutional OIDC or SAML 2.0 Identity Provider (`/admin` Compliance tab or `POST /sso/providers/`).
- [ ] Run initial SIS/ERP CSV roster reconciliation (`POST /integrations/sis/reconcile/`).
- [ ] Verify `/api/v1/health/ready/` database + RLS check passes.
- [ ] Confirm students can upload evidence, take assessments, and share `/verify/<verification_code>` credential links.
