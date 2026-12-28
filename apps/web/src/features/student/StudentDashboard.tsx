"use client";

import Image from "next/image";
import { useCallback, useEffect, useState } from "react";
import {
  Award,
  Briefcase,
  CheckCircle2,
  ClipboardCheck,
  Compass,
  FolderKanban,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";

import {
  HorizontalBarChart,
  ReadinessGauge,
  StatProgressBar,
  type ChartDatum,
} from "@/components/charts/BrandCharts";
import { CareerGrowthIllustration } from "@/components/illustrations/EditorialArtwork";
import type { DashboardRenderContext } from "@/components/layout/DashboardShell";
import {
  ModuleStatusList,
  Panel,
  StatCard,
  StatusBadge,
} from "@/components/shared/DashboardWidgets";
import {
  Badge,
  Button,
  DashboardLoadingSkeleton,
  EmptyState,
  InlineAlert,
  Input,
} from "@/components/ui/Primitives";
import { EvidenceVaultWorkspace } from "@/features/evidence/EvidenceVaultWorkspace";
import { StudentAssessmentHub } from "@/features/assessments/StudentAssessmentHub";
import { AchievementBadgesGallery } from "@/features/badges/AchievementBadgesGallery";
import { SecuritySettingsPanel } from "@/features/authentication/SecuritySettingsPanel";
import {
  InterviewAndOfferPanel,
  NotificationsPanel,
} from "@/features/placement/Phase3SharedPanels";
import { StudentOnboardingAndProfilePanel } from "@/features/student/StudentOnboardingAndProfilePanel";
import { StudentDigitalIdWorkspace } from "@/features/digital-id/StudentDigitalIdWorkspace";
import { ApiClientError } from "@/lib/api-client";
import { tenantService } from "@/services/talenttrace";
import type {
  AssessmentAssignment,
  AssessmentAttempt,
  BadgeCollectionResponse,
  CompetencyHistoryRecord,
  DashboardOverviewResponse,
  DriveApplication,
  EducationRecord,
  EvidenceArtifact,
  GitHubStatusResponse,
  InterviewRound,
  NotificationItem,
  PlacementDrive,
  PlacementOffer,
  PracticalAssessment,
  SkillCompetency,
  SkillGapResult,
  StudentProfile,
} from "@/types/domain";

export function StudentDashboard({
  membership,
  activeTab,
  setActiveTab,
}: DashboardRenderContext) {
  const instId = membership.institution_id;

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [overview, setOverview] = useState<DashboardOverviewResponse | null>(null);
  const [profile, setProfile] = useState<StudentProfile | null>(null);
  const [education, setEducation] = useState<EducationRecord[]>([]);
  const [evidence, setEvidence] = useState<EvidenceArtifact[]>([]);
  const [competencies, setCompetencies] = useState<SkillCompetency[]>([]);
  const [assessments, setAssessments] = useState<PracticalAssessment[]>([]);
  const [assignments, setAssignments] = useState<AssessmentAssignment[]>([]);
  const [attempts, setAttempts] = useState<AssessmentAttempt[]>([]);
  const [competencyHistory, setCompetencyHistory] = useState<CompetencyHistoryRecord[]>([]);
  const [drives, setDrives] = useState<PlacementDrive[]>([]);
  const [applications, setApplications] = useState<DriveApplication[]>([]);
  const [interviews, setInterviews] = useState<InterviewRound[]>([]);
  const [offers, setOffers] = useState<PlacementOffer[]>([]);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [githubStatus, setGithubStatus] = useState<GitHubStatusResponse | null>(null);
  const [badgeCollection, setBadgeCollection] = useState<BadgeCollectionResponse | null>(null);
  const [badgeScope, setBadgeScope] = useState<"core" | "all">("core");
  const [skillGap, setSkillGap] = useState<SkillGapResult | null>(null);

  const [skillName, setSkillName] = useState("");
  const [skillCat, setSkillCat] = useState("Engineering");
  const [targetRole, setTargetRole] = useState("Backend Engineer");

  const [subUrl, setSubUrl] = useState("");
  const [subNotes, setSubNotes] = useState("");
  const [applyingDriveId, setApplyingDriveId] = useState<string | null>(null);

  const notify = useCallback((msg: string) => {
    setNotice(msg);
    setError(null);
    setTimeout(() => setNotice(null), 4000);
  }, []);

  const fail = useCallback((err: unknown) => {
    setError(err instanceof ApiClientError ? err.message : "Request failed.");
  }, []);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [
        dash,
        meProf,
        eduRows,
        evs,
        comps,
        assmts,
        assignRows,
        atts,
        compHist,
        drvs,
        apps,
        ivRows,
        offerRows,
        notifRows,
        ghStat,
        badgeRes,
      ] = await Promise.all([
        tenantService.getDashboard(instId),
        tenantService.getMyStudentProfile(instId).catch(() => null),
        tenantService.listEducation(instId).catch(() => []),
        tenantService.listEvidence(instId),
        tenantService.listCompetencies(instId),
        tenantService.listAssessments(instId),
        tenantService.listAssignments(instId).catch(() => []),
        tenantService.listAttempts(instId),
        tenantService.listCompetencyHistory(instId).catch(() => []),
        tenantService.listDrives(instId),
        tenantService.listApplications(instId),
        tenantService.listInterviews(instId).catch(() => []),
        tenantService.listOffers(instId).catch(() => []),
        tenantService.listNotifications(instId).catch(() => []),
        tenantService.getGitHubStatus(instId).catch(() => null),
        tenantService.getBadgeCollection(instId, { scope: "core" }).catch(() => null),
      ]);
      setOverview(dash);
      setProfile(meProf);
      setEducation(eduRows);
      setEvidence(evs);
      setCompetencies(comps);
      setAssessments(assmts);
      setAssignments(assignRows);
      setAttempts(atts);
      setCompetencyHistory(compHist);
      setDrives(drvs);
      setApplications(apps);
      setInterviews(ivRows);
      setOffers(offerRows);
      setNotifications(notifRows);
      setGithubStatus(ghStat);
      setBadgeCollection(badgeRes);
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Failed to load student workspace.");
    } finally {
      setLoading(false);
    }
  }, [instId]);

  const handleBadgeScopeChange = useCallback(
    async (nextScope: "core" | "all") => {
      setBadgeScope(nextScope);
      try {
        const res = await tenantService.getBadgeCollection(instId, { scope: nextScope });
        setBadgeCollection(res);
      } catch {
        // Ignore transient toggle fetch error
      }
    },
    [instId],
  );

  useEffect(() => {
    let active = true;
    Promise.resolve().then(() => {
      if (active) {
        void refresh();
      }
    });
    return () => {
      active = false;
    };
  }, [refresh]);

  const metrics = overview?.metrics ?? {};

  const skillsVerifiedCount = Number(metrics.skills_verified ?? 0);
  const skillsTotalCount = Number(metrics.skills_total ?? competencies.length);
  const verifiedReadinessRatio =
    skillsTotalCount > 0 ? Math.round((skillsVerifiedCount / skillsTotalCount) * 100) : 0;

  const evidenceStatusData: ChartDatum[] = evidence.length
    ? [
        {
          label: "Verified",
          value: evidence.filter((e) => e.verification_status === "verified").length,
          color: "green",
        },
        {
          label: "AI Analyzed",
          value: evidence.filter((e) => e.verification_status === "analyzed").length,
          color: "lavender",
        },
        {
          label: "Submitted",
          value: evidence.filter((e) => e.verification_status === "submitted").length,
          color: "yellow",
        },
        {
          label: "Flagged / Rejected",
          value: evidence.filter(
            (e) => e.verification_status === "flagged" || e.verification_status === "rejected",
          ).length,
          color: "coral",
        },
      ]
    : [];

  const topSkillsChart: ChartDatum[] = competencies.slice(0, 6).map((c) => ({
    label: c.skill_name,
    value: c.confidence_score,
    color: c.verification_state === "verified" ? "coral" : "lavender",
  }));

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-4 border-b border-[#e2dfd7] pb-5">
        <div>
          <Badge tone="lavender">STUDENT WORKSPACE</Badge>
          <h1 className="mt-2 text-2xl font-bold tracking-tight text-[#151313] sm:text-3xl">
            {membership.institution_name}
          </h1>
        </div>
        <Button variant="secondary" size="sm" onClick={() => void refresh()}>
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh Data
        </Button>
      </header>

      {error ? <InlineAlert tone="error" message={error} onDismiss={() => setError(null)} /> : null}
      {notice ? (
        <InlineAlert tone="success" message={notice} onDismiss={() => setNotice(null)} />
      ) : null}

      {loading ? <DashboardLoadingSkeleton /> : null}

      {activeTab === "overview" && !loading ? (
        <div className="space-y-6">
          {/* Editorial Career Readiness Summary */}
          <div className="grid gap-5 rounded-3xl border-2 border-[#151313] bg-[#f2eafe] p-5 sm:p-7 lg:grid-cols-12 shadow-[0_4px_0_#151313]">
            <div className="flex flex-col justify-between gap-4 lg:col-span-8">
              <div>
                <Badge tone="yellow">Career Readiness Snapshot</Badge>
                <h2 className="mt-2.5 text-xl font-bold text-[#151313] sm:text-2xl">
                  Build verifiable engineering proof before campus drives begin.
                </h2>
                <p className="mt-2 max-w-2xl text-sm text-[#4a4746]">
                  Every project repository, certificate, and assessment strengthens your
                  verified competency graph and signals readiness to T&amp;P officers.
                </p>
              </div>
              <div className="flex flex-wrap gap-2.5">
                <Button variant="primary" size="sm" onClick={() => setActiveTab("digital_id")}>
                  <Award className="h-4 w-4" />
                  Digital ID Card
                </Button>
                <Button variant="secondary" size="sm" onClick={() => setActiveTab("evidence")}>
                  <FolderKanban className="h-4 w-4" />
                  Submit Evidence
                </Button>
                <Button variant="ink" size="sm" onClick={() => setActiveTab("learning")}>
                  <Compass className="h-4 w-4" />
                  Explore Skill Gaps
                </Button>
              </div>
            </div>
            <div className="flex items-center justify-between gap-4 rounded-2xl border border-[#151313] bg-white p-4 lg:col-span-4">
              <ReadinessGauge
                score={verifiedReadinessRatio}
                label="Verified Skills"
                sublabel={`${skillsVerifiedCount} of ${skillsTotalCount} skills verified`}
              />
              <CareerGrowthIllustration className="hidden h-16 w-20 sm:block" />
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard
              label="Evidence Artifacts"
              value={String(metrics.evidence_total ?? evidence.length)}
              hint={`${metrics.evidence_verified ?? 0} verified by officer`}
              icon={<FolderKanban className="h-4 w-4 text-[#ff5734]" />}
            />
            <StatCard
              label="Verified Skills"
              value={`${skillsVerifiedCount} / ${skillsTotalCount}`}
              tone="yellow"
              icon={<Award className="h-4 w-4" />}
            />
            <StatCard
              label="Assessments Passed"
              value={`${metrics.assessment_passed ?? 0} / ${metrics.assessment_attempts ?? attempts.length}`}
              tone="lavender"
              icon={<ClipboardCheck className="h-4 w-4 text-[#5a3494]" />}
            />
            <StatCard
              label="Recruiter Consent"
              value={profile?.is_recruiter_visible ? "Enabled" : "Private"}
              hint={`${metrics.applications_approved ?? 0} approved applications`}
              icon={<ShieldCheck className="h-4 w-4 text-[#146c43]" />}
            />
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <Panel
              title="Evidence Pipeline Status"
              subtitle="Live verification stages across your non-archived submissions."
            >
              <HorizontalBarChart
                data={evidenceStatusData}
                emptyLabel="Submit your first evidence artifact to track verification progress."
              />
            </Panel>

            <Panel
              title="Top Competency Confidence"
              subtitle="Server-recorded verification confidence across your claimed skills."
            >
              <HorizontalBarChart
                data={topSkillsChart}
                maxOverride={100}
                unit="%"
                emptyLabel="Claim skills or link evidence artifacts to populate competency scores."
              />
            </Panel>
          </div>

          <ModuleStatusList items={overview?.module_statuses ?? []} />

          <Panel
            title="Verified Achievement Badges"
            subtitle="Earned badges are awarded strictly after officer evidence verification and practical assessment grading."
            action={
              <div className="flex flex-wrap items-center gap-2">
                <Badge tone="yellow">
                  {badgeCollection?.summary?.earned_count ?? badgeCollection?.earned?.length ?? 0} Earned
                </Badge>
                <Button
                  size="sm"
                  variant="primary"
                  onClick={() => setActiveTab("profile")}
                >
                  <Award className="h-4 w-4" />
                  View Full Badge Collection
                </Button>
              </div>
            }
          >
            {(badgeCollection?.earned?.length ?? 0) === 0 ? (
              <EmptyState
                title="No earned achievement badges yet"
                description="Complete assessments and verify skills with a T&P officer to unlock verified badges."
              />
            ) : (
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                {(badgeCollection?.earned ?? []).slice(0, 4).map((aw) => (
                  <div
                    key={aw.id}
                    className="flex items-center gap-3 rounded-2xl border border-[#151313] bg-[#f7f7f5] p-3"
                  >
                    <Image
                      src={aw.image_path}
                      alt={aw.badge_name}
                      width={56}
                      height={56}
                      unoptimized
                      className="h-14 w-14 shrink-0 object-contain"
                    />
                    <div className="min-w-0">
                      <p className="truncate text-sm font-bold text-[#151313]">{aw.badge_name}</p>
                      <p className="text-[11px] text-[#4a4746]">{aw.category}</p>
                      <p className="text-[11px] text-[#146c43]">
                        Verified · {new Date(aw.earned_at).toLocaleDateString()}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Panel>
        </div>
      ) : null}

      {activeTab === "profile" ? (
        <div className="space-y-6">
          <AchievementBadgesGallery
            instId={instId}
            role="student"
            collection={badgeCollection}
            scope={badgeScope}
            onScopeChange={handleBadgeScopeChange}
            onRefresh={refresh}
            onNotify={notify}
            onFail={fail}
          />
          <StudentOnboardingAndProfilePanel
            instId={instId}
            profile={profile}
            education={education}
            onProfileUpdated={setProfile}
            onRefresh={refresh}
            onNotify={notify}
            onFail={fail}
          />
        </div>
      ) : null}

      {activeTab === "digital_id" ? (
        <StudentDigitalIdWorkspace
          instId={instId}
          onNotify={notify}
          onFail={fail}
          onNavigateTab={setActiveTab}
        />
      ) : null}

      {activeTab === "evidence" ? (
        <EvidenceVaultWorkspace
          instId={instId}
          onParentRefresh={refresh}
          onNotify={notify}
          onFail={fail}
        />
      ) : null}

      {activeTab === "competencies" ? (
        <div className="space-y-6">
          <Panel
            title="Declare Skill Claim"
            subtitle="Record an engineering skill and substantiate it with linked Evidence Vault artifacts."
          >
            <form
              className="flex flex-wrap gap-3"
              onSubmit={async (e) => {
                e.preventDefault();
                try {
                  await tenantService.claimSkill(instId, {
                    skill_name: skillName,
                    category: skillCat,
                    claimed_level: "intermediate",
                  });
                  setSkillName("");
                  await refresh();
                  notify("Recorded skill claim.");
                } catch (err) {
                  fail(err);
                }
              }}
            >
              <Input
                required
                value={skillName}
                onChange={(e) => setSkillName(e.target.value)}
                placeholder="Skill (e.g. FastAPI)"
                className="flex-1 min-w-[200px]"
              />
              <Input
                value={skillCat}
                onChange={(e) => setSkillCat(e.target.value)}
                placeholder="Category"
                className="w-44"
              />
              <Button type="submit" variant="primary">
                Add Skill
              </Button>
            </form>
          </Panel>

          <Panel title="Skill Competency Matrix">
            {competencies.length ? (
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {competencies.map((c) => (
                  <div
                    key={c.id}
                    className="rounded-2xl border border-[#e2dfd7] bg-[#f7f7f5] p-4 space-y-3"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-base font-bold text-[#151313]">{c.skill_name}</span>
                      <StatusBadge
                        tone={
                          c.verification_state === "verified"
                            ? "success"
                            : c.verification_state === "ai_inferred"
                              ? "info"
                              : "neutral"
                        }
                      >
                        {c.verification_state}
                      </StatusBadge>
                    </div>
                    <StatProgressBar
                      value={c.confidence_score}
                      tone={c.verification_state === "verified" ? "green" : "lavender"}
                    />
                    <p className="font-mono text-xs text-[#4a4746]">
                      Claimed: {c.claimed_level} · AI: {c.ai_inferred_level || "n/a"} · Verified:{" "}
                      {c.verified_level || "pending"}
                    </p>
                    <p className="tt-tabular font-mono text-xs text-[#6e6a68]">
                      Confidence: {c.confidence_score}% · {c.evidence_count} artifact(s)
                    </p>
                  </div>
                ))}
              </div>
            ) : (
              <EmptyState
                title="No competencies declared yet"
                description="Declare a technical skill above or tag claimed skills on your Evidence Vault submissions."
              />
            )}
          </Panel>
        </div>
      ) : null}

      {activeTab === "learning" ? (
        <Panel
          title="Advisory Skill-Gap & Learning Path"
          subtitle="Evaluates current competencies against target engineering requirements."
        >
          <div className="flex flex-wrap gap-3">
            <Input
              value={targetRole}
              onChange={(e) => setTargetRole(e.target.value)}
              placeholder="Target role (e.g. Backend Engineer)"
              className="flex-1 min-w-[220px]"
            />
            <Button
              variant="primary"
              onClick={async () => {
                try {
                  const res = await tenantService.runSkillGap(instId, {
                    target_role: targetRole,
                  });
                  setSkillGap(res);
                } catch (err) {
                  fail(err);
                }
              }}
            >
              Analyze Gaps
            </Button>
          </div>

          {skillGap ? (
            <div className="mt-6 space-y-5 rounded-2xl border-2 border-[#151313] bg-[#f7f7f5] p-5">
              <div className="flex flex-wrap items-center justify-between gap-4">
                <ReadinessGauge
                  score={skillGap.readiness_score}
                  label={skillGap.target_role}
                  sublabel={`Mode: ${skillGap.inference_mode ?? "deterministic_dev_adapter"}`}
                />
                <Badge tone="accent">Readiness: {skillGap.readiness_score}%</Badge>
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                <div className="rounded-xl border border-[#8dd9b0] bg-[#dcf7e8] p-3.5 text-xs">
                  <p className="font-semibold text-[#146c43]">Matched Verified Skills</p>
                  <p className="mt-1 font-medium text-[#151313]">
                    {skillGap.matched_skills.join(", ") || "None"}
                  </p>
                </div>
                <div className="rounded-xl border border-[#ffb19e] bg-[#ffe8e2] p-3.5 text-xs">
                  <p className="font-semibold text-[#a6290e]">Missing Verification</p>
                  <p className="mt-1 font-medium text-[#151313]">
                    {skillGap.missing_skills.join(", ") || "None"}
                  </p>
                </div>
              </div>

              {skillGap.gap_details?.length ? (
                <div className="space-y-3">
                  {skillGap.gap_details.map((g) => (
                    <div
                      key={g.skill}
                      className="space-y-1.5 rounded-xl border border-[#e2dfd7] bg-white p-4 text-xs"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <p className="text-sm font-bold text-[#151313]">{g.skill}</p>
                        <Badge tone="yellow">{g.priority}</Badge>
                      </div>
                      <p className="text-[#a61d14]">What is missing: {g.what_is_missing}</p>
                      <p className="text-[#4a4746]">Why it matters: {g.why_it_matters}</p>
                      <p className="font-medium text-[#151313]">What to do: {g.what_to_do}</p>
                      <p className="text-[#146c43]">Proving evidence: {g.demonstrating_evidence}</p>
                    </div>
                  ))}
                </div>
              ) : null}

              <div className="space-y-2">
                {skillGap.learning_path.map((step) => (
                  <div
                    key={step.skill}
                    className="rounded-xl border border-[#be94f5] bg-[#f2eafe] px-4 py-3 text-xs"
                  >
                    <span className="font-bold text-[#151313]">{step.skill}: </span>
                    <span className="text-[#4a4746]">{step.milestone}</span>
                  </div>
                ))}
              </div>
            </div>
          ) : null}
        </Panel>
      ) : null}

      {activeTab === "assessments" ? (
        <div className="space-y-6">
          <StudentAssessmentHub
            instId={instId}
            competencies={competencies}
            assignments={assignments}
            attempts={attempts}
            history={competencyHistory}
            githubStatus={githubStatus}
            onRefresh={refresh}
            onNotify={notify}
            onFail={fail}
          />
          <Panel
            title="Available Practical Assessments"
            subtitle="Complete hands-on evaluation prompts to strengthen verified skills."
          >
            <div className="space-y-4">
              {assessments.map((a) => (
                <div
                  key={a.id}
                  className="rounded-2xl border border-[#e2dfd7] bg-[#f7f7f5] p-4 sm:p-5"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p className="text-base font-semibold text-[#151313]">{a.title}</p>
                    <StatusBadge tone="lavender">{a.target_skill}</StatusBadge>
                  </div>
                  <p className="mt-2 text-sm text-[#4a4746]">{a.prompt_spec}</p>
                  <div className="mt-4 grid gap-2.5 sm:grid-cols-2">
                    <Input
                      value={subUrl}
                      onChange={(e) => setSubUrl(e.target.value)}
                      placeholder="Solution repository URL"
                    />
                    <Input
                      value={subNotes}
                      onChange={(e) => setSubNotes(e.target.value)}
                      placeholder="Implementation notes"
                    />
                  </div>
                  <Button
                    variant="primary"
                    size="sm"
                    className="mt-3"
                    onClick={async () => {
                      try {
                        await tenantService.submitAttempt(instId, {
                          assessment_id: a.id,
                          submission_url: subUrl,
                          submission_notes: subNotes || "Submitted via student dashboard",
                        });
                        setSubUrl("");
                        setSubNotes("");
                        await refresh();
                        notify(`Submitted attempt for ${a.title}.`);
                      } catch (err) {
                        fail(err);
                      }
                    }}
                  >
                    Submit Solution
                  </Button>
                </div>
              ))}
              {!assessments.length ? (
                <EmptyState
                  title="No active assessments published"
                  description="Your T&P Officer has not assigned practical assessments to this institution yet."
                />
              ) : null}
            </div>
          </Panel>

          <Panel title="My Assessment Attempts">
            {attempts.length ? (
              <div className="space-y-2.5">
                {attempts.map((att) => (
                  <div
                    key={att.id}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#e2dfd7] bg-[#f7f7f5] px-4 py-3 text-xs"
                  >
                    <span className="font-semibold text-[#151313]">{att.assessment_title}</span>
                    <span className="tt-tabular font-mono text-[#4a4746]">
                      Score: {att.score}/100
                    </span>
                    <StatusBadge tone={att.status === "passed" ? "success" : "neutral"}>
                      {att.status}
                    </StatusBadge>
                  </div>
                ))}
              </div>
            ) : (
              <EmptyState
                title="No attempts recorded yet"
                description="Submit a solution to an open assessment above to track evaluator scores."
              />
            )}
          </Panel>
        </div>
      ) : null}

      {activeTab === "opportunities" ? (
        <div className="space-y-6">
          <Panel title="Open Placement Drives">
            {drives.length ? (
              <div className="grid gap-4 md:grid-cols-2">
                {drives.map((d) => (
                  <div
                    key={d.id}
                    className="rounded-2xl border border-[#e2dfd7] bg-[#f7f7f5] p-5"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <p className="flex items-center gap-2 text-base font-bold text-[#151313]">
                          <Briefcase className="h-4 w-4 text-[#ff5734]" />
                          {d.company_name} — {d.role_title}
                        </p>
                        <p className="tt-tabular mt-1 font-mono text-xs text-[#6e6a68]">
                          Min CGPA {d.min_cgpa} · {d.package_lpa} · {d.location}
                        </p>
                      </div>
                      <StatusBadge tone={d.status === "open" ? "success" : "neutral"}>
                        {d.status}
                      </StatusBadge>
                    </div>
                    <p className="mt-3 text-xs font-medium text-[#4a4746]">
                      Required Skills: {d.required_skills.join(", ")}
                    </p>
                    {(() => {
                      const existingApp = applications.find((a) => a.drive === d.id);
                      if (existingApp) {
                        return (
                          <div className="mt-4 flex items-center gap-2">
                            <StatusBadge
                              tone={
                                existingApp.human_decision === "approved"
                                  ? "success"
                                  : existingApp.human_decision === "rejected"
                                    ? "danger"
                                    : "lavender"
                              }
                            >
                              Applied · {existingApp.human_decision}
                            </StatusBadge>
                          </div>
                        );
                      }
                      const profileInactive = Boolean(profile && profile.status !== "active");
                      const cgpaBelowMin = Boolean(
                        profile && Number(profile.cgpa) < Number(d.min_cgpa),
                      );
                      const blockedReason = profileInactive
                        ? `Profile status is '${profile?.status}' (active required).`
                        : cgpaBelowMin
                          ? `Requires minimum CGPA ${d.min_cgpa} (your CGPA: ${profile?.cgpa}).`
                          : null;
                      if (d.status !== "open") {
                        return (
                          <p className="mt-4 text-xs font-medium text-[#6e6a68]">
                            Applications closed for this drive.
                          </p>
                        );
                      }
                      return (
                        <div className="mt-4 space-y-1.5">
                          <Button
                            variant="primary"
                            size="sm"
                            disabled={Boolean(blockedReason) || applyingDriveId === d.id}
                            title={blockedReason ?? undefined}
                            onClick={async () => {
                              setApplyingDriveId(d.id);
                              try {
                                await tenantService.applyToDrive(instId, d.id);
                                await refresh();
                                notify(`Applied to ${d.company_name}.`);
                              } catch (err) {
                                fail(err);
                              } finally {
                                setApplyingDriveId(null);
                              }
                            }}
                          >
                            {applyingDriveId === d.id ? "Applying..." : "Apply to Drive"}
                          </Button>
                          {blockedReason ? (
                            <p className="text-xs font-medium text-[#a61d14]">{blockedReason}</p>
                          ) : null}
                        </div>
                      );
                    })()}
                  </div>
                ))}
              </div>
            ) : (
              <EmptyState
                title="No placement drives listed"
                description="Campus placement opportunities published by recruiters or T&P officers will appear here."
              />
            )}
          </Panel>

          <Panel title="My Placement Tracker">
            {applications.length ? (
              <div className="space-y-3">
                {applications.map((app) => (
                  <div
                    key={app.id}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#e2dfd7] bg-[#f7f7f5] px-4 py-3 text-xs"
                  >
                    <div>
                      <p className="text-sm font-semibold text-[#151313]">{app.drive_title}</p>
                      {app.decision_reason ? (
                        <p className="mt-0.5 text-[#4a4746]">{app.decision_reason}</p>
                      ) : null}
                    </div>
                    <div className="flex items-center gap-2">
                      <Badge tone="lavender">Advisory: {app.ai_advisory_score}%</Badge>
                      <StatusBadge
                        tone={
                          app.human_decision === "approved"
                            ? "success"
                            : app.human_decision === "rejected"
                              ? "danger"
                              : "warning"
                        }
                      >
                        {app.human_decision === "approved" ? (
                          <CheckCircle2 className="h-3 w-3" />
                        ) : null}
                        {app.human_decision}
                      </StatusBadge>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <EmptyState
                title="No placement applications yet"
                description="Apply to an open campus placement drive above to track advisory match scores and T&P decisions."
              />
            )}
          </Panel>

          <InterviewAndOfferPanel
            instId={instId}
            role="student"
            applications={applications}
            interviews={interviews}
            offers={offers}
            onRefresh={refresh}
            onNotify={notify}
            onFail={fail}
          />
        </div>
      ) : null}

      {activeTab === "notifications" ? (
        <NotificationsPanel
          instId={instId}
          notifications={notifications}
          onRefresh={refresh}
          onFail={fail}
        />
      ) : null}

      {activeTab === "settings" ? (
        <SecuritySettingsPanel onNotify={notify} onFail={fail} />
      ) : null}
    </div>
  );
}
