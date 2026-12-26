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
  DashboardOverviewResponse,
  DriveApplication,
  EvidenceArtifact,
  PlacementDrive,
  SkillCompetency,
  StudentProfile,
} from "@/types/domain";

export function RecruiterDashboard({
  user,
  membership,
  activeTab,
}: DashboardRenderContext) {
  const instId = membership.institution_id;

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [overview, setOverview] = useState<DashboardOverviewResponse | null>(null);
  const [students, setStudents] = useState<StudentProfile[]>([]);
  const [evidence, setEvidence] = useState<EvidenceArtifact[]>([]);
  const [competencies, setCompetencies] = useState<SkillCompetency[]>([]);
  const [drives, setDrives] = useState<PlacementDrive[]>([]);
  const [applications, setApplications] = useState<DriveApplication[]>([]);

  const [companyName, setCompanyName] = useState("");
  const [roleTitle, setRoleTitle] = useState("");
  const [requiredSkills, setRequiredSkills] = useState("Python, Django");
  const [minCgpa, setMinCgpa] = useState("7.5");
  const [location, setLocation] = useState("Bengaluru / Hybrid");
  const [packageLpa, setPackageLpa] = useState("14 LPA");

  const notify = (msg: string) => {
    setNotice(msg);
    setError(null);
    setTimeout(() => setNotice(null), 4000);
  };

  const fail = (err: unknown) => {
    setError(err instanceof ApiClientError ? err.message : "Operation failed.");
  };

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [dash, studs, evs, comps, drvs, apps] = await Promise.all([
        tenantService.getDashboard(instId),
        tenantService.listStudents(instId),
        tenantService.listEvidence(instId),
        tenantService.listCompetencies(instId),
        tenantService.listDrives(instId),
        tenantService.listApplications(instId),
      ]);
      setOverview(dash);
      setStudents(studs);
      setEvidence(evs);
      setCompetencies(comps);
      setDrives(drvs);
      setApplications(apps);
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Failed to load recruiter workspace.");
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
          <p className="font-mono text-xs text-[#fb923c]">CONSENT-SCOPED RECRUITER WORKSPACE</p>
          <h1 className="mt-1 text-xl font-semibold text-[#eef0f5]">
            {membership.institution_name}
          </h1>
        </div>
        <button
          type="button"
          onClick={() => void refresh()}
          className="h-8 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#11141c] px-3 text-xs text-[#eef0f5] hover:bg-[#1a1e28]"
        >
          Refresh Talent Pool
        </button>
      </header>

      <div className="rounded-lg border border-[rgba(249,115,22,0.22)] bg-[rgba(249,115,22,0.06)] px-4 py-2.5 text-xs text-[#fb923c]">
        Privacy boundary active: only students who enabled explicit recruiter visibility
        and artifacts verified by a T&amp;P Officer appear in this workspace.
      </div>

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

      {loading ? <p className="text-sm text-[#7a8296]">Loading consented talent pool...</p> : null}

      {activeTab === "overview" && !loading ? (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard
              label="Consented Candidates"
              value={String(metrics.consented_candidates ?? students.length)}
              accent
            />
            <StatCard
              label="Verified Consented Evidence"
              value={String(metrics.verified_consented_evidence ?? evidence.length)}
            />
            <StatCard
              label="Own Created Drives"
              value={String(metrics.own_created_drives ?? 0)}
              hint={`${metrics.visible_drives ?? drives.length} visible institution drives`}
            />
            <StatCard
              label="Approved Applicants"
              value={String(metrics.approved_consented_applicants ?? applications.length)}
            />
          </div>
          <ModuleStatusList items={overview?.module_statuses ?? []} />
        </div>
      ) : null}

      {activeTab === "jobs" ? (
        <div className="space-y-6">
          <Panel
            title="Publish Job Drive"
            subtitle="Recruiters may only edit or close drives they created."
          >
            <form
              className="grid gap-3 sm:grid-cols-2"
              onSubmit={async (e) => {
                e.preventDefault();
                try {
                  await tenantService.createDrive(instId, {
                    company_name: companyName,
                    role_title: roleTitle,
                    description: "Recruiter-published campus role.",
                    required_skills: requiredSkills.split(",").map((s) => s.trim()).filter(Boolean),
                    min_cgpa: Number(minCgpa) || 7.0,
                    location,
                    package_lpa: packageLpa,
                  });
                  setCompanyName("");
                  setRoleTitle("");
                  await refresh();
                  notify("Published placement drive.");
                } catch (err) {
                  fail(err);
                }
              }}
            >
              <input
                required
                value={companyName}
                onChange={(e) => setCompanyName(e.target.value)}
                placeholder="Company name"
                className="h-9 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#0b0d14] px-3 text-sm"
              />
              <input
                required
                value={roleTitle}
                onChange={(e) => setRoleTitle(e.target.value)}
                placeholder="Role title"
                className="h-9 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#0b0d14] px-3 text-sm"
              />
              <input
                value={requiredSkills}
                onChange={(e) => setRequiredSkills(e.target.value)}
                placeholder="Required skills"
                className="h-9 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#0b0d14] px-3 text-sm"
              />
              <input
                value={minCgpa}
                onChange={(e) => setMinCgpa(e.target.value)}
                placeholder="Min CGPA"
                className="h-9 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#0b0d14] px-3 text-sm"
              />
              <input
                value={location}
                onChange={(e) => setLocation(e.target.value)}
                placeholder="Location"
                className="h-9 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#0b0d14] px-3 text-sm"
              />
              <input
                value={packageLpa}
                onChange={(e) => setPackageLpa(e.target.value)}
                placeholder="Compensation package"
                className="h-9 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#0b0d14] px-3 text-sm"
              />
              <div className="sm:col-span-2 flex flex-wrap gap-3">
                <button
                  type="submit"
                  className="h-9 w-fit rounded-lg bg-[#f97316] px-4 text-sm font-medium text-[#0b0d14]"
                >
                  Create Job Drive
                </button>
                <button
                  type="button"
                  onClick={async () => {
                    try {
                      const res = await tenantService.analyzeJobDescription(instId, {
                        role_title: roleTitle || "Backend Engineer",
                        description: `${roleTitle} requiring ${requiredSkills}`,
                      });
                      setRequiredSkills(res.extracted_skills.join(", "));
                      notify(`Agent 3 (${res.inference_mode}): ${res.demand_summary}`);
                    } catch (err) {
                      fail(err);
                    }
                  }}
                  className="h-9 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#11141c] px-4 text-xs text-[#eef0f5]"
                >
                  Normalize Skills via JD Agent
                </button>
              </div>
            </form>
          </Panel>

          <Panel title="Visible Institution Drives">
            <div className="space-y-3">
              {drives.map((d) => {
                const isOwner = d.created_by === user.id;
                return (
                  <div
                    key={d.id}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-[rgba(238,240,245,0.08)] bg-[#0b0d14] p-4"
                  >
                    <div>
                      <p className="text-sm font-medium text-[#eef0f5]">
                        {d.company_name} — {d.role_title}
                      </p>
                      <p className="font-mono text-xs text-[#7a8296]">
                        {d.location} · {d.package_lpa} · {isOwner ? "Owned by you" : "Institution drive"}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <StatusBadge tone={d.status === "open" ? "success" : "neutral"}>
                        {d.status}
                      </StatusBadge>
                      {isOwner ? (
                        <button
                          type="button"
                          onClick={async () => {
                            try {
                              await tenantService.updateDrive(instId, d.id, {
                                status: d.status === "open" ? "closed" : "open",
                              });
                              await refresh();
                              notify("Updated drive status.");
                            } catch (err) {
                              fail(err);
                            }
                          }}
                          className="h-8 rounded border border-[rgba(238,240,245,0.12)] bg-[#11141c] px-3 text-xs text-[#eef0f5]"
                        >
                          {d.status === "open" ? "Close Own Drive" : "Reopen Own Drive"}
                        </button>
                      ) : null}
                    </div>
                  </div>
                );
              })}
            </div>
          </Panel>
        </div>
      ) : null}

      {activeTab === "candidates" ? (
        <Panel
          title="Consented Student Dossiers & Verified Evidence"
          subtitle="Non-consented students and unverified evidence artifacts are filtered out server-side."
        >
          <div className="space-y-4">
            {students.map((s) => {
              const studentEvidence = evidence.filter(
                (e) => e.enrollment_number === s.enrollment_number,
              );
              const studentSkills = competencies.filter(
                (c) => c.enrollment_number === s.enrollment_number,
              );
              return (
                <div
                  key={s.id}
                  className="rounded-lg border border-[rgba(238,240,245,0.08)] bg-[#0b0d14] p-4"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <p className="text-sm font-medium text-[#eef0f5]">{s.full_name}</p>
                      <p className="font-mono text-xs text-[#7a8296]">
                        {s.enrollment_number} · {s.department} · CGPA {s.cgpa}
                      </p>
                    </div>
                    <StatusBadge tone="success">Consented</StatusBadge>
                  </div>
                  <p className="mt-2 text-xs text-[#a3a9b8]">{s.bio}</p>
                  <div className="mt-3 flex flex-wrap gap-2">
                    {studentSkills.map((sk) => (
                      <StatusBadge
                        key={sk.id}
                        tone={sk.verification_state === "verified" ? "success" : "neutral"}
                      >
                        {sk.skill_name} ({sk.confidence_score}%)
                      </StatusBadge>
                    ))}
                  </div>
                  {studentEvidence.length ? (
                    <div className="mt-3 border-t border-[rgba(238,240,245,0.06)] pt-2 text-xs text-[#7a8296]">
                      Verified artifacts:{" "}
                      {studentEvidence.map((ev) => ev.title).join(", ")}
                    </div>
                  ) : null}
                </div>
              );
            })}
            {!students.length ? (
              <p className="text-sm text-[#7a8296]">
                No students in this institution have enabled recruiter visibility yet.
              </p>
            ) : null}
          </div>
        </Panel>
      ) : null}

      {activeTab === "shortlist" ? (
        <Panel
          title="T&P-Approved Candidate Shortlist"
          subtitle="Only candidates explicitly approved by a human T&P Officer and consented to recruiters."
        >
          <div className="space-y-3">
            {applications.map((app) => (
              <div
                key={app.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[rgba(238,240,245,0.08)] bg-[#0b0d14] px-4 py-3 text-xs"
              >
                <div>
                  <p className="font-medium text-[#eef0f5]">
                    {app.student_name} ({app.enrollment_number})
                  </p>
                  <p className="text-[#7a8296]">
                    {app.drive_title} · Advisory Match {app.ai_advisory_score}% · CGPA {app.cgpa}
                  </p>
                </div>
                <StatusBadge tone="success">Officer Approved</StatusBadge>
              </div>
            ))}
            {!applications.length ? (
              <p className="text-sm text-[#7a8296]">
                No officer-approved, recruiter-consented candidates yet.
              </p>
            ) : null}
          </div>
        </Panel>
      ) : null}

      {activeTab === "interviews" ? (
        <UnimplementedCapabilityNotice
          title="Recruiter Interview Pipeline & Feedback"
          status="DOCUMENTED_NOT_IMPLEMENTED"
          description="Structured recruiter interview rounds and panel scorecards are specified in the placement workflow design and scheduled after PostgreSQL rollout."
          dependencies={[
            "InterviewRound and RecruiterFeedback backend models",
            "TPO/Recruiter handoff state machine",
          ]}
        />
      ) : null}

      {activeTab === "offers" ? (
        <UnimplementedCapabilityNotice
          title="Offer Management & Hiring Analytics"
          status="PLANNED"
          description="Compensation offer issuance, student acceptance tracking, and recruiter funnel analytics are not implemented yet."
          dependencies={[
            "Offer letter issuance & e-sign tracking model",
            "Institution-level placement outcomes policy",
          ]}
        />
      ) : null}
    </div>
  );
}
