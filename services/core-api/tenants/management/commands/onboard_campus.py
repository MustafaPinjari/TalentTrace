"""Idempotent campus pilot onboarding command without hardcoded default passwords."""

from __future__ import annotations

import json

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from badges.engine import ensure_badge_catalog
from billing.service import get_or_init_subscription
from tenants.models import Institution, InstitutionMembership, MembershipRole, MembershipStatus
from tenants.rls import db_tenant_context

User = get_user_model()


class Command(BaseCommand):
    help = "Idempotently provision a campus tenant, admin/TPO roles, billing trial, and badge catalog."

    def add_arguments(self, parser):
        parser.add_argument("--name", required=True)
        parser.add_argument("--slug", required=True)
        parser.add_argument("--code", required=True)
        parser.add_argument("--domain", default="")
        parser.add_argument("--admin-email", required=True)
        parser.add_argument("--tpo-email", required=True)

    def handle(self, *args, **options):
        inst, created = Institution.objects.get_or_create(
            code=options["code"].strip().upper(),
            defaults={
                "name": options["name"].strip(),
                "slug": options["slug"].strip().lower(),
                "domain": options["domain"].strip().lower(),
                "is_active": True,
            },
        )
        with db_tenant_context(inst.id):
            admin_user, _ = User.objects.get_or_create(
                email=options["admin_email"].strip().lower(),
                defaults={"full_name": f"{inst.code} University Admin", "is_active": True},
            )
            if not admin_user.has_usable_password():
                admin_user.set_unusable_password()
                admin_user.save(update_fields=["password"])

            tpo_user, _ = User.objects.get_or_create(
                email=options["tpo_email"].strip().lower(),
                defaults={"full_name": f"{inst.code} T&P Officer", "is_active": True},
            )
            if not tpo_user.has_usable_password():
                tpo_user.set_unusable_password()
                tpo_user.save(update_fields=["password"])

            InstitutionMembership.objects.update_or_create(
                institution=inst,
                user=admin_user,
                defaults={
                    "role": MembershipRole.UNIVERSITY_ADMIN,
                    "status": MembershipStatus.ACTIVE,
                    "is_active": True,
                },
            )
            InstitutionMembership.objects.update_or_create(
                institution=inst,
                user=tpo_user,
                defaults={
                    "role": MembershipRole.TP_OFFICER,
                    "status": MembershipStatus.ACTIVE,
                    "is_active": True,
                },
            )
            sub = get_or_init_subscription(inst)
            ensure_badge_catalog(inst)

        self.stdout.write(
            json.dumps(
                {
                    "institution_id": str(inst.id),
                    "code": inst.code,
                    "created": created,
                    "plan_code": sub.plan.code,
                    "admin_email": options["admin_email"],
                    "tpo_email": options["tpo_email"],
                    "auth_note": "Accounts without pre-provisioned SSO require password setup or OIDC/SAML sign-in.",
                },
                indent=2,
            )
        )
