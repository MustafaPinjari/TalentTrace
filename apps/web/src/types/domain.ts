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

export interface InstitutionInvitationRecord {
  id: string;
  institution: string;
  email: string;
  role: MembershipRole;
  status: "pending" | "accepted" | "revoked" | "expired";
  expires_at: string;
  accepted_at: string | null;
  created_at: string;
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
  linkedin_url?: string;
  portfolio_url: string;
  bio: string;
  career_interests: string[];
  soft_skills: string[];
  is_recruiter_visible: boolean;
  identity_verified?: boolean;
  identity_verified_at?: string | null;
  has_profile_photo?: boolean;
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
  verification_state:
    | "claimed"
    | "ai_inferred"
    | "assessment_pending"
    | "assessed"
    | "pending_human_approval"
    | "verified"
    | "failed"
    | "expired"
    | "rejected"
    | "reassessment_required"
    | "gap";
  evidence_count: number;
  learning_recommendation: string;
  last_assessment_attempt?: string | null;
  reassessment_count?: number;
  verified_at?: string | null;
  expires_at?: string | null;
  rejection_reason?: string;
  appeal_status?: "none" | "requested" | "under_review" | "resolved";
  appeal_notes?: string;
}

export interface QuestionBankItem {
  id: string;
  institution: string;
  taxonomy_item: string | null;
  skill_name: string;
  subskill: string;
  difficulty: "beginner" | "intermediate" | "advanced";
  question_type:
    | "conceptual"
    | "debugging"
    | "coding"
    | "sql_orm"
    | "api_design"
    | "security"
    | "practical";
  title: string;
  prompt_template: string;
  parameter_pool: Record<string, unknown>;
  starter_code: string;
  expected_outcomes: string[];
  evaluation_rubric: string[];
  hidden_test_suite?: Record<string, unknown>;
  runtime: string;
  time_limit_seconds: number;
  max_marks: number;
  weight: string;
  version: number;
  is_active: boolean;
  created_at: string;
}

export interface AssessmentAssignment {
  id: string;
  institution: string;
  student: string;
  student_name: string;
  enrollment_number: string;
  competency: string | null;
  evidence_artifact: string | null;
  assessment: string | null;
  assessment_title: string;
  target_skill: string;
  difficulty: string;
  question_count: number;
  time_limit_seconds: number;
  max_attempts: number;
  attempts_used: number;
  trigger_reason: string;
  status: "pending" | "in_progress" | "completed" | "expired";
  due_at: string | null;
  created_at: string;
}

export interface RandomizedQuestionSnapshot {
  id: string;
  source: string;
  version: number;
  title: string;
  subskill: string;
  question_type: string;
  difficulty: string;
  prompt: string;
  starter_code: string;
  evaluation_rubric: string[];
  time_limit_seconds: number;
  max_marks: number;
  weight: number;
}

export interface CodeDefenseQuestion {
  id: string;
  code_reference: string;
  focus_concept: string;
  question: string;
}

export interface CompetencyHistoryRecord {
  id: string;
  competency: string;
  skill_name: string;
  actor_email: string;
  actor_type: string;
  previous_state: string;
  new_state: string;
  confidence_score: number;
  rationale: string;
  created_at: string;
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
  assignment?: string | null;
  assessment: string;
  assessment_title: string;
  target_skill: string;
  student_name: string;
  enrollment_number: string;
  attempt_number?: number;
  config_version?: string;
  question_snapshot?: RandomizedQuestionSnapshot[];
  time_limit_seconds?: number;
  started_at?: string | null;
  expires_at?: string | null;
  submission_url: string;
  submission_notes: string;
  submitted_code?: string;
  submitted_answers?: Record<string, unknown>;
  submission_sha256?: string;
  execution_mode?: string;
  deterministic_score?: number;
  weighted_breakdown?: Record<string, unknown>;
  runner_result?: Record<string, unknown>;
  plagiarism_score?: number;
  plagiarism_details?: Record<string, unknown>;
  integrity_telemetry?: Record<string, unknown>;
  integrity_flags?: string[];
  integrity_status?: "clean" | "advisory_flag" | "human_reviewed" | "cleared";
  code_defense_questions?: CodeDefenseQuestion[];
  code_defense_answers?: Array<{ question_id: string; answer: string }>;
  code_defense_evaluation?: {
    overall_score?: number;
    recommendation?: string;
    summary?: string;
    inference_mode?: string;
  };
  score: number;
  status: "assigned" | "submitted" | "passed" | "needs_work";
  evaluator_notes: string;
}

export interface InterviewRound {
  id: string;
  application: string;
  drive: string;
  company_name: string;
  role_title: string;
  student: string;
  student_name: string;
  enrollment_number: string;
  round_number: number;
  stage: "technical" | "system_design" | "behavioral" | "hr";
  status: "scheduled" | "rescheduled" | "completed" | "cancelled";
  scheduled_at: string;
  duration_minutes: number;
  location_or_link: string;
  interviewer_name: string;
  interviewer_email: string;
  notes: string;
  technical_score: number | null;
  recommendation: "pending" | "strong_yes" | "yes" | "hold" | "no";
  feedback: string;
}

export interface PlacementOffer {
  id: string;
  application: string;
  drive: string;
  company_name: string;
  student: string;
  student_name: string;
  enrollment_number: string;
  role_title: string;
  compensation_lpa: string;
  compensation_details: string;
  joining_date: string | null;
  status: "draft" | "pending_approval" | "released" | "accepted" | "rejected" | "withdrawn";
  decision_notes: string;
  responded_at: string | null;
  created_at: string;
}

export interface NotificationItem {
  id: string;
  category: string;
  title: string;
  body: string;
  entity_type: string;
  entity_id: string;
  is_read: boolean;
  email_status: string;
  created_at: string;
}

export interface GitHubStatusResponse {
  oauth_configured: boolean;
  connection: {
    id: string;
    github_login: string;
    scope: string;
    is_active: boolean;
    connected_at: string;
  } | null;
  repositories: Array<{
    id: string;
    repo_full_name: string;
    repo_url: string;
    primary_language: string;
    commit_count: number;
    author_commit_count: number;
    detected_signals: string[];
    advisory_notes: string;
    synced_at: string;
  }>;
}

export interface OpsStatusResponse {
  counts: Record<string, number>;
  redis_queue: { configured: boolean; reachable: boolean; mode: string };
  runner: { reachable: boolean; body?: Record<string, unknown> };
  jobs: Array<{
    id: string;
    job_type: string;
    status: string;
    attempts: number;
    max_attempts: number;
    error_message: string;
    created_at: string;
  }>;
}

export interface InstitutionalReportResponse {
  report_type: string;
  summary: Record<string, unknown>;
  headers: string[];
  rows: Array<Array<string | number>>;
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

export type BadgeGroup = "technical" | "achievement" | "milestone";
export type BadgeRarity = "common" | "rare" | "epic" | "legendary";

export interface BadgeDefinitionRecord {
  id: string;
  slug: string;
  name: string;
  description: string;
  category: string;
  badge_group: BadgeGroup;
  image_path: string;
  mobile_asset: string;
  source_filename: string;
  unlock_criteria: string;
  rarity: BadgeRarity;
  verification_requirement: string;
  target_skill: string;
  rule_type: string;
  threshold: Record<string, unknown>;
  is_core_22: boolean;
  is_active: boolean;
  sort_order: number;
}

export interface StudentBadgeAwardRecord {
  id: string;
  badge: string;
  badge_slug: string;
  badge_name: string;
  description: string;
  category: string;
  badge_group: BadgeGroup;
  image_path: string;
  mobile_asset: string;
  rarity: BadgeRarity;
  unlock_criteria: string;
  verification_requirement: string;
  target_skill: string;
  is_core_22: boolean;
  student_id: string;
  student_name: string;
  enrollment_number: string;
  status: "earned" | "revoked";
  competency: string | null;
  assessment_attempt: string | null;
  evidence: string | null;
  verification_code: string;
  award_reason: string;
  earned_at: string;
  revoked_at: string | null;
  revocation_reason: string;
}

export interface LockedBadgeProgressRecord {
  definition: BadgeDefinitionRecord;
  eligible?: boolean;
  progress_percent: number;
  progress_detail: string;
}

export interface BadgeCollectionResponse {
  student: { id: string; full_name: string; enrollment_number: string } | null;
  earned: StudentBadgeAwardRecord[];
  locked: LockedBadgeProgressRecord[];
  recent_earned: StudentBadgeAwardRecord[];
  revoked: StudentBadgeAwardRecord[];
  summary: Record<string, number>;
}

export type DigitalCredentialStatus =
  | "verified"
  | "pending_verification"
  | "revoked"
  | "expired";

export interface DigitalIdCompetencyItem {
  id: string;
  skill_name: string;
  category: string;
  proficiency: "beginner" | "intermediate" | "advanced" | "expert";
  proficiency_label: string;
  progress_percent: number;
  confidence_score: number;
  verified: boolean;
}

export interface DigitalIdUnverifiedSkillItem {
  skill_name: string;
  proficiency_label: string;
  verification_state: string;
  verified: false;
}

export interface DigitalIdReadinessSummary {
  score: number | null;
  status: "scored" | "ready" | "assessment_pending" | "pending";
  label: string;
  career_label: string;
  categories?: {
    skills: number;
    projects: number;
    assessments: number | null;
    achievements: number;
  };
}

export interface DigitalIdAchievementBlock {
  key:
    | "hackathon_participation"
    | "project_excellence"
    | "verified_certifications"
    | "leadership_recognition";
  label: string;
  count: number;
  verified: boolean;
}

export interface DigitalIdBadgeSummary {
  name: string;
  slug: string;
  rarity: string;
  image_path: string;
  earned_at: string;
  verification_code: string;
}

export interface DigitalIdSocialLinks {
  github?: string;
  linkedin?: string;
  portfolio?: string;
}

export interface StudentDigitalIdPayload {
  credential_code: string;
  public_token: string;
  verification_path: string;
  credential_status: DigitalCredentialStatus;
  raw_status: string;
  identity_verified: boolean;
  institution_verified: boolean;
  show_photo_publicly: boolean;
  show_social_links_publicly: boolean;
  issued_at: string;
  expires_at: string | null;
  revoked_at: string | null;
  revocation_reason: string;
  student_name: string;
  designation: string;
  student_id: string;
  institution_id: string;
  institution_name: string;
  institution_code: string;
  course: string;
  batch: string;
  has_photo: boolean;
  photo_url: string | null;
  verified_competencies: DigitalIdCompetencyItem[];
  verified_skills_total: number;
  unverified_competencies: DigitalIdUnverifiedSkillItem[];
  unverified_skills_total: number;
  readiness: DigitalIdReadinessSummary;
  achievements: DigitalIdAchievementBlock[];
  badges: DigitalIdBadgeSummary[];
  social_links: DigitalIdSocialLinks;
}

export interface PublicStudentVerifyPayload {
  verified: boolean;
  credential_code: string;
  credential_status: DigitalCredentialStatus;
  identity_verified: boolean;
  institution_verified: boolean;
  issued_at: string;
  expires_at: string | null;
  revoked_at?: string | null;
  revocation_reason?: string;
  student_name: string;
  designation?: string;
  student_id_masked?: string;
  institution_name: string;
  course?: string;
  batch?: string;
  photo_url: string | null;
  verified_competencies: DigitalIdCompetencyItem[];
  readiness?: DigitalIdReadinessSummary;
  achievements: DigitalIdAchievementBlock[];
  badges: DigitalIdBadgeSummary[];
  social_links: DigitalIdSocialLinks;
}
