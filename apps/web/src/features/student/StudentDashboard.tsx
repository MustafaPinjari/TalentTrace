"use client";

import { useCallback, useEffect, useState } from "react";

import type { DashboardRenderContext } from "@/components/layout/DashboardShell";
import {
  ModuleStatusList,
  Panel,
  StatCard,
  StatusBadge,
  UnimplementedCapabilityNotice,
} from "@/components/shared/DashboardWidgets";
import { ApiClientError } from "@/lib/api-client";
import { tenantService } from "@/services/talenttrace";
import type {
  AssessmentAttempt,
  DashboardOverviewResponse,
  DriveApplication,
  EducationRecord,
  EvidenceArtifact,
  PlacementDrive,
  PracticalAssessment,
  SkillCompetency,
  SkillGapResult,
  StudentProfile,
} from "@/types/domain";

export function StudentDashboard({
  membership,
  activeTab,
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
  const [attempts, setAttempts] = useState<AssessmentAttempt[]>([]);
  const [drives, setDrives] = useState<PlacementDrive[]>([]);
  const [applications, setApplications] = useState<DriveApplication[]>([]);
  const [skillGap, setSkillGap] = useState<SkillGapResult | null>(null);

  // Form states
  const [github, setGithub] = useState("");
  const [portfolio, setPortfolio] = useState("");
  const [bio, setBio] = useState("");

  const [evKind, setEvKind] = useState<EvidenceArtifact["kind"]>("repository");
  const [evTitle, setEvTitle] = useState("");
  const [evUrl, setEvUrl] = useState("");
  const [evSummary, setEvSummary] = useState("");
  const [evSkills, setEvSkills] = useState("Python, Django");

  const [skillName, setSkillName] = useState("");
  const [skillCat, setSkillCat] = useState("Engineering");
  const [targetRole, setTargetRole] = useState("Backend Engineer");

  const [subUrl, setSubUrl] = useState("");
  const [subNotes, setSubNotes] = useState("");

  const notify = (msg: string) => {
    setNotice(msg);
    setError(null);
    setTimeout(() => setNotice(null), 4000);
  };

  const fail = (err: unknown) => {
    setError(err instanceof ApiClientError ? err.message : "Request failed.");
  };

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [dash, meProf, eduRows, evs, comps, assmts, atts, drvs, apps] = await Promise.all([
        tenantService.getDashboard(instId),
        tenantService.getMyStudentProfile(instId).catch(() => null),
        tenantService.listEducation(instId).catch(() => []),
        tenantService.listEvidence(instId),
        tenantService.listCompetencies(instId),
        tenantService.listAssessments(instId),
        tenantService.listAttempts(instId),
        tenantService.listDrives(instId),
        tenantService.listApplications(instId),
      ]);
      setOverview(dash);
      setProfile(meProf);
      setEducation(eduRows);
      if (meProf) {
        setGithub(meProf.github_username);
        setPortfolio(meProf.portfolio_url);
        setBio(meProf.bio);
      }
      setEvidence(evs);
      setCompetencies(comps);
      setAssessments(assmts);
      setAttempts(atts);
      setDrives(drvs);
      setApplications(apps);
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Failed to load student workspace.");
    } finally {
      setLoading(false);
    }
  }, [instId]);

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

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-4 border-b border-[rgba(238,240,245,0.08)] pb-4">
        <div>
          <p className="font-mono text-xs text-[#fb923c]">STUDENT WORKSPACE</p>
          <h1 className="mt-1 text-xl font-semibold text-[#eef0f5]">
            {membership.institution_name}
          </h1>
        </div>
        <button
          type="button"
          onClick={() => void refresh()}
          className="h-8 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#11141c] px-3 text-xs text-[#eef0f5] hover:bg-[#1a1e28]"
        >
          Refresh Data
        </button>
      </header>

      {error ? (
        <div className="rounded-lg border border-[rgba(248,113,113,0.3)] bg-[rgba(229,72,77,0.1)] px-4 py-2.5 text-sm text-[#fca5a5]">
          {error}
        </div>
      ) : null}
      {notice ? (
        <div className="rounded-lg border border-[rgba(34,197,94,0.3)] bg-[rgba(34,197,94,0.1)] px-4 py-2.5 text-sm text-[#4ade80]">
          {notice}
        </div>
      ) : null}

      {loading ? (
        <p className="text-sm text-[#7a8296]">Loading student dossier metrics...</p>
      ) : null}

      {activeTab === "overview" && !loading ? (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard
              label="Evidence Artifacts"
              value={String(metrics.evidence_total ?? evidence.length)}
              hint={`${metrics.evidence_verified ?? 0} verified by officer`}
            />
            <StatCard
              label="Verified Skills"
              value={`${metrics.skills_verified ?? 0} / ${metrics.skills_total ?? competencies.length}`}
              accent
            />
            <StatCard
              label="Assessments Passed"
              value={`${metrics.assessment_passed ?? 0} / ${metrics.assessment_attempts ?? attempts.length}`}
            />
            <StatCard
              label="Recruiter Consent"
              value={profile?.is_recruiter_visible ? "Enabled" : "Private"}
              hint={`${metrics.applications_approved ?? 0} approved applications`}
            />
          </div>

          <ModuleStatusList items={overview?.module_statuses ?? []} />
        </div>
      ) : null}

      {activeTab === "profile" ? (
        <div className="grid gap-6 lg:grid-cols-2">
          <Panel
            title="Academic & Institutional Identity"
            subtitle="Enrollment, department, and CGPA are institution-verified read-only fields."
          >
            {profile ? (
              <dl className="grid gap-3 text-sm sm:grid-cols-2">
                <div>
                  <dt className="text-xs text-[#7a8296]">Enrollment Number</dt>
                  <dd className="mt-0.5 font-mono text-[#eef0f5]">{profile.enrollment_number}</dd>
                </div>
                <div>
                  <dt className="text-xs text-[#7a8296]">Department</dt>
                  <dd className="mt-0.5 text-[#eef0f5]">{profile.department}</dd>
                </div>
                <div>
                  <dt className="text-xs text-[#7a8296]">Graduation Year</dt>
                  <dd className="mt-0.5 font-mono text-[#eef0f5]">{profile.graduation_year}</dd>
                </div>
                <div>
                  <dt className="text-xs text-[#7a8296]">Verified CGPA</dt>
                  <dd className="mt-0.5 font-mono text-[#fb923c]">{profile.cgpa}</dd>
                </div>
              </dl>
            ) : (
              <p className="text-sm text-[#7a8296]">No student dossier record initialized for this tenant.</p>
            )}
            <div className="mt-5 border-t border-[rgba(238,240,245,0.08)] pt-4">
              <p className="text-xs font-medium text-[#eef0f5]">Education History</p>
              {education.length ? (
                <div className="mt-2 space-y-2">
                  {education.map((ed) => (
                    <div
                      key={ed.id}
                      className="flex items-center justify-between gap-2 rounded border border-[rgba(238,240,245,0.08)] bg-[#0b0d14] px-3 py-2 text-xs"
                    >
                      <div>
                        <p className="font-medium text-[#eef0f5]">{ed.degree}</p>
                        <p className="text-[#7a8296]">
                          {ed.institution_name} · {ed.start_year}–{ed.end_year ?? "Present"}
                        </p>
                      </div>
                      <StatusBadge tone={ed.is_verified_by_institution ? "success" : "neutral"}>
                        {ed.is_verified_by_institution ? "Verified" : "Self-Reported"}
                      </StatusBadge>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="mt-1 text-xs text-[#7a8296]">
                  No supplementary education records submitted yet.
                </p>
              )}
            </div>
          </Panel>

          <Panel
            title="Portfolio & Recruiter Visibility Consent"
            subtitle="Control whether consented recruiters in this institution may inspect your verified dossier."
          >
            {profile ? (
              <div className="space-y-3">
                <input
                  value={github}
                  onChange={(e) => setGithub(e.target.value)}
                  placeholder="GitHub username"
                  className="h-9 w-full rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#0b0d14] px-3 text-sm"
                />
                <input
                  value={portfolio}
                  onChange={(e) => setPortfolio(e.target.value)}
                  placeholder="Portfolio URL"
                  className="h-9 w-full rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#0b0d14] px-3 text-sm"
                />
                <textarea
                  rows={3}
                  value={bio}
                  onChange={(e) => setBio(e.target.value)}
                  placeholder="Engineering bio"
                  className="w-full rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#0b0d14] p-3 text-sm"
                />
                <div className="flex flex-wrap gap-3">
                  <button
                    type="button"
                    onClick={async () => {
                      try {
                        const updated = await tenantService.updateMyStudentProfile(instId, {
                          github_username: github,
                          portfolio_url: portfolio,
                          bio,
                        });
                        setProfile(updated);
                        notify("Updated student portfolio links.");
                      } catch (err) {
                        fail(err);
                      }
                    }}
                    className="h-9 rounded-lg bg-[#f97316] px-4 text-sm font-medium text-[#0b0d14]"
                  >
                    Save Portfolio
                  </button>
                  <button
                    type="button"
                    onClick={async () => {
                      try {
                        const updated = await tenantService.updateMyStudentProfile(instId, {
                          is_recruiter_visible: !profile.is_recruiter_visible,
                        });
                        setProfile(updated);
                        notify(
                          updated.is_recruiter_visible
                            ? "Recruiter consent enabled."
                            : "Dossier set to private.",
                        );
                      } catch (err) {
                        fail(err);
                      }
                    }}
                    className="h-9 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#1a1e28] px-4 text-sm text-[#eef0f5]"
                  >
                    Consent: {profile.is_recruiter_visible ? "Visible to Recruiters" : "Private"} (Toggle)
                  </button>
                </div>
              </div>
            ) : null}
          </Panel>
        </div>
      ) : null}

      {activeTab === "evidence" ? (
        <div className="space-y-6">
          <Panel
            title="Submit Evidence Artifact"
            subtitle="Each submission computes a SHA-256 fingerprint and links claimed skills for officer review."
          >
            <form
              className="grid gap-3 sm:grid-cols-2"
              onSubmit={async (e) => {
                e.preventDefault();
                try {
                  await tenantService.submitEvidence(instId, {
                    kind: evKind,
                    title: evTitle,
                    source_url: evUrl,
                    summary: evSummary,
                    claimed_skills: evSkills.split(",").map((s) => s.trim()).filter(Boolean),
                  });
                  setEvTitle("");
                  setEvUrl("");
                  setEvSummary("");
                  await refresh();
                  notify("Submitted evidence artifact.");
                } catch (err) {
                  fail(err);
                }
              }}
            >
              <select
                value={evKind}
                onChange={(e) => setEvKind(e.target.value as EvidenceArtifact["kind"])}
                className="h-9 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#0b0d14] px-3 text-sm"
              >
                <option value="repository">Code Repository</option>
                <option value="project">Academic / Capstone Project</option>
                <option value="certificate">Verified Certificate</option>
                <option value="internship">Internship Record</option>
              </select>
              <input
                required
                value={evTitle}
                onChange={(e) => setEvTitle(e.target.value)}
                placeholder="Artifact title"
                className="h-9 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#0b0d14] px-3 text-sm"
              />
              <input
                value={evUrl}
                onChange={(e) => setEvUrl(e.target.value)}
                placeholder="https://github.com/..."
                className="h-9 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#0b0d14] px-3 text-sm"
              />
              <input
                value={evSkills}
                onChange={(e) => setEvSkills(e.target.value)}
                placeholder="Claimed skills (comma-separated)"
                className="h-9 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#0b0d14] px-3 text-sm"
              />
              <textarea
                required
                rows={2}
                value={evSummary}
                onChange={(e) => setEvSummary(e.target.value)}
                placeholder="Technical implementation summary and verification notes"
                className="sm:col-span-2 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#0b0d14] p-3 text-sm"
              />
              <button
                type="submit"
                className="h-9 w-fit rounded-lg bg-[#f97316] px-4 text-sm font-medium text-[#0b0d14]"
              >
                Submit Evidence
              </button>
            </form>
          </Panel>

          <Panel title="My Evidence Vault">
            <div className="space-y-3">
              {evidence.map((ev) => (
                <div
                  key={ev.id}
                  className="rounded-lg border border-[rgba(238,240,245,0.08)] bg-[#0b0d14] p-4"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <p className="text-sm font-medium text-[#eef0f5]">{ev.title}</p>
                      <p className="font-mono text-xs text-[#7a8296]">
                        {ev.kind} · sha256:{ev.sha256_fingerprint.slice(0, 14)}...
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <StatusBadge
                        tone={
                          ev.verification_status === "verified"
                            ? "success"
                            : ev.verification_status === "flagged"
                              ? "danger"
                              : "accent"
                        }
                      >
                        {ev.verification_status}
                      </StatusBadge>
                      <button
                        type="button"
                        onClick={async () => {
                          try {
                            await tenantService.analyzeEvidence(instId, ev.id);
                            await refresh();
                            notify("Advisory AI analysis completed.");
                          } catch (err) {
                            fail(err);
                          }
                        }}
                        className="h-7 rounded border border-[rgba(238,240,245,0.12)] bg-[#11141c] px-2.5 text-xs text-[#eef0f5]"
                      >
                        Run Advisory Scan
                      </button>
                    </div>
                  </div>
                  <p className="mt-2 text-xs text-[#a3a9b8]">{ev.summary}</p>
                  {ev.rejection_reason ? (
                    <p className="mt-2 rounded bg-[rgba(229,72,77,0.12)] px-2.5 py-1.5 text-xs text-[#fca5a5]">
                      Officer Note / Rejection Reason: {ev.rejection_reason}
                    </p>
                  ) : null}
                </div>
              ))}
              {!evidence.length ? (
                <p className="text-sm text-[#7a8296]">No evidence artifacts submitted yet.</p>
              ) : null}
            </div>
          </Panel>
        </div>
      ) : null}

      {activeTab === "competencies" ? (
        <div className="space-y-6">
          <Panel title="Declare Skill Claim">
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
              <input
                required
                value={skillName}
                onChange={(e) => setSkillName(e.target.value)}
                placeholder="Skill (e.g. FastAPI)"
                className="h-9 flex-1 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#0b0d14] px-3 text-sm"
              />
              <input
                value={skillCat}
                onChange={(e) => setSkillCat(e.target.value)}
                placeholder="Category"
                className="h-9 w-40 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#0b0d14] px-3 text-sm"
              />
              <button
                type="submit"
                className="h-9 rounded-lg bg-[#f97316] px-4 text-sm font-medium text-[#0b0d14]"
              >
                Add Skill
              </button>
            </form>
          </Panel>

          <Panel title="Skill Competency Matrix">
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {competencies.map((c) => (
                <div
                  key={c.id}
                  className="rounded-lg border border-[rgba(238,240,245,0.08)] bg-[#0b0d14] p-4"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-medium text-[#eef0f5]">{c.skill_name}</span>
                    <StatusBadge
                      tone={
                        c.verification_state === "verified"
                          ? "success"
                          : c.verification_state === "ai_inferred"
                            ? "accent"
                            : "neutral"
                      }
                    >
                      {c.verification_state}
                    </StatusBadge>
                  </div>
                  <p className="mt-2 font-mono text-xs text-[#a3a9b8]">
                    Claimed: {c.claimed_level} · AI: {c.ai_inferred_level || "n/a"} · Verified:{" "}
                    {c.verified_level || "pending"}
                  </p>
                  <p className="mt-1 font-mono text-xs text-[#7a8296]">
                    Confidence: {c.confidence_score}% · {c.evidence_count} artifact(s)
                  </p>
                </div>
              ))}
            </div>
          </Panel>
        </div>
      ) : null}

      {activeTab === "learning" ? (
        <Panel
          title="Advisory Skill-Gap & Learning Path"
          subtitle="Evaluates current competencies against target engineering requirements."
        >
          <div className="flex flex-wrap gap-3">
            <input
              value={targetRole}
              onChange={(e) => setTargetRole(e.target.value)}
              placeholder="Target role (e.g. Backend Engineer)"
              className="h-9 flex-1 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#0b0d14] px-3 text-sm"
            />
            <button
              type="button"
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
              className="h-9 rounded-lg bg-[#f97316] px-4 text-sm font-medium text-[#0b0d14]"
            >
              Analyze Gaps
            </button>
          </div>

          {skillGap ? (
            <div className="mt-5 space-y-4 rounded-lg border border-[rgba(238,240,245,0.08)] bg-[#0b0d14] p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="text-sm font-medium text-[#eef0f5]">{skillGap.target_role}</p>
                <div className="flex flex-wrap items-center gap-2">
                  <StatusBadge tone="neutral">
                    {skillGap.inference_mode ?? "deterministic_dev_adapter"}
                  </StatusBadge>
                  <StatusBadge tone="accent">Readiness: {skillGap.readiness_score}%</StatusBadge>
                </div>
              </div>
              <p className="text-xs text-[#4ade80]">
                Matched Verified Skills: {skillGap.matched_skills.join(", ") || "None"}
              </p>
              <p className="text-xs text-[#fb923c]">
                Missing Verification: {skillGap.missing_skills.join(", ") || "None"}
              </p>
              {skillGap.gap_details?.length ? (
                <div className="space-y-2">
                  {skillGap.gap_details.map((g) => (
                    <div
                      key={g.skill}
                      className="rounded border border-[rgba(238,240,245,0.08)] bg-[#11141c] p-3 text-xs space-y-1"
                    >
                      <p className="font-medium text-[#eef0f5]">
                        {g.skill} ({g.priority})
                      </p>
                      <p className="text-[#fca5a5]">What is missing: {g.what_is_missing}</p>
                      <p className="text-[#a3a9b8]">Why it matters: {g.why_it_matters}</p>
                      <p className="text-[#eef0f5]">What to do: {g.what_to_do}</p>
                      <p className="text-[#4ade80]">Proving evidence: {g.demonstrating_evidence}</p>
                    </div>
                  ))}
                </div>
              ) : null}
              <div className="space-y-2">
                {skillGap.learning_path.map((step) => (
                  <div
                    key={step.skill}
                    className="rounded border border-[rgba(238,240,245,0.06)] bg-[#11141c] p-3 text-xs"
                  >
                    <span className="font-medium text-[#eef0f5]">{step.skill}: </span>
                    <span className="text-[#a3a9b8]">{step.milestone}</span>
                  </div>
                ))}
              </div>
            </div>
          ) : null}
        </Panel>
      ) : null}

      {activeTab === "assessments" ? (
        <div className="space-y-6">
          <Panel title="Available Practical Assessments">
            <div className="space-y-4">
              {assessments.map((a) => (
                <div
                  key={a.id}
                  className="rounded-lg border border-[rgba(238,240,245,0.08)] bg-[#0b0d14] p-4"
                >
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-sm font-medium text-[#eef0f5]">{a.title}</p>
                    <StatusBadge tone="accent">{a.target_skill}</StatusBadge>
                  </div>
                  <p className="mt-2 text-xs text-[#a3a9b8]">{a.prompt_spec}</p>
                  <div className="mt-3 grid gap-2 sm:grid-cols-2">
                    <input
                      value={subUrl}
                      onChange={(e) => setSubUrl(e.target.value)}
                      placeholder="Solution repository URL"
                      className="h-8 rounded border border-[rgba(238,240,245,0.12)] bg-[#11141c] px-2.5 text-xs"
                    />
                    <input
                      value={subNotes}
                      onChange={(e) => setSubNotes(e.target.value)}
                      placeholder="Implementation notes"
                      className="h-8 rounded border border-[rgba(238,240,245,0.12)] bg-[#11141c] px-2.5 text-xs"
                    />
                  </div>
                  <button
                    type="button"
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
                    className="mt-3 h-8 rounded bg-[#f97316] px-3 text-xs font-medium text-[#0b0d14]"
                  >
                    Submit Solution
                  </button>
                </div>
              ))}
            </div>
          </Panel>

          <Panel title="My Assessment Attempts">
            <div className="space-y-2">
              {attempts.map((att) => (
                <div
                  key={att.id}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[rgba(238,240,245,0.08)] bg-[#0b0d14] px-4 py-3 text-xs"
                >
                  <span className="font-medium text-[#eef0f5]">{att.assessment_title}</span>
                  <span className="font-mono text-[#a3a9b8]">Score: {att.score}/100</span>
                  <StatusBadge tone={att.status === "passed" ? "success" : "neutral"}>
                    {att.status}
                  </StatusBadge>
                </div>
              ))}
            </div>
          </Panel>
        </div>
      ) : null}

      {activeTab === "opportunities" ? (
        <div className="space-y-6">
          <Panel title="Open Placement Drives">
            <div className="grid gap-4 md:grid-cols-2">
              {drives.map((d) => (
                <div
                  key={d.id}
                  className="rounded-lg border border-[rgba(238,240,245,0.08)] bg-[#0b0d14] p-4"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <p className="text-sm font-medium text-[#eef0f5]">
                        {d.company_name} — {d.role_title}
                      </p>
                      <p className="font-mono text-xs text-[#7a8296]">
                        Min CGPA {d.min_cgpa} · {d.package_lpa}
                      </p>
                    </div>
                    <StatusBadge tone={d.status === "open" ? "success" : "neutral"}>
                      {d.status}
                    </StatusBadge>
                  </div>
                  <p className="mt-2 text-xs text-[#a3a9b8]">
                    Skills: {d.required_skills.join(", ")}
                  </p>
                  {d.status === "open" ? (
                    <button
                      type="button"
                      onClick={async () => {
                        try {
                          await tenantService.applyToDrive(instId, d.id);
                          await refresh();
                          notify(`Applied to ${d.company_name}.`);
                        } catch (err) {
                          fail(err);
                        }
                      }}
                      className="mt-3 h-8 rounded bg-[#f97316] px-3 text-xs font-medium text-[#0b0d14]"
                    >
                      Apply to Drive
                    </button>
                  ) : null}
                </div>
              ))}
            </div>
          </Panel>

          <Panel title="My Placement Tracker">
            <div className="space-y-2">
              {applications.map((app) => (
                <div
                  key={app.id}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[rgba(238,240,245,0.08)] bg-[#0b0d14] px-4 py-3 text-xs"
                >
                  <span className="font-medium text-[#eef0f5]">{app.drive_title}</span>
                  <span className="font-mono text-[#a3a9b8]">
                    Advisory: {app.ai_advisory_score}%
                  </span>
                  <StatusBadge
                    tone={
                      app.human_decision === "approved"
                        ? "success"
                        : app.human_decision === "rejected"
                          ? "danger"
                          : "accent"
                    }
                  >
                    {app.human_decision}
                  </StatusBadge>
                </div>
              ))}
            </div>
          </Panel>
        </div>
      ) : null}

      {activeTab === "notifications" ? (
        <UnimplementedCapabilityNotice
          title="Student Notifications Feed"
          status="PLANNED"
          description="Real-time verification alerts, placement drive invitations, and interview notifications are scheduled to run over RabbitMQ domain events."
          dependencies={[
            "RabbitMQ outbox consumer workers",
            "Notification preference model per InstitutionMembership",
          ]}
        />
      ) : null}

      {activeTab === "settings" ? (
        <UnimplementedCapabilityNotice
          title="Account Security Settings"
          status="PLANNED"
          description="Multi-factor authentication (TOTP/WebAuthn), active session revocation, and institutional SSO linking are planned hardening controls."
          dependencies={[
            "Session revocation inventory endpoint",
            "MFA enrollment & OIDC/SAML identity provider adapters",
          ]}
        />
      ) : null}
    </div>
  );
}
