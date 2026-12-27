"""Deterministic, tamper-resistant badge catalog provisioning and evaluation engine."""

from __future__ import annotations

from typing import Any

from django.db import transaction
from django.utils import timezone

from assessments.models import AssessmentAttempt
from audit.models import AuditEvent
from competencies.models import SkillCompetency
from evidence.models import EvidenceArtifact
from integrations.models import GitHubConnection, GitHubRepoEvidence
from notifications.service import dispatch_notification
from placements.models import DriveApplication
from students.models import StudentProfile

from .catalog import ALL_BADGE_SPECS
from .models import BadgeDefinition, StudentBadgeAward


def ensure_badge_catalog(institution) -> None:
    """Idempotently ensures all canonical 113 badges exist for the given institution."""
    existing_slugs = set(
        BadgeDefinition.objects.filter(institution=institution).values_list("slug", flat=True)
    )
    missing = [
        BadgeDefinition(
            institution=institution,
            slug=spec.slug,
            name=spec.name,
            description=spec.description,
            category=spec.category,
            badge_group=spec.badge_group,
            image_path=spec.image_path,
            mobile_asset=spec.mobile_asset,
            source_filename=spec.source_filename,
            unlock_criteria=spec.unlock_criteria,
            rarity=spec.rarity,
            verification_requirement=spec.verification_requirement,
            target_skill=spec.target_skill,
            rule_type=spec.rule_type,
            threshold=dict(spec.threshold),
            is_core_22=spec.is_core_22,
            sort_order=spec.sort_order,
        )
        for spec in ALL_BADGE_SPECS
        if spec.slug not in existing_slugs
    ]
    if missing:
        BadgeDefinition.objects.bulk_create(missing, ignore_conflicts=True)


def _skill_matches(name: str, targets: list[str]) -> bool:
    norm = (name or "").strip().lower()
    for t in targets:
        tl = t.strip().lower()
        if not tl:
            continue
        if norm == tl or tl in norm or norm in tl:
            return True
    return False


def _load_student_facts(institution, student: StudentProfile) -> dict[str, Any]:
    verified_comps = list(
        SkillCompetency.objects.filter(
            institution=institution,
            student=student,
            verification_state=SkillCompetency.VerificationState.VERIFIED,
        )
    )
    in_progress_comps = list(
        SkillCompetency.objects.filter(
            institution=institution,
            student=student,
        ).exclude(verification_state=SkillCompetency.VerificationState.VERIFIED)
    )
    passed_attempts = list(
        AssessmentAttempt.objects.filter(
            institution=institution,
            student=student,
            status=AssessmentAttempt.Status.PASSED,
        ).select_related("assessment")
    )
    verified_evidence = list(
        EvidenceArtifact.objects.filter(
            institution=institution,
            student=student,
            verification_status=EvidenceArtifact.VerificationStatus.VERIFIED,
        )
    )
    approved_apps = list(
        DriveApplication.objects.filter(
            institution=institution,
            student=student,
            human_decision=DriveApplication.HumanDecision.APPROVED,
        )
    )
    has_github_conn = GitHubConnection.objects.filter(
        institution=institution, student=student
    ).exists()
    has_github_repo = GitHubRepoEvidence.objects.filter(
        institution=institution,
        student=student,
        linked_evidence__verification_status=EvidenceArtifact.VerificationStatus.VERIFIED,
    ).exists()

    return {
        "verified_comps": verified_comps,
        "in_progress_comps": in_progress_comps,
        "passed_attempts": passed_attempts,
        "verified_evidence": verified_evidence,
        "approved_apps": approved_apps,
        "has_github_conn": has_github_conn,
        "has_github_repo": has_github_repo,
    }


def evaluate_badge_progress(
    student: StudentProfile,
    defn: BadgeDefinition,
    facts: dict[str, Any],
) -> tuple[bool, int, str, dict[str, Any]]:
    """Computes strictly server-verified eligibility and honest progress percentage."""
    rule = defn.rule_type
    th = defn.threshold or {}
    verified_comps: list[SkillCompetency] = facts["verified_comps"]
    in_prog: list[SkillCompetency] = facts["in_progress_comps"]
    passed_attempts: list[AssessmentAttempt] = facts["passed_attempts"]
    verified_evidence: list[EvidenceArtifact] = facts["verified_evidence"]
    approved_apps: list[DriveApplication] = facts["approved_apps"]

    def _find_verified_comp(targets: list[str]) -> SkillCompetency | None:
        return next((c for c in verified_comps if _skill_matches(c.skill_name, targets)), None)

    def _find_passed_attempt(targets: list[str]) -> AssessmentAttempt | None:
        return next(
            (
                a
                for a in passed_attempts
                if a.assessment and _skill_matches(a.assessment.target_skill, targets)
            ),
            None,
        )

    def _has_claimed_skill(targets: list[str]) -> bool:
        return any(_skill_matches(c.skill_name, targets) for c in in_prog)

    if rule == "skill_verified":
        targets = [str(th.get("skill") or defn.target_skill)]
        vc = _find_verified_comp(targets)
        if vc:
            return True, 100, f"Verified {vc.skill_name} competency ({vc.confidence_score}%).", {"competency": vc}
        if _has_claimed_skill(targets):
            return False, 40, f"{targets[0]} is in verification pipeline; awaiting assessment/TPO approval.", {}
        return False, 0, f"Claim {targets[0]} and complete verification to unlock.", {}

    if rule == "skill_verified_any":
        targets = [str(s) for s in (th.get("skills_any") or [defn.target_skill])]
        vc = _find_verified_comp(targets)
        if vc:
            return True, 100, f"Verified {vc.skill_name} competency ({vc.confidence_score}%).", {"competency": vc}
        if _has_claimed_skill(targets):
            return False, 40, "Matching competency pending assessment or T&P verification.", {}
        return False, 0, f"Verify one of: {', '.join(targets[:4])}.", {}

    if rule == "skill_verified_and_assessed":
        targets = [str(th.get("skill") or defn.target_skill)]
        vc = _find_verified_comp(targets)
        pa = _find_passed_attempt(targets)
        if vc and pa:
            return True, 100, f"Passed assessment ({pa.score}/100) + verified {vc.skill_name}.", {"competency": vc, "attempt": pa}
        if vc or pa:
            return False, 65, f"{targets[0]} requires both passed practical assessment and T&P competency verification.", {}
        if _has_claimed_skill(targets):
            return False, 25, f"Assessment & TPO approval pending for {targets[0]}.", {}
        return False, 0, f"Complete randomized {targets[0]} challenge and verification.", {}

    if rule == "backend_verified":
        targets = [str(s) for s in (th.get("skills_any") or ["Django", "FastAPI", "Python", "Node.js"])]
        vc = _find_verified_comp(targets)
        pa = passed_attempts[0] if passed_attempts else None
        if vc and pa:
            return True, 100, f"Verified {vc.skill_name} + passed practical assessment.", {"competency": vc, "attempt": pa}
        pct = (50 if vc else 0) + (35 if pa else 0)
        return False, pct, "Requires verified backend skill and >= 1 passed practical assessment.", {}

    if rule == "database_verified":
        targets = [str(s) for s in (th.get("skills_any") or ["PostgreSQL", "MySQL", "MongoDB", "SQL"])]
        vc = _find_verified_comp(targets)
        pa = _find_passed_attempt(targets) or (passed_attempts[0] if passed_attempts else None)
        if vc and pa:
            return True, 100, f"Verified {vc.skill_name} + passed practical assessment.", {"competency": vc, "attempt": pa}
        return False, (50 if vc else 0), "Requires verified database competency and passed assessment.", {}

    if rule == "verified_talent":
        req_skills = int(th.get("min_verified_skills", 2))
        req_ev = int(th.get("min_verified_evidence", 1))
        ok = len(verified_comps) >= req_skills and len(verified_evidence) >= req_ev
        pct = min(
            100,
            int(
                (min(len(verified_comps), req_skills) / max(1, req_skills)) * 60
                + (min(len(verified_evidence), req_ev) / max(1, req_ev)) * 40
            ),
        )
        if ok:
            return True, 100, f"{len(verified_comps)} verified skills + {len(verified_evidence)} verified artifacts.", {
                "competency": verified_comps[0],
                "evidence": verified_evidence[0],
            }
        return False, pct, f"{len(verified_comps)}/{req_skills} verified skills, {len(verified_evidence)}/{req_ev} verified evidence.", {}

    if rule == "fast_learner":
        req_cats = int(th.get("min_categories", 2))
        cats = {c.category.strip().lower() for c in verified_comps if c.category.strip()}
        pct = min(100, int((len(cats) / max(1, req_cats)) * 100))
        if len(cats) >= req_cats:
            return True, 100, f"Verified skills across {len(cats)} categories.", {"competency": verified_comps[0]}
        return False, pct, f"{len(cats)}/{req_cats} verified engineering categories.", {}

    if rule == "problem_solver":
        min_score = int(th.get("min_score", 85))
        clean_high = next(
            (
                a
                for a in passed_attempts
                if a.score >= min_score and a.integrity_status in {"clean", "cleared", "human_reviewed"}
            ),
            None,
        )
        if clean_high:
            return True, 100, f"Scored {clean_high.score}/100 with clean integrity review.", {"attempt": clean_high}
        best = max((a.score for a in passed_attempts), default=0)
        return False, min(95, int((best / max(1, min_score)) * 100)), f"Best passed score: {best}/{min_score}.", {}

    if rule == "team_collaborator":
        req_skills = int(th.get("min_verified_skills", 2))
        collab_ev = next(
            (
                e
                for e in verified_evidence
                if e.kind in {EvidenceArtifact.Kind.PROJECT, EvidenceArtifact.Kind.INTERNSHIP}
            ),
            None,
        )
        if collab_ev and len(verified_comps) >= req_skills:
            return True, 100, f"Verified {collab_ev.get_kind_display()} + {len(verified_comps)} verified skills.", {"evidence": collab_ev}
        pct = (50 if collab_ev else 0) + min(50, int((len(verified_comps) / max(1, req_skills)) * 50))
        return False, pct, "Requires verified Project/Internship evidence and >= 2 verified skills.", {}

    if rule == "innovator":
        targets = [str(s) for s in (th.get("skills_any") or ["System Design", "Testing"])]
        proj_ev = next(
            (
                e
                for e in verified_evidence
                if e.kind in {EvidenceArtifact.Kind.PROJECT, EvidenceArtifact.Kind.REPOSITORY}
            ),
            None,
        )
        vc = _find_verified_comp(targets)
        if proj_ev and vc:
            return True, 100, f"Verified {proj_ev.title} + {vc.skill_name}.", {"evidence": proj_ev, "competency": vc}
        return False, (50 if (proj_ev or vc) else 0), "Requires verified Project/Repo + System Design or Testing skill.", {}

    if rule == "consistent_performer":
        req_skills = int(th.get("min_verified_skills", 3))
        req_att = int(th.get("min_passed_assessments", 1))
        ok = (len(verified_comps) >= req_skills and len(passed_attempts) >= req_att) or len(passed_attempts) >= 2
        pct = min(
            100,
            int(
                (min(len(verified_comps), req_skills) / max(1, req_skills)) * 60
                + (min(len(passed_attempts), req_att) / max(1, req_att)) * 40
            ),
        )
        if ok:
            return True, 100, f"{len(verified_comps)} verified skills & {len(passed_attempts)} passed assessment(s).", {"attempt": passed_attempts[0] if passed_attempts else None}
        return False, pct, f"{len(verified_comps)}/{req_skills} verified skills, {len(passed_attempts)}/{req_att} passed assessment.", {}

    if rule == "assessment_passed":
        req_att = int(th.get("min_passed_assessments", 1))
        if len(passed_attempts) >= req_att:
            return True, 100, f"Passed {len(passed_attempts)} official practical assessment(s).", {"attempt": passed_attempts[0]}
        return False, 0, "Complete and pass a practical assessment to unlock.", {}

    if rule == "five_skills_verified":
        req = int(th.get("min_verified_skills", 5))
        distinct = {c.skill_name.strip().lower() for c in verified_comps}
        pct = min(100, int((len(distinct) / max(1, req)) * 100))
        if len(distinct) >= req:
            return True, 100, f"Reached {len(distinct)} distinct human-verified skills.", {"competency": verified_comps[0]}
        return False, pct, f"{len(distinct)} / {req} distinct verified competencies.", {}

    if rule == "top_performer":
        min_score = int(th.get("min_score", 90))
        top_att = next((a for a in passed_attempts if a.score >= min_score), None)
        if top_att and verified_comps:
            return True, 100, f"Scored {top_att.score}/100 with verified competencies.", {"attempt": top_att}
        best = max((a.score for a in passed_attempts), default=0)
        return False, min(95, int((best / max(1, min_score)) * 100)), f"Requires score >= {min_score} on a passed assessment (current best: {best}).", {}

    if rule == "certified_professional":
        cert_ev = next(
            (e for e in verified_evidence if e.kind == EvidenceArtifact.Kind.CERTIFICATE),
            None,
        )
        if cert_ev and verified_comps:
            return True, 100, f"Verified certificate '{cert_ev.title}' + verified competency.", {"evidence": cert_ev, "competency": verified_comps[0]}
        pct = (50 if cert_ev else 0) + (50 if verified_comps else 0)
        return False, pct, "Requires TPO-verified certificate artifact and >= 1 verified skill (certificates alone do not auto-verify).", {}

    if rule == "placement_ready":
        req_skills = int(th.get("min_verified_skills", 3))
        if approved_apps:
            return True, 100, "T&P Officer approved placement eligibility on drive application.", {}
        if len(verified_comps) >= req_skills and verified_evidence and passed_attempts:
            return True, 100, f"Cleared {len(verified_comps)} verified skills, evidence, and passed assessment gates.", {"competency": verified_comps[0]}
        pct = min(
            95,
            int((min(len(verified_comps), req_skills) / max(1, req_skills)) * 50)
            + (25 if verified_evidence else 0)
            + (25 if passed_attempts else 0),
        )
        return False, pct, f"{len(verified_comps)}/{req_skills} verified skills + verified evidence + assessment.", {}

    if rule == "project_contributor":
        proj_ev = next(
            (
                e
                for e in verified_evidence
                if e.kind in {EvidenceArtifact.Kind.PROJECT, EvidenceArtifact.Kind.REPOSITORY}
            ),
            None,
        )
        if proj_ev:
            return True, 100, f"Verified artifact: {proj_ev.title}.", {"evidence": proj_ev}
        return False, 0, "Submit a Project or Repository artifact for T&P Officer verification.", {}

    if rule == "github_verified":
        repo_ev = next(
            (e for e in verified_evidence if e.kind == EvidenceArtifact.Kind.REPOSITORY),
            None,
        )
        if facts["has_github_conn"] and (facts["has_github_repo"] or repo_ev):
            return True, 100, "Authenticated GitHub OAuth connection & verified repository linked.", {"evidence": repo_ev}
        if repo_ev and (student.github_username or "").strip():
            return True, 100, f"Verified GitHub repository provenance for @{student.github_username} ({repo_ev.title}).", {"evidence": repo_ev}
        if facts["has_github_conn"] or (student.github_username or "").strip():
            return False, 50, "GitHub handle linked; verify a repository artifact or complete GitHub OAuth sync.", {}
        return False, 0, "Connect GitHub OAuth or verify a code repository artifact.", {}

    if rule == "portfolio_verified":
        port_ev = next(
            (e for e in verified_evidence if e.kind in {EvidenceArtifact.Kind.PORTFOLIO, EvidenceArtifact.Kind.PROJECT, EvidenceArtifact.Kind.REPOSITORY}),
            None,
        )
        has_url = bool((student.portfolio_url or "").strip())
        if has_url and port_ev:
            return True, 100, f"Verified portfolio ({student.portfolio_url}) backed by '{port_ev.title}'.", {"evidence": port_ev}
        return False, (50 if (has_url or port_ev) else 0), "Add portfolio URL on profile and earn verification on supporting work.", {}

    return False, 0, "Verification requirement not yet satisfied.", {}


def evaluate_badges_for_student(
    *,
    institution,
    student: StudentProfile,
    actor=None,
    notify: bool = True,
) -> list[StudentBadgeAward]:
    """Deterministically evaluates and issues newly earned badges without duplicates or overwriting revocations."""
    ensure_badge_catalog(institution)
    definitions = list(BadgeDefinition.objects.filter(institution=institution, is_active=True))
    existing_by_badge_id = {
        aw.badge_id: aw
        for aw in StudentBadgeAward.objects.filter(institution=institution, student=student)
    }
    facts = _load_student_facts(institution, student)
    newly_awarded: list[StudentBadgeAward] = []

    with transaction.atomic():
        for defn in definitions:
            existing = existing_by_badge_id.get(defn.id)
            if existing is not None:
                # Never duplicate earned badges or automatically override an explicit admin revocation.
                continue

            eligible, _, detail, refs = evaluate_badge_progress(student, defn, facts)
            if not eligible:
                continue

            award = StudentBadgeAward.objects.create(
                institution=institution,
                user=student.user,
                student=student,
                badge=defn,
                status=StudentBadgeAward.Status.EARNED,
                competency=refs.get("competency"),
                assessment_attempt=refs.get("attempt"),
                evidence=refs.get("evidence"),
                awarded_by=actor,
                award_reason=detail,
            )
            newly_awarded.append(award)
            AuditEvent.record(
                institution=institution,
                actor=actor,
                actor_type=AuditEvent.ActorType.USER if actor else AuditEvent.ActorType.SYSTEM,
                action="badge.earned",
                entity_type="StudentBadgeAward",
                entity_id=str(award.id),
                summary=f"Awarded badge '{defn.name}' to {student.enrollment_number}",
                payload={"badge_slug": defn.slug, "reason": detail, "verification_code": str(award.verification_code)},
            )
            if notify:
                dispatch_notification(
                    institution=institution,
                    recipient=student.user,
                    category="competency",
                    title=f"Achievement Unlocked: {defn.name}",
                    body=f"Earned verified badge '{defn.name}' — {detail}",
                    entity_type="StudentBadgeAward",
                    entity_id=str(award.id),
                    idempotency_key=f"badge-earned:{student.id}:{defn.slug}",
                )
    return newly_awarded
