import { ApiClientError, apiDownload, apiRequest } from "@/lib/api-client";
import type {
  AssessmentAssignment,
  AssessmentAttempt,
  AuditLedgerResponse,
  BadgeCollectionResponse,
  BadgeDefinitionRecord,
  CompetencyHistoryRecord,
  DashboardOverviewResponse,
  Department,
  DriveApplication,
  EducationRecord,
  EvidenceArtifact,
  EvidenceRevision,
  GitHubStatusResponse,
  InstitutionInvitationRecord,
  InstitutionMembershipRecord,
  InstitutionalReportResponse,
  MembershipRole,
  InterviewRound,
  NotificationItem,
  OpsStatusResponse,
  PaginatedResponse,
  PlacementDrive,
  PlacementOffer,
  PracticalAssessment,
  PublicStudentVerifyPayload,
  QuestionBankItem,
  RbacMatrixResponse,
  SkillCompetency,
  SkillGapResult,
  StudentAnalytics,
  StudentBadgeAwardRecord,
  StudentDigitalIdPayload,
  StudentImportBatch,
  StudentImportResponse,
  StudentProfile,
  StudentStatus,
  UserProfile,
} from "@/types/domain";

function toQueryString(params?: Record<string, string | number | boolean | undefined | null>): string {
  if (!params) return "";
  const sp = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== null && v !== "") {
      sp.set(k, String(v));
    }
  }
  const qs = sp.toString();
  return qs ? `?${qs}` : "";
}

export interface EvidenceSubmitPayload {
  kind: EvidenceArtifact["kind"];
  title: string;
  source_url?: string;
  summary: string;
  claimed_skills?: string[];
  tags?: string[];
  academic_term?: string;
  course_or_project_code?: string;
  team_role?: string;
  attachment?: File | null;
}

function buildEvidenceBody(payload: Partial<EvidenceSubmitPayload>): {
  body: FormData | string;
} {
  if (payload.attachment instanceof File) {
    const fd = new FormData();
    if (payload.kind !== undefined) fd.append("kind", payload.kind);
    if (payload.title !== undefined) fd.append("title", payload.title);
    if (payload.source_url !== undefined) fd.append("source_url", payload.source_url);
    if (payload.summary !== undefined) fd.append("summary", payload.summary);
    if (payload.academic_term !== undefined) fd.append("academic_term", payload.academic_term);
    if (payload.course_or_project_code !== undefined) {
      fd.append("course_or_project_code", payload.course_or_project_code);
    }
    if (payload.team_role !== undefined) fd.append("team_role", payload.team_role);
    for (const skill of payload.claimed_skills ?? []) {
      fd.append("claimed_skills", skill);
    }
    for (const tag of payload.tags ?? []) {
      fd.append("tags", tag);
    }
    fd.append("attachment", payload.attachment);
    return { body: fd };
  }
  const { attachment: _unused, ...jsonPayload } = payload;
  void _unused;
  return { body: JSON.stringify(jsonPayload) };
}

export interface StudentQueryParams {
  q?: string;
  department_id?: string;
  status?: StudentStatus | "";
  graduation_year?: number | string;
  min_cgpa?: string;
  ordering?: string;
  consented_only?: boolean;
  page?: number;
  page_size?: number;
}

export interface EvidenceQueryParams {
  q?: string;
  kind?: EvidenceArtifact["kind"] | "";
  verification_status?: EvidenceArtifact["verification_status"] | "";
  student_id?: string;
  tag?: string;
  include_archived?: boolean;
  ordering?: string;
  page?: number;
  page_size?: number;
}

export const authService = {
  login: (email: string, password: string) =>
    apiRequest<UserProfile>("/accounts/login/", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  demoLogin: async (role: MembershipRole): Promise<UserProfile> => {
    let res: Response;
    try {
      res = await fetch("/api/demo-login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ role }),
      });
    } catch {
      throw new ApiClientError(
        "Core API is unreachable on http://127.0.0.1:8000.",
        0,
        undefined,
        "offline",
        "OFFLINE",
      );
    }
    const payload = await res.json().catch(() => ({}));
    if (!res.ok) {
      const detail =
        typeof (payload as Record<string, unknown>)?.detail === "string"
          ? ((payload as Record<string, unknown>).detail as string)
          : `Dummy login failed (${res.status})`;
      throw new ApiClientError(
        detail,
        res.status,
        payload,
        res.status >= 502 ? "offline" : "authentication_failed",
        res.status >= 502 ? "OFFLINE" : "AUTHENTICATION FAILED",
      );
    }
    return payload as UserProfile;
  },
  logout: () =>
    apiRequest<{ detail: string }>("/accounts/logout/", { method: "POST" }),
  me: () => apiRequest<UserProfile>("/accounts/me/"),
  acceptInvitation: (token: string) =>
    apiRequest<Record<string, unknown>>("/accounts/invitations/accept/", {
      method: "POST",
      body: JSON.stringify({ token }),
    }),
};

export const tenantService = {
  listDepartments: (instId: string, activeOnly = false) =>
    apiRequest<Department[]>(
      `/tenants/institutions/${instId}/departments/${activeOnly ? "?active_only=true" : ""}`,
    ),
  createDepartment: (
    instId: string,
    payload: { code: string; name: string; is_active?: boolean },
  ) =>
    apiRequest<Department>(`/tenants/institutions/${instId}/departments/`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateDepartment: (
    instId: string,
    departmentId: string,
    payload: Partial<Pick<Department, "code" | "name" | "is_active">>,
  ) =>
    apiRequest<Department>(
      `/tenants/institutions/${instId}/departments/${departmentId}/`,
      {
        method: "PATCH",
        body: JSON.stringify(payload),
      },
    ),

  listStudents: (instId: string, params?: Omit<StudentQueryParams, "page" | "page_size">) =>
    apiRequest<StudentProfile[]>(
      `/tenants/institutions/${instId}/students/${toQueryString(params as Record<string, string | number | boolean | undefined>)}`,
    ),
  listStudentsPage: (instId: string, params: StudentQueryParams) =>
    apiRequest<PaginatedResponse<StudentProfile>>(
      `/tenants/institutions/${instId}/students/${toQueryString({
        ...params,
        page: params.page ?? 1,
        page_size: params.page_size ?? 12,
      })}`,
    ),
  onboardStudent: (
    instId: string,
    payload: {
      enrollment_number: string;
      department_ref?: string | null;
      department?: string;
      graduation_year: number;
      github_username?: string;
      linkedin_url?: string;
      portfolio_url?: string;
      bio?: string;
      career_interests?: string[];
      soft_skills?: string[];
    },
  ) =>
    apiRequest<StudentProfile>(`/tenants/institutions/${instId}/students/onboard/`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  createStudent: (
    instId: string,
    payload: {
      email: string;
      full_name?: string;
      enrollment_number: string;
      department_ref?: string | null;
      department?: string;
      graduation_year: number;
      cgpa: string | number;
      status?: StudentStatus;
      is_recruiter_visible?: boolean;
    },
  ) =>
    apiRequest<StudentProfile>(`/tenants/institutions/${instId}/students/`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getMyStudentProfile: (instId: string) =>
    apiRequest<StudentProfile>(`/tenants/institutions/${instId}/students/me/`),
  updateMyStudentProfile: (
    instId: string,
    payload: Partial<
      Pick<
        StudentProfile,
        | "github_username"
        | "linkedin_url"
        | "portfolio_url"
        | "bio"
        | "career_interests"
        | "soft_skills"
        | "is_recruiter_visible"
      >
    >,
  ) =>
    apiRequest<StudentProfile>(`/tenants/institutions/${instId}/students/me/`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  updateStudentAcademic: (
    instId: string,
    studentId: string,
    payload: Partial<{
      enrollment_number: string;
      department_ref: string | null;
      department: string;
      graduation_year: number;
      cgpa: string | number;
      status: StudentStatus;
    }>,
  ) =>
    apiRequest<StudentProfile>(`/tenants/institutions/${instId}/students/${studentId}/`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  getStudentAnalytics: (instId: string, departmentId?: string) =>
    apiRequest<StudentAnalytics>(
      `/tenants/institutions/${instId}/students/analytics/${toQueryString({
        department_id: departmentId,
      })}`,
    ),
  listStudentImportBatches: (instId: string) =>
    apiRequest<StudentImportBatch[]>(`/tenants/institutions/${instId}/students/import/`),
  importStudentsCsv: (instId: string, file: File, dryRun: boolean) => {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("dry_run", dryRun ? "true" : "false");
    return apiRequest<StudentImportResponse>(
      `/tenants/institutions/${instId}/students/import/`,
      {
        method: "POST",
        body: fd,
      },
    );
  },
  getDashboard: (instId: string) =>
    apiRequest<DashboardOverviewResponse>(
      `/tenants/institutions/${instId}/dashboard/`,
    ),
  getRbacMatrix: (instId: string) =>
    apiRequest<RbacMatrixResponse>(`/tenants/institutions/${instId}/rbac/`),
  listEducation: (instId: string, studentId?: string) =>
    apiRequest<EducationRecord[]>(
      `/tenants/institutions/${instId}/students/education/${toQueryString({
        student_id: studentId,
      })}`,
    ),
  addEducation: (
    instId: string,
    payload: {
      student_id?: string;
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
  updateEducation: (
    instId: string,
    eduId: string,
    payload: Partial<{
      degree: string;
      institution_name: string;
      field_of_study: string;
      start_year: number;
      end_year: number | null;
      grade: string;
      is_verified_by_institution: boolean;
    }>,
  ) =>
    apiRequest<EducationRecord>(
      `/tenants/institutions/${instId}/students/education/${eduId}/`,
      {
        method: "PATCH",
        body: JSON.stringify(payload),
      },
    ),
  deleteEducation: (instId: string, eduId: string) =>
    apiRequest<void>(`/tenants/institutions/${instId}/students/education/${eduId}/`, {
      method: "DELETE",
    }),

  listEvidence: (instId: string, params?: Omit<EvidenceQueryParams, "page" | "page_size">) =>
    apiRequest<EvidenceArtifact[]>(
      `/tenants/institutions/${instId}/evidence/${toQueryString(params as Record<string, string | number | boolean | undefined>)}`,
    ),
  listEvidencePage: (instId: string, params: EvidenceQueryParams) =>
    apiRequest<PaginatedResponse<EvidenceArtifact>>(
      `/tenants/institutions/${instId}/evidence/${toQueryString({
        ...params,
        page: params.page ?? 1,
        page_size: params.page_size ?? 10,
      })}`,
    ),
  submitEvidence: (instId: string, payload: EvidenceSubmitPayload) => {
    const { body } = buildEvidenceBody(payload);
    return apiRequest<EvidenceArtifact>(`/tenants/institutions/${instId}/evidence/`, {
      method: "POST",
      body,
    });
  },
  updateEvidence: (
    instId: string,
    evidenceId: string,
    payload: Partial<EvidenceSubmitPayload>,
  ) => {
    const { body } = buildEvidenceBody(payload);
    return apiRequest<EvidenceArtifact>(
      `/tenants/institutions/${instId}/evidence/${evidenceId}/`,
      {
        method: "PATCH",
        body,
      },
    );
  },
  archiveEvidence: (instId: string, evidenceId: string) =>
    apiRequest<void>(`/tenants/institutions/${instId}/evidence/${evidenceId}/`, {
      method: "DELETE",
    }),
  resubmitEvidence: (
    instId: string,
    evidenceId: string,
    payload: Partial<EvidenceSubmitPayload>,
  ) => {
    const { body } = buildEvidenceBody(payload);
    return apiRequest<EvidenceArtifact>(
      `/tenants/institutions/${instId}/evidence/${evidenceId}/resubmit/`,
      {
        method: "POST",
        body,
      },
    );
  },
  listEvidenceRevisions: (instId: string, evidenceId: string) =>
    apiRequest<EvidenceRevision[]>(
      `/tenants/institutions/${instId}/evidence/${evidenceId}/revisions/`,
    ),
  downloadEvidenceAttachment: (
    instId: string,
    evidenceId: string,
    version?: number,
    fallbackName = "evidence_attachment",
  ) =>
    apiDownload(
      `/tenants/institutions/${instId}/evidence/${evidenceId}/download/${toQueryString({ version })}`,
      fallbackName,
    ),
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
  listCompetencyHistory: (instId: string) =>
    apiRequest<CompetencyHistoryRecord[]>(
      `/tenants/institutions/${instId}/competencies/history/`,
    ),
  claimSkill: (
    instId: string,
    payload: { skill_name: string; category: string; claimed_level: string },
  ) =>
    apiRequest<SkillCompetency>(`/tenants/institutions/${instId}/competencies/`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  appealCompetency: (instId: string, competencyId: string, appeal_notes: string) =>
    apiRequest<SkillCompetency>(
      `/tenants/institutions/${instId}/competencies/${competencyId}/appeal/`,
      { method: "POST", body: JSON.stringify({ appeal_notes }) },
    ),
  reviewCompetency: (
    instId: string,
    competencyId: string,
    payload: {
      verification_state: "verified" | "rejected" | "reassessment_required" | "expired";
      confidence_score?: number;
      rationale?: string;
    },
  ) =>
    apiRequest<SkillCompetency>(
      `/tenants/institutions/${instId}/competencies/${competencyId}/review/`,
      { method: "POST", body: JSON.stringify(payload) },
    ),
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

  listQuestionBank: (instId: string, skill?: string) =>
    apiRequest<QuestionBankItem[]>(
      `/tenants/institutions/${instId}/assessments/question-bank/${toQueryString({ skill })}`,
    ),
  createQuestionBankItem: (
    instId: string,
    payload: Partial<QuestionBankItem>,
  ) =>
    apiRequest<QuestionBankItem>(
      `/tenants/institutions/${instId}/assessments/question-bank/`,
      { method: "POST", body: JSON.stringify(payload) },
    ),
  generateQuestionBankItems: (
    instId: string,
    payload: { skill_name: string; difficulty?: string; count?: number; save_to_bank?: boolean },
  ) =>
    apiRequest<{ inference_mode: string; saved_items: QuestionBankItem[] }>(
      `/tenants/institutions/${instId}/assessments/question-bank/generate/`,
      { method: "POST", body: JSON.stringify(payload) },
    ),
  listAssignments: (instId: string) =>
    apiRequest<AssessmentAssignment[]>(
      `/tenants/institutions/${instId}/assessments/assignments/`,
    ),
  startAssignment: (instId: string, assignmentId: string) =>
    apiRequest<AssessmentAttempt>(
      `/tenants/institutions/${instId}/assessments/assignments/${assignmentId}/start/`,
      { method: "POST" },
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
    payload: {
      assessment_id: string;
      submission_url: string;
      submission_notes: string;
      submitted_code?: string;
      submitted_answers?: Record<string, unknown>;
      integrity_telemetry?: Record<string, unknown>;
    },
  ) =>
    apiRequest<AssessmentAttempt>(
      `/tenants/institutions/${instId}/assessments/attempts/`,
      { method: "POST", body: JSON.stringify(payload) },
    ),
  submitExistingAttempt: (
    instId: string,
    attemptId: string,
    payload: {
      submission_url?: string;
      submission_notes?: string;
      submitted_code?: string;
      submitted_answers?: Record<string, unknown>;
      integrity_telemetry?: Record<string, unknown>;
    },
  ) =>
    apiRequest<AssessmentAttempt>(
      `/tenants/institutions/${instId}/assessments/attempts/${attemptId}/submit/`,
      { method: "POST", body: JSON.stringify(payload) },
    ),
  submitCodeDefense: (
    instId: string,
    attemptId: string,
    answers: Array<{ question_id: string; answer: string }>,
  ) =>
    apiRequest<AssessmentAttempt>(
      `/tenants/institutions/${instId}/assessments/attempts/${attemptId}/defense/`,
      { method: "POST", body: JSON.stringify({ answers }) },
    ),
  reviewAttemptIntegrity: (
    instId: string,
    attemptId: string,
    integrity_status: "clean" | "advisory_flag" | "human_reviewed" | "cleared",
    notes: string,
  ) =>
    apiRequest<AssessmentAttempt>(
      `/tenants/institutions/${instId}/assessments/attempts/${attemptId}/integrity/`,
      { method: "POST", body: JSON.stringify({ integrity_status, notes }) },
    ),
  reviewAttempt: (
    instId: string,
    attemptId: string,
    payload: {
      status: "passed" | "needs_work";
      score: number;
      evaluator_notes: string;
      require_reassessment?: boolean;
    },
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

  listInterviews: (instId: string) =>
    apiRequest<InterviewRound[]>(
      `/tenants/institutions/${instId}/placements/interviews/`,
    ),
  scheduleInterview: (
    instId: string,
    payload: {
      application_id: string;
      round_number?: number;
      stage?: string;
      scheduled_at: string;
      duration_minutes?: number;
      location_or_link?: string;
      interviewer_name: string;
      interviewer_email?: string;
      notes?: string;
    },
  ) =>
    apiRequest<InterviewRound>(
      `/tenants/institutions/${instId}/placements/interviews/`,
      { method: "POST", body: JSON.stringify(payload) },
    ),
  updateInterview: (
    instId: string,
    interviewId: string,
    payload: Partial<{
      status: string;
      scheduled_at: string;
      location_or_link: string;
      technical_score: number;
      recommendation: string;
      feedback: string;
      notes: string;
    }>,
  ) =>
    apiRequest<InterviewRound>(
      `/tenants/institutions/${instId}/placements/interviews/${interviewId}/`,
      { method: "PATCH", body: JSON.stringify(payload) },
    ),

  listOffers: (instId: string) =>
    apiRequest<PlacementOffer[]>(
      `/tenants/institutions/${instId}/placements/offers/`,
    ),
  createOffer: (
    instId: string,
    payload: {
      application_id: string;
      role_title?: string;
      compensation_lpa: string;
      compensation_details?: string;
      decision_notes?: string;
    },
  ) =>
    apiRequest<PlacementOffer>(
      `/tenants/institutions/${instId}/placements/offers/`,
      { method: "POST", body: JSON.stringify(payload) },
    ),
  actionOffer: (
    instId: string,
    offerId: string,
    action: "submit_for_approval" | "approve_and_release" | "accept" | "reject" | "withdraw",
    notes = "",
  ) =>
    apiRequest<PlacementOffer>(
      `/tenants/institutions/${instId}/placements/offers/${offerId}/action/`,
      { method: "POST", body: JSON.stringify({ action, notes }) },
    ),

  getReports: (instId: string, reportType = "summary") =>
    apiRequest<InstitutionalReportResponse>(
      `/tenants/institutions/${instId}/placements/reports/${toQueryString({ type: reportType })}`,
    ),
  exportReport: (instId: string, reportType: string, exportFormat: "csv" | "xlsx") =>
    apiDownload(
      `/tenants/institutions/${instId}/placements/reports/export/${toQueryString({
        type: reportType,
        export_format: exportFormat,
      })}`,
      `talenttrace_${reportType}.${exportFormat}`,
    ),

  listNotifications: (instId: string) =>
    apiRequest<NotificationItem[]>(
      `/tenants/institutions/${instId}/notifications/`,
    ),
  markNotificationRead: (instId: string, notificationId: string) =>
    apiRequest<NotificationItem>(
      `/tenants/institutions/${instId}/notifications/${notificationId}/read/`,
      { method: "POST" },
    ),

  getGitHubStatus: (instId: string) =>
    apiRequest<GitHubStatusResponse>(
      `/tenants/institutions/${instId}/integrations/github/status/`,
    ),
  getGitHubAuthorizeUrl: (instId: string) =>
    apiRequest<{ authorize_url: string; state: string; scope: string }>(
      `/tenants/institutions/${instId}/integrations/github/authorize/`,
    ),
  disconnectGitHub: (instId: string) =>
    apiRequest<{ detail: string }>(
      `/tenants/institutions/${instId}/integrations/github/disconnect/`,
      { method: "POST" },
    ),
  linkGitHubRepo: (instId: string, repo_full_name: string) =>
    apiRequest<Record<string, unknown>>(
      `/tenants/institutions/${instId}/integrations/github/repos/link/`,
      { method: "POST", body: JSON.stringify({ repo_full_name, create_evidence: true }) },
    ),

  getOpsStatus: (instId: string) =>
    apiRequest<OpsStatusResponse>(`/tenants/institutions/${instId}/ops/jobs/`),
  processDueOpsJobs: (instId: string) =>
    apiRequest<{ processed_count: number }>(
      `/tenants/institutions/${instId}/ops/jobs/`,
      { method: "POST" },
    ),

  getBadgeCollection: (
    instId: string,
    opts?: { student_id?: string; scope?: "core" | "all" },
  ) =>
    apiRequest<BadgeCollectionResponse>(
      `/tenants/institutions/${instId}/badges/${toQueryString(opts ?? {})}`,
    ),
  listBadgeDefinitions: (instId: string, coreOnly?: boolean) =>
    apiRequest<BadgeDefinitionRecord[]>(
      `/tenants/institutions/${instId}/badges/definitions/${toQueryString(
        coreOnly ? { core_only: "true" } : {},
      )}`,
    ),
  updateBadgeDefinition: (
    instId: string,
    definitionId: string,
    payload: Partial<
      Pick<BadgeDefinitionRecord, "name" | "description" | "unlock_criteria" | "threshold" | "is_active" | "rarity">
    >,
  ) =>
    apiRequest<BadgeDefinitionRecord>(
      `/tenants/institutions/${instId}/badges/definitions/${definitionId}/`,
      { method: "PATCH", body: JSON.stringify(payload) },
    ),
  evaluateBadges: (instId: string, student_id?: string) =>
    apiRequest<{ evaluated_students: number; newly_awarded: number }>(
      `/tenants/institutions/${instId}/badges/evaluate/`,
      { method: "POST", body: JSON.stringify(student_id ? { student_id } : {}) },
    ),
  revokeBadgeAward: (instId: string, awardId: string, reason: string) =>
    apiRequest<StudentBadgeAwardRecord>(
      `/tenants/institutions/${instId}/badges/awards/${awardId}/revoke/`,
      { method: "POST", body: JSON.stringify({ reason }) },
    ),
  verifyBadgeCode: (instId: string, verificationCode: string) =>
    apiRequest<{
      verified: boolean;
      verification_code: string;
      badge_name: string;
      institution_name: string;
      holder: string;
      earned_at: string;
      verification_requirement: string;
    }>(`/tenants/institutions/${instId}/badges/verify/${verificationCode}/`),

  getMfaStatus: () =>
    apiRequest<{
      mfa_enabled: boolean;
      devices: Array<{ id: string; device_type: string; label: string; is_verified: boolean; last_used_at?: string | null }>;
      remaining_recovery_codes: number;
    }>("/accounts/mfa/"),
  startMfaSetup: (label: string) =>
    apiRequest<{
      device_id: string;
      otpauth_uri: string;
      manual_secret: string;
      recovery_codes: string[];
    }>("/accounts/mfa/", { method: "POST", body: JSON.stringify({ label }) }),
  verifyMfaSetup: (code: string) =>
    apiRequest<{ mfa_enabled: boolean }>("/accounts/mfa/verify/", {
      method: "POST",
      body: JSON.stringify({ code }),
    }),
  disableMfa: (payload: { password?: string; otp_code?: string }) =>
    apiRequest<{ mfa_enabled: boolean }>("/accounts/mfa/disable/", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  requestWebAuthnOptions: (purpose: "register" | "assert" = "register") =>
    apiRequest<{ challenge_id: string; options: Record<string, unknown> }>(
      "/accounts/webauthn/options/",
      { method: "POST", body: JSON.stringify({ purpose }) },
    ),
  listSessions: () =>
    apiRequest<
      Array<{
        id: string;
        session_key_prefix: string;
        user_agent: string;
        ip_prefix: string;
        is_revoked: boolean;
        is_current: boolean;
        last_seen_at: string;
      }>
    >("/accounts/sessions/"),
  revokeSession: (sessionId: string) =>
    apiRequest<{ id: string; is_revoked: boolean }>(
      `/accounts/sessions/${sessionId}/revoke/`,
      { method: "POST" },
    ),

  getBillingOverview: (instId: string) =>
    apiRequest<{
      stripe_configured: boolean;
      subscription: {
        id: string;
        plan_code: string;
        plan_name: string;
        status: string;
        monthly_price_cents: number;
        limits: {
          max_students: number;
          max_staff: number;
          max_assessments_per_month: number;
          max_ai_calls_per_month: number;
          max_storage_mb: number;
        };
      };
      usage: {
        period_ym: string;
        students_count: number;
        assessments_count: number;
        ai_calls_count: number;
        storage_bytes: number;
      };
      available_plans: Array<{ code: string; name: string; monthly_price_cents: number }>;
    }>(`/tenants/institutions/${instId}/billing/`),
  switchBillingPlan: (instId: string, plan_code: string) =>
    apiRequest<{ plan_code: string; status: string }>(
      `/tenants/institutions/${instId}/billing/`,
      { method: "PATCH", body: JSON.stringify({ plan_code }) },
    ),

  listSsoProviders: (instId: string) =>
    apiRequest<
      Array<{ id: string; provider_name: string; protocol: string; issuer_url: string; is_active: boolean }>
    >(`/tenants/institutions/${instId}/sso/providers/`),
  createSsoProvider: (
    instId: string,
    payload: {
      protocol: "oidc" | "saml2";
      provider_name: string;
      issuer_url: string;
      client_id: string;
      authorization_endpoint: string;
    },
  ) =>
    apiRequest<Record<string, unknown>>(
      `/tenants/institutions/${instId}/sso/providers/`,
      { method: "POST", body: JSON.stringify(payload) },
    ),

  getSisStatus: (instId: string) =>
    apiRequest<{
      connector: Record<string, unknown> | null;
      runs: Array<{
        id: string;
        status: string;
        records_received: number;
        records_matched: number;
        records_updated: number;
      }>;
    }>(`/tenants/institutions/${instId}/integrations/sis/`),
  reconcileSisCsv: (instId: string, csv_data: string, apply_updates: boolean) =>
    apiRequest<{
      id: string;
      status: string;
      records_received: number;
      records_matched: number;
      records_updated: number;
      discrepancies: Array<Record<string, unknown>>;
    }>(`/tenants/institutions/${instId}/integrations/sis/reconcile/`, {
      method: "POST",
      body: JSON.stringify({ csv_data, apply_updates }),
    }),

  listInvitations: (instId: string) =>
    apiRequest<InstitutionInvitationRecord[]>(
      `/tenants/institutions/${instId}/invitations/`,
    ),
  createInvitation: (
    instId: string,
    payload: { email: string; role: MembershipRole; ttl_hours?: number },
  ) =>
    apiRequest<{
      invitation: InstitutionInvitationRecord;
      invite_token: string;
    }>(`/tenants/institutions/${instId}/invitations/`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getDigitalId: (instId?: string) =>
    apiRequest<StudentDigitalIdPayload>(
      instId
        ? `/tenants/institutions/${instId}/students/me/digital-id/`
        : "/student/digital-id/",
    ),
  updateDigitalIdPrivacy: (
    payload: { show_photo_publicly?: boolean; show_social_links_publicly?: boolean },
    instId?: string,
  ) =>
    apiRequest<StudentDigitalIdPayload>(
      instId
        ? `/tenants/institutions/${instId}/students/me/digital-id/`
        : "/student/digital-id/",
      {
        method: "PATCH",
        body: JSON.stringify(payload),
      },
    ),
  getDigitalIdVerification: (instId?: string) =>
    apiRequest<{
      credential_code: string;
      public_token: string;
      verification_path: string;
      credential_status: string;
      identity_verified: boolean;
      institution_verified: boolean;
      issued_at: string;
      expires_at: string | null;
      revoked_at: string | null;
    }>(
      `/student/digital-id/verification/${instId ? `?institution_id=${encodeURIComponent(instId)}` : ""}`,
    ),
  uploadStudentPhoto: (instId: string, file: File) => {
    const fd = new FormData();
    fd.append("photo", file);
    return apiRequest<StudentProfile>(
      `/tenants/institutions/${instId}/students/me/photo/`,
      {
        method: "POST",
        body: fd,
      },
    );
  },
  deleteStudentPhoto: (instId: string) =>
    apiRequest<StudentProfile>(
      `/tenants/institutions/${instId}/students/me/photo/`,
      { method: "DELETE" },
    ),
  manageStudentDigitalId: (
    instId: string,
    studentId: string,
    payload: {
      action: "verify_identity" | "unverify_identity" | "revoke" | "restore" | "set_expiry";
      reason?: string;
      expires_at?: string | null;
    },
  ) =>
    apiRequest<StudentDigitalIdPayload>(
      `/tenants/institutions/${instId}/students/${studentId}/digital-id/manage/`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
    ),
  getPublicStudentVerify: (token: string) =>
    apiRequest<PublicStudentVerifyPayload>(
      `/public/verify/student/${encodeURIComponent(token)}/`,
    ),
};
