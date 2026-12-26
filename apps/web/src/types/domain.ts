export type MembershipRole =
  | "student"
  | "tp_officer"
  | "recruiter"
  | "university_admin";

export interface MembershipSummary {
  id: string;
  institution_id: string;
  institution_name: string;
  institution_code: string;
  role: MembershipRole;
  status: string;
  is_active: boolean;
  permissions: string[];
}

export interface ModuleStatusItem {
  key: string;
  label: string;
  status: "IMPLEMENTED_AND_TESTED" | "IMPLEMENTED_NOT_FULLY_VERIFIED" | "SCAFFOLDED" | "DOCUMENTED_NOT_IMPLEMENTED" | "PLANNED";
}

export interface DashboardOverviewResponse {
  institution: {
    id: string;
    name: string;
    slug: string;
    code: string;
    domain: string;
    is_active: boolean;
  };
  membership: {
    id: string;
    role: MembershipRole;
    status: string;
    is_active: boolean;
    is_recruiter_visible: boolean;
    permissions: string[];
  };
  metrics: Record<string, string | number | boolean>;
  module_statuses: ModuleStatusItem[];
}

export interface RbacMatrixResponse {
  institution_id: string;
  active_role: MembershipRole;
  granted_permissions: string[];
  full_matrix_available: boolean;
  roles: Record<string, string[]>;
  catalog: Array<{
    code: string;
    resource: string;
    action: string;
    description: string;
  }>;
}

export interface UserProfile {
  id: string;
  email: string;
  full_name: string;
  phone_number: string;
  headline: string;
  is_active: boolean;
  date_joined: string;
  memberships: MembershipSummary[];
}

export type StudentStatus = "active" | "placed" | "graduated" | "inactive";

export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface Department {
  id: string;
  institution: string;
  code: string;
  name: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface StudentProfile {
  id: string;
  institution: string;
  user: string;
  user_email: string;
  full_name: string;
  department_ref: string | null;
  department_code: string;
  enrollment_number: string;
  department: string;
  graduation_year: number;
  cgpa: string;
  status: StudentStatus;
  github_username: string;
  portfolio_url: string;
  bio: string;
  career_interests: string[];
  soft_skills: string[];
  is_recruiter_visible: boolean;
  onboarded_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface StudentAnalytics {
  institution_id: string;
  total_students: number;
  active_students: number;
  consented_students: number;
  average_cgpa: string;
  status_breakdown: Record<string, number>;
  department_breakdown: Array<{
    department: string;
    department_id: string | null;
    total: number;
    active: number;
    consented: number;
  }>;
  graduation_year_breakdown: Array<{
    graduation_year: number;
    total: number;
  }>;
  evidence_status_breakdown: Record<string, number>;
}

export interface StudentImportBatch {
  id: string;
  institution: string;
  uploaded_by: string | null;
  uploaded_by_email: string;
  filename: string;
  total_rows: number;
  created_count: number;
  updated_count: number;
  error_count: number;
  errors_summary: Array<{ row: number; error: string }>;
  status: "previewed" | "completed" | "partial" | "failed";
  created_at: string;
}

export interface StudentImportResponse {
  batch: StudentImportBatch;
  dry_run: boolean;
  rows_preview: Array<{
    row: number;
    email: string;
    enrollment_number: string;
    department: string;
    action: string;
  }>;
}

export interface EducationRecord {
  id: string;
  institution?: string;
  student?: string;
  student_name: string;
  enrollment_number: string;
  degree: string;
  institution_name: string;
  field_of_study: string;
  start_year: number;
  end_year: number | null;
  grade: string;
  is_verified_by_institution: boolean;
  created_at?: string;
}

export interface EvidenceArtifact {
  id: string;
  institution?: string;
  user?: string;
  student?: string;
  kind:
    | "repository"
    | "project"
    | "certificate"
    | "internship"
    | "assessment"
    | "demonstration"
    | "portfolio";
  title: string;
  source_url: string;
  summary: string;
  claimed_skills: string[];
  tags: string[];
  academic_term: string;
  course_or_project_code: string;
  team_role: string;
  original_filename?: string;
  content_type?: string;
  file_size_bytes?: number;
  file_sha256?: string;
  sha256_fingerprint: string;
  has_attachment: boolean;
  version: number;
  verification_status: "submitted" | "analyzed" | "verified" | "flagged" | "rejected";
  ai_confidence_score?: number;
  missing_metadata?: string[];
  rejection_reason?: string;
  student_name: string;
  enrollment_number: string;
  is_archived: boolean;
  archived_at: string | null;
  resubmitted_at: string | null;
  ai_analysis_notes: {
    detected_signals?: string[];
    suggested_confidence?: number;
    summary?: string;
    inference_mode?: string;
    officer_review_notes?: string;
    requires_human_approval?: boolean;
  };
  created_at: string;
  updated_at?: string;
}

export interface EvidenceRevision {
  id: string;
  institution: string;
  evidence: string;
  version_number: number;
  kind: EvidenceArtifact["kind"];
  title: string;
  source_url: string;
  summary: string;
  claimed_skills: string[];
  tags: string[];
  original_filename: string;
  content_type: string;
  file_size_bytes: number;
  file_sha256: string;
  sha256_fingerprint: string;
  verification_status: EvidenceArtifact["verification_status"];
  rejection_reason: string;
  submitted_by: string | null;
  submitted_by_email: string;
  has_attachment: boolean;
  created_at: string;
}

export interface SkillCompetency {
  id: string;
  student_name: string;
  enrollment_number: string;
  skill_name: string;
  category: string;
  claimed_level: string;
  ai_inferred_level?: string;
  ai_confidence_score?: number;
  verified_level: string;
  confidence_score: number;
  verification_state: "claimed" | "ai_inferred" | "assessed" | "verified" | "gap";
  evidence_count: number;
  learning_recommendation: string;
}

export interface SkillGapResult {
  target_role: string;
  matched_skills: string[];
  missing_skills: string[];
  readiness_score: number;
  inference_mode?: string;
  gap_details?: Array<{
    skill: string;
    priority: string;
    what_is_missing: string;
    why_it_matters: string;
    what_to_do: string;
    demonstrating_evidence: string;
  }>;
  learning_path: Array<{
    skill: string;
    milestone: string;
    suggested_check: string;
  }>;
  requires_human_approval: boolean;
}

export interface PracticalAssessment {
  id: string;
  title: string;
  target_skill: string;
  difficulty: string;
  prompt_spec: string;
  evaluation_rubric: string[];
}

export interface AssessmentAttempt {
  id: string;
  assessment: string;
  assessment_title: string;
  target_skill: string;
  student_name: string;
  enrollment_number: string;
  submission_url: string;
  submission_notes: string;
  score: number;
  status: "assigned" | "submitted" | "passed" | "needs_work";
  evaluator_notes: string;
}

export interface PlacementDrive {
  id: string;
  company_name: string;
  role_title: string;
  description: string;
  required_skills: string[];
  min_cgpa: string;
  location: string;
  package_lpa: string;
  status: "open" | "closed";
  created_by?: string | null;
  is_recruiter_visible?: boolean;
  applications_count: number;
}

export interface DriveApplication {
  id: string;
  drive: string;
  drive_title: string;
  student_name: string;
  enrollment_number: string;
  department: string;
  cgpa: string;
  is_recruiter_consented: boolean;
  ai_advisory_score: number;
  ai_advisory_rationale: Record<string, unknown>;
  human_decision: "pending" | "approved" | "rejected";
  decided_by_email: string;
  decision_reason: string;
  decided_at: string | null;
}

export interface InstitutionMembershipRecord {
  id: string;
  institution_id: string;
  user: string;
  user_email: string;
  user_full_name: string;
  role: MembershipRole;
  status: string;
  is_active: boolean;
  is_recruiter_visible: boolean;
}

export interface AuditEventRecord {
  id: string;
  actor_email: string;
  actor_type: string;
  action: string;
  entity_type: string;
  entity_id: string;
  summary: string;
  prev_event_hash: string;
  event_hash: string;
  created_at: string;
}

export interface AuditLedgerResponse {
  chain_valid: boolean;
  event_count: number;
  events: AuditEventRecord[];
}
