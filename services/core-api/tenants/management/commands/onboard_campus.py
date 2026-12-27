"""Idempotent campus pilot onboarding command without hardcoded default passwords."""

from __future__ import annotations

import json

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from assessments.models import PracticalAssessment, QuestionBankItem
from badges.engine import ensure_badge_catalog
from badges.models import BadgeDefinition
from billing.service import get_or_init_subscription
from competencies.models import CompetencyTaxonomy
from placements.models import PlacementDrive
from students.models import Department, StudentProfile
from tenants.models import Institution, InstitutionMembership, MembershipRole, MembershipStatus
from tenants.rls import db_tenant_context

User = get_user_model()


def _get_or_create_user(email: str, full_name: str):
    norm = email.strip().lower()
    existing = User.objects.filter(email=norm).first()
    if existing is not None:
        return existing
    return User.objects.create_user(email=norm, password=None, full_name=full_name, is_active=True)


class Command(BaseCommand):
    help = "Idempotently provision a campus tenant, admin/TPO roles, billing trial, and badge catalog."

    def add_arguments(self, parser):
        parser.add_argument("--name", required=True)
        parser.add_argument("--slug", required=True)
        parser.add_argument("--code", required=True)
        parser.add_argument("--domain", default="")
        parser.add_argument("--admin-email", required=True)
        parser.add_argument("--tpo-email", required=True)
        parser.add_argument(
            "--pilot-demo-cohort",
            action="store_true",
            help="Provision clearly labelled pilot demo departments, taxonomy, recruiter, drive, and sample students.",
        )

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
        pilot_summary: dict[str, int] = {}
        with db_tenant_context(inst.id):
            admin_user = _get_or_create_user(options["admin_email"], f"{inst.code} University Admin")
            tpo_user = _get_or_create_user(options["tpo_email"], f"{inst.code} T&P Officer")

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
            badges_count = BadgeDefinition.objects.filter(institution=inst).count()

            if options["pilot_demo_cohort"]:
                dept, _ = Department.objects.get_or_create(
                    institution=inst,
                    code="CS",
                    defaults={"name": "Computer Science (Pilot Cohort)", "is_active": True},
                )
                for skill_name, category in (("Python", "Backend"), ("PostgreSQL", "Databases")):
                    tax, _ = CompetencyTaxonomy.objects.get_or_create(
                        institution=inst,
                        skill_name=skill_name,
                        defaults={"category": category},
                    )
                    QuestionBankItem.objects.get_or_create(
                        institution=inst,
                        skill_name=skill_name,
                        title=f"Pilot {skill_name} Practical Verification",
                        defaults={
                            "taxonomy_item": tax,
                            "difficulty": "intermediate",
                            "question_type": QuestionBankItem.QuestionType.CODING,
                            "prompt_template": f"Demonstrate production-grade {skill_name} handling inside {{{{entity}}}}.",
                            "parameter_pool": {"entity": ["StudentProfile", "EvidenceArtifact"]},
                            "evaluation_rubric": ["Correctness", "Tenant safety"],
                            "created_by": tpo_user,
                        },
                    )
                PracticalAssessment.objects.get_or_create(
                    institution=inst,
                    title="Pilot Verified Backend Assessment",
                    defaults={
                        "target_skill": "Python",
                        "difficulty": "intermediate",
                        "prompt_spec": "Demonstrate tenant-scoped Python engineering.",
                        "evaluation_rubric": ["Correctness", "Tenant safety"],
                        "created_by": tpo_user,
                    },
                )
                domain = inst.domain or f"{inst.slug}.demo.edu"
                rec_user = _get_or_create_user(
                    f"pilot-recruiter@{domain}",
                    f"{inst.code} Pilot Recruiter (Sample)",
                )
                InstitutionMembership.objects.update_or_create(
                    institution=inst,
                    user=rec_user,
                    defaults={
                        "role": MembershipRole.RECRUITER,
                        "status": MembershipStatus.ACTIVE,
                        "is_active": True,
                    },
                )
                PlacementDrive.objects.get_or_create(
                    institution=inst,
                    company_name="Pilot Cloud Partner (Sample)",
                    role_title="Junior Backend Engineer",
                    defaults={
                        "required_skills": ["Python", "PostgreSQL"],
                        "min_cgpa": "7.00",
                        "created_by": rec_user,
                    },
                )
                stu_user = _get_or_create_user(
                    f"pilot-student@{domain}",
                    f"{inst.code} Pilot Student (Sample)",
                )
                InstitutionMembership.objects.update_or_create(
                    institution=inst,
                    user=stu_user,
                    defaults={
                        "role": MembershipRole.STUDENT,
                        "status": MembershipStatus.ACTIVE,
                        "is_active": True,
                    },
                )
                StudentProfile.objects.get_or_create(
                    institution=inst,
                    user=stu_user,
                    defaults={
                        "enrollment_number": f"{inst.code}PILOT001",
                        "department": dept.name,
                        "department_ref": dept,
                        "graduation_year": timezone.now().year + 1,
                        "cgpa": "8.40",
                        "is_recruiter_visible": False,
                    },
                )
                pilot_summary = {
                    "departments": 1,
                    "taxonomy_items": 2,
                    "badges_seeded": badges_count,
                    "pilot_drives": 1,
                    "pilot_students": 1,
                }

        self.stdout.write(
            json.dumps(
                {
                    "institution_id": str(inst.id),
                    "code": inst.code,
                    "created": created,
                    "plan_code": sub.plan.code,
                    "badges_seeded": badges_count,
                    "admin_email": options["admin_email"],
                    "tpo_email": options["tpo_email"],
                    "pilot_demo_cohort": pilot_summary or None,
                    "auth_note": "Accounts without pre-provisioned SSO require password setup or OIDC/SAML sign-in.",
                },
                indent=2,
            )
        )
