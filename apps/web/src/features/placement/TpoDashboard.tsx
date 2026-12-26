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
  EvidenceArtifact,
  PlacementDrive,
  PracticalAssessment,
  SkillCompetency,
  SkillGapResult,
  StudentProfile,
} from "@/types/domain";

export function TpoDashboard({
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
  const [assessments, setAssessments] = useState<PracticalAssessment[]>([]);
  const [attempts, setAttempts] = useState<AssessmentAttempt[]>([]);
  const [drives, setDrives] = useState<PlacementDrive[]>([]);
  const [applications, setApplications] = useState<DriveApplication[]>([]);

  const [selectedStudentId, setSelectedStudentId] = useState<string>("");
  const [targetRole, setTargetRole] = useState("Backend Engineer");
  const [skillGap, setSkillGap] = useState<SkillGapResult | null>(null);

  const [companyName, setCompanyName] = useState("");
  const [roleTitle, setRoleTitle] = useState("");
  const [driveSkills, setDriveSkills] = useState("Python, Django, PostgreSQL");
  const [minCgpa, setMinCgpa] = useState("7.0");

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
      const [dash, studs, evs, comps, assmts, atts, drvs, apps] = await Promise.all([
        tenantService.getDashboard(instId),
        tenantService.listStudents(instId),
        tenantService.listEvidence(instId),
        tenantService.listCompetencies(instId),
        tenantService.listAssessments(instId),
        tenantService.listAttempts(instId),
        tenantService.listDrives(instId),
        tenantService.listApplications(instId),
      ]);
      setOverview(dash);
      setStudents(studs);
      if (studs.length && !selectedStudentId) {
        setSelectedStudentId(studs[0].id);
      }
      setEvidence(evs);
      setCompetencies(comps);
      setAssessments(assmts);
      setAttempts(atts);
      setDrives(drvs);
      setApplications(apps);
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Failed to load TPO dashboard.");
    } finally {
      setLoading(false);
    }
  }, [instId, selectedStudentId]);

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
  const selectedStudent = students.find((s) => s.id === selectedStudentId) ?? students[0] ?? null;

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-4 border-b border-[rgba(238,240,245,0.08)] pb-4">
        <div>
          <p className="font-mono text-xs text-[#fb923c]">TRAINING &amp; PLACEMENT OFFICER WORKSPACE</p>
          <h1 className="mt-1 text-xl font-semibold text-[#eef0f5]">
            {membership.institution_name}
          </h1>
        </div>
        <button
          type="button"
          onClick={() => void refresh()}
          className="h-8 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#11141c] px-3 text-xs text-[#eef0f5] hover:bg-[#1a1e28]"
        >
          Refresh Queues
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

      {loading ? <p className="text-sm text-[#7a8296]">Loading operational queues...</p> : null}

      {activeTab === "overview" && !loading ? (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard
              label="Institutional Students"
              value={String(metrics.students_total ?? students.length)}
              hint={`${metrics.students_consented ?? 0} recruiter-consented`}
            />
            <StatCard
              label="Pending Evidence Review"
              value={String(metrics.evidence_pending_review ?? 0)}
              accent
            />
            <StatCard
              label="Pending Placement Decisions"
              value={String(metrics.applications_pending_decision ?? 0)}
              hint={`${metrics.applications_approved ?? 0} human-approved`}
            />
            <StatCard
              label="Audit Chain"
              value={metrics.audit_chain_valid ? "Valid" : "Attention"}
              hint={`${metrics.audit_event_count ?? 0} chained events`}
            />
          </div>
          <ModuleStatusList items={overview?.module_statuses ?? []} />
        </div>
      ) : null}

      {activeTab === "students" ? (
        <div className="grid gap-6 lg:grid-cols-3">
          <Panel title="Student Directory" subtitle="Full cohort roster within this institution.">
            <div className="space-y-2">
              {students.map((s) => (
                <button
                  key={s.id}
                  type="button"
                  onClick={() => setSelectedStudentId(s.id)}
                  className={`w-full rounded-lg border px-3 py-2.5 text-left text-xs ${
                    selectedStudent?.id === s.id
                      ? "border-[#f97316] bg-[#1a1e28]"
                      : "border-[rgba(238,240,245,0.08)] bg-[#0b0d14]"
                  }`}
                >
                  <p className="font-medium text-[#eef0f5]">{s.full_name}</p>
                  <p className="mt-0.5 font-mono text-[#7a8296]">
                    {s.enrollment_number} · CGPA {s.cgpa}
                  </p>
                </button>
              ))}
            </div>
          </Panel>

          <div className="lg:col-span-2">
            <Panel title="Student Competency Dossier">
              {selectedStudent ? (
                <div className="space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <p className="text-base font-medium text-[#eef0f5]">
                        {selectedStudent.full_name}
                      </p>
                      <p className="font-mono text-xs text-[#7a8296]">
                        {selectedStudent.enrollment_number} · {selectedStudent.department}
                      </p>
                    </div>
                    <StatusBadge tone={selectedStudent.is_recruiter_visible ? "success" : "neutral"}>
                      {selectedStudent.is_recruiter_visible ? "Consented" : "Private"}
                    </StatusBadge>
                  </div>
                  <p className="text-sm text-[#a3a9b8]">{selectedStudent.bio || "No bio provided."}</p>
                  <div>
                    <p className="text-xs font-medium text-[#eef0f5]">Competencies</p>
                    <div className="mt-2 flex flex-wrap gap-2">
                      {competencies
                        .filter((c) => c.enrollment_number === selectedStudent.enrollment_number)
                        .map((c) => (
                          <StatusBadge
                            key={c.id}
                            tone={c.verification_state === "verified" ? "success" : "neutral"}
                          >
                            {c.skill_name} ({c.confidence_score}%)
                          </StatusBadge>
                        ))}
                    </div>
                  </div>
                </div>
              ) : (
                <p className="text-sm text-[#7a8296]">Select a student to inspect their dossier.</p>
              )}
            </Panel>
          </div>
        </div>
      ) : null}

      {activeTab === "evidence_review" ? (
        <Panel
          title="Evidence Verification Queue"
          subtitle="Verify or flag submitted student artifacts. AI analysis remains advisory only."
        >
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
                      {ev.student_name} ({ev.enrollment_number}) · {ev.kind}
                    </p>
                  </div>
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
                </div>
                <p className="mt-2 text-xs text-[#a3a9b8]">{ev.summary}</p>
                <div className="mt-3 flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={async () => {
                      try {
                        await tenantService.verifyEvidence(instId, ev.id, "verified", "Officer verified");
                        await refresh();
                        notify(`Verified ${ev.title}.`);
                      } catch (err) {
                        fail(err);
                      }
                    }}
                    className="h-8 rounded bg-[#4ade80]/15 px-3 text-xs font-medium text-[#4ade80]"
                  >
                    Verify Artifact
                  </button>
                  <button
                    type="button"
                    onClick={async () => {
                      try {
                        await tenantService.verifyEvidence(instId, ev.id, "flagged", "Needs revision");
                        await refresh();
                        notify(`Flagged ${ev.title}.`);
                      } catch (err) {
                        fail(err);
                      }
                    }}
                    className="h-8 rounded bg-[#facc15]/15 px-3 text-xs font-medium text-[#fde047]"
                  >
                    Flag Artifact
                  </button>
                  <button
                    type="button"
                    onClick={async () => {
                      try {
                        await tenantService.verifyEvidence(
                          instId,
                          ev.id,
                          "rejected",
                          "Rejected during officer review",
                          "Artifact does not substantiate claimed skills.",
                        );
                        await refresh();
                        notify(`Rejected ${ev.title}.`);
                      } catch (err) {
                        fail(err);
                      }
                    }}
                    className="h-8 rounded bg-[#e5484d]/15 px-3 text-xs font-medium text-[#fca5a5]"
                  >
                    Reject Artifact
                  </button>
                </div>
              </div>
            ))}
          </div>
        </Panel>
      ) : null}

      {activeTab === "competency_review" ? (
        <Panel
          title="Institutional Skill-Gap Analytics"
          subtitle="Run targeted skill-gap analysis for an enrolled student against industry benchmarks."
        >
          <div className="flex flex-wrap gap-3">
            <select
              value={selectedStudentId}
              onChange={(e) => setSelectedStudentId(e.target.value)}
              className="h-9 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#0b0d14] px-3 text-sm"
            >
              {students.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.full_name} ({s.enrollment_number})
                </option>
              ))}
            </select>
            <input
              value={targetRole}
              onChange={(e) => setTargetRole(e.target.value)}
              className="h-9 flex-1 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#0b0d14] px-3 text-sm"
            />
            <button
              type="button"
              onClick={async () => {
                if (!selectedStudentId) return;
                try {
                  const res = await tenantService.runSkillGap(instId, {
                    student_id: selectedStudentId,
                    target_role: targetRole,
                  });
                  setSkillGap(res);
                } catch (err) {
                  fail(err);
                }
              }}
              className="h-9 rounded-lg bg-[#f97316] px-4 text-sm font-medium text-[#0b0d14]"
            >
              Evaluate Student Readiness
            </button>
          </div>
          {skillGap ? (
            <div className="mt-4 rounded-lg border border-[rgba(238,240,245,0.08)] bg-[#0b0d14] p-4 text-xs">
              <p className="font-medium text-[#eef0f5]">
                {skillGap.target_role} — Readiness {skillGap.readiness_score}%
              </p>
              <p className="mt-1 text-[#4ade80]">Matched: {skillGap.matched_skills.join(", ") || "None"}</p>
              <p className="mt-1 text-[#fb923c]">Missing: {skillGap.missing_skills.join(", ") || "None"}</p>
            </div>
          ) : null}
        </Panel>
      ) : null}

      {activeTab === "assessments" ? (
        <Panel
          title="Practical Assessment Evaluation"
          subtitle={`${assessments.length} active assessment(s). Grade student submissions below.`}
        >
          <div className="space-y-3">
            {attempts.map((att) => (
              <div
                key={att.id}
                className="rounded-lg border border-[rgba(238,240,245,0.08)] bg-[#0b0d14] p-4"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="text-sm font-medium text-[#eef0f5]">
                    {att.assessment_title} — {att.student_name} ({att.enrollment_number})
                  </p>
                  <StatusBadge tone={att.status === "passed" ? "success" : "accent"}>
                    {att.status} ({att.score}/100)
                  </StatusBadge>
                </div>
                <p className="mt-1 text-xs text-[#a3a9b8]">{att.submission_notes}</p>
                <div className="mt-3 flex gap-2">
                  <button
                    type="button"
                    onClick={async () => {
                      try {
                        await tenantService.reviewAttempt(instId, att.id, {
                          status: "passed",
                          score: 88,
                          evaluator_notes: "Verified practical competency",
                        });
                        await refresh();
                        notify("Marked attempt as passed.");
                      } catch (err) {
                        fail(err);
                      }
                    }}
                    className="h-8 rounded bg-[#4ade80]/15 px-3 text-xs font-medium text-[#4ade80]"
                  >
                    Mark Passed (88)
                  </button>
                  <button
                    type="button"
                    onClick={async () => {
                      try {
                        await tenantService.reviewAttempt(instId, att.id, {
                          status: "needs_work",
                          score: 45,
                          evaluator_notes: "Requires revision",
                        });
                        await refresh();
                        notify("Marked attempt as needs work.");
                      } catch (err) {
                        fail(err);
                      }
                    }}
                    className="h-8 rounded bg-[#e5484d]/15 px-3 text-xs font-medium text-[#fca5a5]"
                  >
                    Needs Work (45)
                  </button>
                </div>
              </div>
            ))}
          </div>
        </Panel>
      ) : null}

      {activeTab === "drives" ? (
        <div className="space-y-6">
          <Panel title="Create Institutional Placement Drive">
            <form
              className="grid gap-3 sm:grid-cols-2"
              onSubmit={async (e) => {
                e.preventDefault();
                try {
                  await tenantService.createDrive(instId, {
                    company_name: companyName,
                    role_title: roleTitle,
                    description: "Campus placement drive created by T&P Office.",
                    required_skills: driveSkills.split(",").map((s) => s.trim()).filter(Boolean),
                    min_cgpa: Number(minCgpa) || 7.0,
                    location: "Campus / Hybrid",
                    package_lpa: "10-14 LPA",
                  });
                  setCompanyName("");
                  setRoleTitle("");
                  await refresh();
                  notify("Created placement drive.");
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
                value={driveSkills}
                onChange={(e) => setDriveSkills(e.target.value)}
                placeholder="Required skills"
                className="h-9 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#0b0d14] px-3 text-sm"
              />
              <input
                value={minCgpa}
                onChange={(e) => setMinCgpa(e.target.value)}
                placeholder="Min CGPA"
                className="h-9 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#0b0d14] px-3 text-sm"
              />
              <button
                type="submit"
                className="h-9 w-fit rounded-lg bg-[#f97316] px-4 text-sm font-medium text-[#0b0d14]"
              >
                Publish Drive
              </button>
            </form>
          </Panel>

          <Panel title="Active Campus Drives">
            <div className="space-y-3">
              {drives.map((d) => (
                <div
                  key={d.id}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-[rgba(238,240,245,0.08)] bg-[#0b0d14] p-4"
                >
                  <div>
                    <p className="text-sm font-medium text-[#eef0f5]">
                      {d.company_name} — {d.role_title}
                    </p>
                    <p className="font-mono text-xs text-[#7a8296]">
                      {d.applications_count} applicants · Min CGPA {d.min_cgpa}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <StatusBadge tone={d.status === "open" ? "success" : "neutral"}>
                      {d.status}
                    </StatusBadge>
                    <button
                      type="button"
                      onClick={async () => {
                        try {
                          await tenantService.runShortlist(instId, d.id);
                          await refresh();
                          notify("Computed advisory shortlist scores (Human approval still required).");
                        } catch (err) {
                          fail(err);
                        }
                      }}
                      className="h-8 rounded border border-[rgba(238,240,245,0.12)] bg-[#11141c] px-3 text-xs text-[#eef0f5]"
                    >
                      Run Advisory Shortlist
                    </button>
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
                      className="h-8 rounded border border-[rgba(238,240,245,0.12)] bg-[#11141c] px-3 text-xs text-[#a3a9b8]"
                    >
                      {d.status === "open" ? "Close" : "Reopen"}
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </Panel>
        </div>
      ) : null}

      {activeTab === "shortlisting" ? (
        <Panel
          title="Human-in-the-Loop Eligibility Decisions"
          subtitle="Advisory scores support officer review; only T&P Officers authorize final eligibility."
        >
          <div className="space-y-3">
            {applications.map((app) => (
              <div
                key={app.id}
                className="rounded-lg border border-[rgba(238,240,245,0.08)] bg-[#0b0d14] p-4"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="text-sm font-medium text-[#eef0f5]">
                      {app.student_name} ({app.enrollment_number}) → {app.drive_title}
                    </p>
                    <p className="font-mono text-xs text-[#7a8296]">
                      Advisory Score: {app.ai_advisory_score}% · CGPA {app.cgpa}
                    </p>
                  </div>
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
                <div className="mt-3 flex gap-2">
                  <button
                    type="button"
                    onClick={async () => {
                      try {
                        await tenantService.decideApplication(
                          instId,
                          app.id,
                          "approved",
                          "Approved by T&P Officer based on verified competencies",
                        );
                        await refresh();
                        notify("Approved candidate eligibility.");
                      } catch (err) {
                        fail(err);
                      }
                    }}
                    className="h-8 rounded bg-[#4ade80]/15 px-3 text-xs font-medium text-[#4ade80]"
                  >
                    Approve Candidate
                  </button>
                  <button
                    type="button"
                    onClick={async () => {
                      try {
                        await tenantService.decideApplication(
                          instId,
                          app.id,
                          "rejected",
                          "Verified skill bar not yet met",
                        );
                        await refresh();
                        notify("Rejected candidate eligibility.");
                      } catch (err) {
                        fail(err);
                      }
                    }}
                    className="h-8 rounded bg-[#e5484d]/15 px-3 text-xs font-medium text-[#fca5a5]"
                  >
                    Reject Candidate
                  </button>
                </div>
              </div>
            ))}
          </div>
        </Panel>
      ) : null}

      {activeTab === "interviews" ? (
        <UnimplementedCapabilityNotice
          title="Interview Management & Placement Outcomes"
          status="DOCUMENTED_NOT_IMPLEMENTED"
          description="Interview slot scheduling, panel scorecards, and final offer tracking are planned placement extensions beyond eligibility approval."
          dependencies={[
            "InterviewSlot and OfferRecord Django models & migrations",
            "Recruiter interview feedback permissions separated from TPO eligibility",
          ]}
        />
      ) : null}

      {activeTab === "reports" ? (
        <UnimplementedCapabilityNotice
          title="Placement Reports & Officer Notifications"
          status="PLANNED"
          description="Scheduled CSV/PDF accreditation exports and async notification alerts are queued for post-PostgreSQL rollout."
          dependencies={[
            "PostgreSQL 16 live database migration",
            "RabbitMQ asynchronous export worker pipeline",
          ]}
        />
      ) : null}
    </div>
  );
}
