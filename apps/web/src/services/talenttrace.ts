import { apiRequest } from "@/lib/api-client";
import type {
  AssessmentAttempt,
  AuditLedgerResponse,
  DashboardOverviewResponse,
  DriveApplication,
  EducationRecord,
  EvidenceArtifact,
  InstitutionMembershipRecord,
  PlacementDrive,
  PracticalAssessment,
  RbacMatrixResponse,
  SkillCompetency,
  SkillGapResult,
  StudentProfile,
  UserProfile,
} from "@/types/domain";

export const authService = {
  login: (email: string, password: string) =>
    apiRequest<UserProfile>("/accounts/login/", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  logout: () =>
    apiRequest<{ detail: string }>("/accounts/logout/", { method: "POST" }),
  me: () => apiRequest<UserProfile>("/accounts/me/"),
};

export const tenantService = {
  listStudents: (instId: string) =>
    apiRequest<StudentProfile[]>(`/tenants/institutions/${instId}/students/`),
  getMyStudentProfile: (instId: string) =>
    apiRequest<StudentProfile>(`/tenants/institutions/${instId}/students/me/`),
  updateMyStudentProfile: (
    instId: string,
    payload: Partial<
      Pick<
        StudentProfile,
        "github_username" | "portfolio_url" | "bio" | "is_recruiter_visible"
      >
    >,
  ) =>
    apiRequest<StudentProfile>(`/tenants/institutions/${instId}/students/me/`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  getDashboard: (instId: string) =>
    apiRequest<DashboardOverviewResponse>(
      `/tenants/institutions/${instId}/dashboard/`,
    ),
  getRbacMatrix: (instId: string) =>
    apiRequest<RbacMatrixResponse>(`/tenants/institutions/${instId}/rbac/`),
  listEducation: (instId: string) =>
    apiRequest<EducationRecord[]>(`/tenants/institutions/${instId}/students/education/`),
  addEducation: (
    instId: string,
    payload: {
      degree: string;
      institution_name: string;
      field_of_study?: string;
      start_year: number;
      end_year?: number | null;
      grade?: string;
    },
  ) =>
    apiRequest<EducationRecord>(`/tenants/institutions/${instId}/students/education/`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  listEvidence: (instId: string) =>
    apiRequest<EvidenceArtifact[]>(`/tenants/institutions/${instId}/evidence/`),
  submitEvidence: (
    instId: string,
    payload: {
      kind: EvidenceArtifact["kind"];
      title: string;
      source_url: string;
      summary: string;
      claimed_skills: string[];
    },
  ) =>
    apiRequest<EvidenceArtifact>(`/tenants/institutions/${instId}/evidence/`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  analyzeEvidence: (instId: string, evidenceId: string) =>
    apiRequest<EvidenceArtifact>(
      `/tenants/institutions/${instId}/evidence/${evidenceId}/analyze/`,
      { method: "POST" },
    ),
  verifyEvidence: (
    instId: string,
    evidenceId: string,
    verification_status: "verified" | "flagged" | "rejected",
    notes: string,
    rejection_reason = "",
  ) =>
    apiRequest<EvidenceArtifact>(
      `/tenants/institutions/${instId}/evidence/${evidenceId}/verify/`,
      {
        method: "POST",
        body: JSON.stringify({ verification_status, notes, rejection_reason }),
      },
    ),

  listCompetencies: (instId: string) =>
    apiRequest<SkillCompetency[]>(`/tenants/institutions/${instId}/competencies/`),
  claimSkill: (
    instId: string,
    payload: { skill_name: string; category: string; claimed_level: string },
  ) =>
    apiRequest<SkillCompetency>(`/tenants/institutions/${instId}/competencies/`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  runSkillGap: (
    instId: string,
    payload: {
      target_role?: string;
      required_skills?: string[];
      drive_id?: string;
      student_id?: string;
    },
  ) =>
    apiRequest<SkillGapResult>(
      `/tenants/institutions/${instId}/competencies/skill-gap/`,
      { method: "POST", body: JSON.stringify(payload) },
    ),

  listAssessments: (instId: string) =>
    apiRequest<PracticalAssessment[]>(
      `/tenants/institutions/${instId}/assessments/`,
    ),
  listAttempts: (instId: string) =>
    apiRequest<AssessmentAttempt[]>(
      `/tenants/institutions/${instId}/assessments/attempts/`,
    ),
  submitAttempt: (
    instId: string,
    payload: { assessment_id: string; submission_url: string; submission_notes: string },
  ) =>
    apiRequest<AssessmentAttempt>(
      `/tenants/institutions/${instId}/assessments/attempts/`,
      { method: "POST", body: JSON.stringify(payload) },
    ),
  reviewAttempt: (
    instId: string,
    attemptId: string,
    payload: { status: "passed" | "needs_work"; score: number; evaluator_notes: string },
  ) =>
    apiRequest<AssessmentAttempt>(
      `/tenants/institutions/${instId}/assessments/attempts/${attemptId}/review/`,
      { method: "POST", body: JSON.stringify(payload) },
    ),

  listDrives: (instId: string) =>
    apiRequest<PlacementDrive[]>(
      `/tenants/institutions/${instId}/placements/drives/`,
    ),
  analyzeJobDescription: (
    instId: string,
    payload: { role_title: string; description: string },
  ) =>
    apiRequest<{
      role_title: string;
      extracted_skills: string[];
      demand_summary: string;
      inference_mode: string;
    }>(`/tenants/institutions/${instId}/placements/analyze-jd/`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  createDrive: (
    instId: string,
    payload: {
      company_name: string;
      role_title: string;
      description: string;
      required_skills: string[];
      min_cgpa: number;
      location: string;
      package_lpa: string;
    },
  ) =>
    apiRequest<PlacementDrive>(
      `/tenants/institutions/${instId}/placements/drives/`,
      { method: "POST", body: JSON.stringify(payload) },
    ),
  updateDrive: (
    instId: string,
    driveId: string,
    payload: Partial<
      Pick<PlacementDrive, "status" | "location" | "package_lpa" | "is_recruiter_visible">
    >,
  ) =>
    apiRequest<PlacementDrive>(
      `/tenants/institutions/${instId}/placements/drives/${driveId}/`,
      { method: "PATCH", body: JSON.stringify(payload) },
    ),
  applyToDrive: (instId: string, driveId: string) =>
    apiRequest<DriveApplication>(
      `/tenants/institutions/${instId}/placements/drives/${driveId}/apply/`,
      { method: "POST" },
    ),
  runShortlist: (instId: string, driveId: string) =>
    apiRequest<DriveApplication[]>(
      `/tenants/institutions/${instId}/placements/drives/${driveId}/shortlist/`,
      { method: "POST" },
    ),
  listApplications: (instId: string) =>
    apiRequest<DriveApplication[]>(
      `/tenants/institutions/${instId}/placements/applications/`,
    ),
  decideApplication: (
    instId: string,
    applicationId: string,
    human_decision: "approved" | "rejected",
    decision_reason: string,
  ) =>
    apiRequest<DriveApplication>(
      `/tenants/institutions/${instId}/placements/applications/${applicationId}/decision/`,
      {
        method: "POST",
        body: JSON.stringify({ human_decision, decision_reason }),
      },
    ),

  listMemberships: (instId: string) =>
    apiRequest<InstitutionMembershipRecord[]>(
      `/tenants/institutions/${instId}/memberships/`,
    ),
  updateMembership: (
    instId: string,
    membershipId: string,
    payload: Partial<
      Pick<InstitutionMembershipRecord, "role" | "is_active" | "is_recruiter_visible">
    >,
  ) =>
    apiRequest<InstitutionMembershipRecord>(
      `/tenants/institutions/${instId}/memberships/${membershipId}/`,
      { method: "PATCH", body: JSON.stringify(payload) },
    ),

  getAuditLedger: (instId: string) =>
    apiRequest<AuditLedgerResponse>(`/tenants/institutions/${instId}/audit/`),
};
