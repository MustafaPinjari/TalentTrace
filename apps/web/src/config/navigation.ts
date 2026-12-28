import type { MembershipRole } from "@/types/domain";

export type DashboardRouteSlug = "student" | "tpo" | "recruiter" | "admin";

export interface RoleNavItem {
  key: string;
  label: string;
  status: "LIVE" | "SCAFFOLDED" | "DOCUMENTED_NOT_IMPLEMENTED" | "PLANNED";
  requiredPermission?: string;
}

export const ROLE_TO_ROUTE: Record<MembershipRole, DashboardRouteSlug> = {
  student: "student",
  tp_officer: "tpo",
  recruiter: "recruiter",
  university_admin: "admin",
};

export const ROUTE_TO_ROLE: Record<DashboardRouteSlug, MembershipRole> = {
  student: "student",
  tpo: "tp_officer",
  recruiter: "recruiter",
  admin: "university_admin",
};

export const ROLE_LABELS: Record<MembershipRole, string> = {
  student: "Student",
  tp_officer: "T&P Officer",
  recruiter: "Recruiter",
  university_admin: "University Admin",
};

export function getDashboardPath(
  role: MembershipRole,
  institutionId?: string,
): string {
  const base = `/dashboard/${ROLE_TO_ROUTE[role] ?? "student"}`;
  return institutionId ? `${base}?institution=${encodeURIComponent(institutionId)}` : base;
}

export const ROLE_SIDEBAR_ITEMS: Record<MembershipRole, RoleNavItem[]> = {
  student: [
    { key: "overview", label: "Overview", status: "LIVE", requiredPermission: "dashboard.view" },
    { key: "profile", label: "My Profile & Consent", status: "LIVE", requiredPermission: "student.profile.update" },
    { key: "digital_id", label: "Digital ID Card", status: "LIVE", requiredPermission: "dashboard.view" },
    { key: "evidence", label: "Evidence Vault", status: "LIVE", requiredPermission: "evidence.view" },
    { key: "competencies", label: "Competencies", status: "LIVE", requiredPermission: "competency.view" },
    { key: "learning", label: "Skill Gap & Learning", status: "LIVE", requiredPermission: "competency.skill_gap" },
    { key: "assessments", label: "Assessments", status: "LIVE", requiredPermission: "assessment.view" },
    { key: "opportunities", label: "Opportunities & Tracker", status: "LIVE", requiredPermission: "placement.drive.view" },
    { key: "notifications", label: "Notifications", status: "LIVE", requiredPermission: "notification.view" },
    { key: "settings", label: "Security Settings", status: "LIVE" },
  ],
  tp_officer: [
    { key: "overview", label: "Overview", status: "LIVE", requiredPermission: "dashboard.view" },
    { key: "students", label: "Student Directory", status: "LIVE", requiredPermission: "student.profile.view_all" },
    { key: "evidence_review", label: "Evidence Review", status: "LIVE", requiredPermission: "evidence.review" },
    { key: "competency_review", label: "Skill Gap Analytics", status: "LIVE", requiredPermission: "competency.skill_gap" },
    { key: "assessments", label: "Assessment Reviews", status: "LIVE", requiredPermission: "assessment.attempt.review" },
    { key: "drives", label: "Placement Drives", status: "LIVE", requiredPermission: "placement.drive.manage" },
    { key: "shortlisting", label: "Eligibility & Decisions", status: "LIVE", requiredPermission: "placement.application.review" },
    { key: "interviews", label: "Interviews & Outcomes", status: "LIVE", requiredPermission: "placement.interview.view" },
    { key: "reports", label: "Reports & Notifications", status: "LIVE", requiredPermission: "report.view" },
  ],
  recruiter: [
    { key: "overview", label: "Overview", status: "LIVE", requiredPermission: "dashboard.view" },
    { key: "jobs", label: "Job Management", status: "LIVE", requiredPermission: "recruiter.job.manage" },
    { key: "candidates", label: "Candidate Discovery", status: "LIVE", requiredPermission: "recruiter.candidate.view" },
    { key: "shortlist", label: "Approved Shortlist", status: "LIVE", requiredPermission: "placement.application.view" },
    { key: "interviews", label: "Interview Pipeline", status: "LIVE", requiredPermission: "placement.interview.view" },
    { key: "offers", label: "Offers & Analytics", status: "LIVE", requiredPermission: "placement.offer.view" },
  ],
  university_admin: [
    { key: "overview", label: "Overview", status: "LIVE", requiredPermission: "dashboard.view" },
    { key: "institution", label: "Institution Profile", status: "LIVE", requiredPermission: "institution.settings.view" },
    { key: "memberships", label: "User & Memberships", status: "LIVE", requiredPermission: "institution.membership.manage" },
    { key: "rbac", label: "RBAC Policy Matrix", status: "LIVE", requiredPermission: "institution.settings.view" },
    { key: "governance", label: "Placement Governance", status: "LIVE", requiredPermission: "placement.drive.view" },
    { key: "audit", label: "Audit Centre", status: "LIVE", requiredPermission: "audit.view" },
    { key: "compliance", label: "Compliance & Plans", status: "LIVE", requiredPermission: "report.view" },
  ],
};
