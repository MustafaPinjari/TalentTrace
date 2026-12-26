"use client";

import { useCallback, useEffect, useState } from "react";

import {
  CheckIcon,
  GitBranchIcon,
  ShieldCheckIcon,
  TerminalIcon,
  UserCheckIcon,
} from "@/components/ui/Icons";
import { ApiClientError } from "@/lib/api-client";
import { authService, tenantService } from "@/services/talenttrace";
import type {
  AssessmentAttempt,
  AuditLedgerResponse,
  DriveApplication,
  EvidenceArtifact,
  InstitutionMembershipRecord,
  MembershipSummary,
  PlacementDrive,
  PracticalAssessment,
  SkillCompetency,
  SkillGapResult,
  StudentProfile,
  UserProfile,
} from "@/types/domain";

type TabKey =
  | "overview"
  | "evidence"
  | "skills"
  | "assessments"
  | "placements"
  | "governance";

interface WorkspaceAppProps {
  user: UserProfile;
  onSignedOut: () => void;
}

const ROLE_LABELS: Record<string, string> = {
  student: "Student",
  tp_officer: "T&P Officer",
  recruiter: "Recruiter",
  university_admin: "University Admin",
};

export function WorkspaceApp({ user, onSignedOut }: WorkspaceAppProps) {
  const [activeMembership, setActiveMembership] = useState<MembershipSummary | null>(
    user.memberships[0] ?? null,
  );
  const [tab, setTab] = useState<TabKey>("overview");
  const [loading, setLoading] = useState(true);
  const [bannerError, setBannerError] = useState<string | null>(null);
  const [bannerSuccess, setBannerSuccess] = useState<string | null>(null);

  // Domain state
  const [students, setStudents] = useState<StudentProfile[]>([]);
  const [myStudent, setMyStudent] = useState<StudentProfile | null>(null);
  const [evidence, setEvidence] = useState<EvidenceArtifact[]>([]);
  const [competencies, setCompetencies] = useState<SkillCompetency[]>([]);
  const [assessments, setAssessments] = useState<PracticalAssessment[]>([]);
  const [attempts, setAttempts] = useState<AssessmentAttempt[]>([]);
  const [drives, setDrives] = useState<PlacementDrive[]>([]);
  const [applications, setApplications] = useState<DriveApplication[]>([]);
  const [memberships, setMemberships] = useState<InstitutionMembershipRecord[]>([]);
  const [auditLedger, setAuditLedger] = useState<AuditLedgerResponse | null>(null);
  const [skillGap, setSkillGap] = useState<SkillGapResult | null>(null);

  // Forms
  const [evKind, setEvKind] = useState<EvidenceArtifact["kind"]>("repository");
  const [evTitle, setEvTitle] = useState("");
  const [evUrl, setEvUrl] = useState("");
  const [evSummary, setEvSummary] = useState("");
  const [evSkills, setEvSkills] = useState("Python, Django");

  const [newSkill, setNewSkill] = useState("");
  const [newSkillCat, setNewSkillCat] = useState("Engineering");

  const [attemptSubUrl, setAttemptSubUrl] = useState("");
  const [attemptNotes, setAttemptNotes] = useState("");

  const [driveCompany, setDriveCompany] = useState("");
  const [driveRole, setDriveRole] = useState("");
  const [driveSkills, setDriveSkills] = useState("Python, Django, PostgreSQL");
  const [driveCgpa, setDriveCgpa] = useState("7.0");
  const [driveLocation, setDriveLocation] = useState("Hybrid");
  const [drivePackage, setDrivePackage] = useState("12 LPA");

  const [decisionReasons, setDecisionReasons] = useState<Record<string, string>>({});

  const instId = activeMembership?.institution_id ?? "";
  const role = activeMembership?.role ?? "student";
  const isStaff = role === "tp_officer" || role === "university_admin";

  const refreshAll = useCallback(async () => {
    if (!instId) {
      return;
    }
    try {
      const results = await Promise.allSettled([
        tenantService.listStudents(instId),
        tenantService.listEvidence(instId),
        tenantService.listCompetencies(instId),
        tenantService.listAssessments(instId),
        tenantService.listAttempts(instId),
        tenantService.listDrives(instId),
        tenantService.listApplications(instId),
        tenantService.listMemberships(instId),
      ]);

      const [
        studentRes,
        evRes,
        compRes,
        assessRes,
        attemptRes,
        driveRes,
        appRes,
        memberRes,
      ] = results;

      if (studentRes.status === "fulfilled") setStudents(studentRes.value);
      if (evRes.status === "fulfilled") setEvidence(evRes.value);
      if (compRes.status === "fulfilled") setCompetencies(compRes.value);
      if (assessRes.status === "fulfilled") setAssessments(assessRes.value);
      if (attemptRes.status === "fulfilled") setAttempts(attemptRes.value);
      if (driveRes.status === "fulfilled") setDrives(driveRes.value);
      if (appRes.status === "fulfilled") setApplications(appRes.value);
      if (memberRes.status === "fulfilled") setMemberships(memberRes.value);

      if (role === "student") {
        try {
          const own = await tenantService.getMyStudentProfile(instId);
          setMyStudent(own);
        } catch {
          setMyStudent(null);
        }
      } else {
        setMyStudent(null);
      }

      if (isStaff) {
        try {
          const ledger = await tenantService.getAuditLedger(instId);
          setAuditLedger(ledger);
        } catch {
          setAuditLedger(null);
        }
      } else {
        setAuditLedger(null);
      }

      const firstFailed = results.find((r) => r.status === "rejected");
      if (firstFailed && firstFailed.status === "rejected") {
        const err = firstFailed.reason;
        setBannerError(
          err instanceof ApiClientError ? err.message : "Some workspace sections could not load.",
        );
      } else {
        setBannerError(null);
      }
    } catch (err) {
      setBannerError(
        err instanceof ApiClientError ? err.message : "Failed to load workspace data.",
      );
    } finally {
      setLoading(false);
    }
  }, [instId, isStaff, role]);

  useEffect(() => {
    let active = true;
    if (!instId) {
      return;
    }
    Promise.resolve().then(() => {
      if (active) {
        void refreshAll();
      }
    });
    return () => {
      active = false;
    };
  }, [instId, refreshAll]);

  function notify(msg: string) {
    setBannerSuccess(msg);
    setBannerError(null);
    setTimeout(() => setBannerSuccess(null), 4000);
  }

  function handleError(err: unknown) {
    setBannerError(err instanceof ApiClientError ? err.message : "Operation failed.");
  }

  async function handleSignOut() {
    await authService.logout();
    onSignedOut();
  }

  if (!activeMembership) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#0b0d14] p-6 text-[#eef0f5]">
        <div className="max-w-md rounded-xl border border-[rgba(238,240,245,0.08)] bg-[#11141c] p-6">
          <h1 className="text-lg font-medium">No active institution membership</h1>
          <p className="mt-2 text-sm text-[#a3a9b8]">
            Signed in as {user.email}, but your account has no active institution
            membership. Contact your university administrator.
          </p>
          <button
            type="button"
            onClick={() => void handleSignOut()}
            className="mt-4 rounded-lg bg-[#1a1e28] px-4 py-2 text-sm text-[#eef0f5]"
          >
            Sign out
          </button>
        </div>
      </div>
    );
  }

  const navItems: Array<{ key: TabKey; label: string }> = [
    { key: "overview", label: "Overview" },
    { key: "evidence", label: "Evidence" },
    { key: "skills", label: "Skills & Gaps" },
    { key: "assessments", label: "Assessments" },
    { key: "placements", label: "Placements" },
    ...(isStaff ? [{ key: "governance" as const, label: "Memberships & Audit" }] : []),
  ];

  const verifiedSkillsCount = competencies.filter(
    (c) => c.verification_state === "verified",
  ).length;
  const pendingDecisionsCount = applications.filter(
    (a) => a.human_decision === "pending",
  ).length;

  return (
    <div className="flex min-h-screen bg-[#0b0d14] text-[#eef0f5]">
      {/* Sidebar */}
      <aside className="hidden w-60 shrink-0 flex-col border-r border-[rgba(238,240,245,0.08)] bg-[#07080d] md:flex">
        <div className="flex h-14 items-center gap-2.5 border-b border-[rgba(238,240,245,0.08)] px-5">
          <span className="flex h-6 w-6 items-center justify-center rounded border border-[rgba(238,240,245,0.12)] bg-[#11141c]">
            <span className="h-2 w-2 rounded-full bg-[#f97316]" />
          </span>
          <span className="text-[15px] font-semibold tracking-[-0.01em]">
            TalentTrace
          </span>
        </div>

        <div className="border-b border-[rgba(238,240,245,0.08)] px-4 py-3">
          <p className="text-xs text-[#7a8296]">Institution</p>
          {user.memberships.length > 1 ? (
            <select
              aria-label="Select active institution"
              value={instId}
              onChange={(e) => {
                const next = user.memberships.find(
                  (m) => m.institution_id === e.target.value,
                );
                if (next) setActiveMembership(next);
              }}
              className="mt-1 w-full rounded-md border border-[rgba(238,240,245,0.12)] bg-[#11141c] px-2 py-1 text-xs text-[#eef0f5]"
            >
              {user.memberships.map((m) => (
                <option key={m.id} value={m.institution_id}>
                  {m.institution_name} ({ROLE_LABELS[m.role]})
                </option>
              ))}
            </select>
          ) : (
            <p className="mt-1 truncate text-sm font-medium text-[#eef0f5]">
              {activeMembership.institution_name}
            </p>
          )}
          <p className="mt-1 font-mono text-xs text-[#fb923c]">
            {ROLE_LABELS[role] ?? role}
          </p>
        </div>

        <nav aria-label="Workspace sections" className="flex-1 space-y-1 p-3">
          {navItems.map((item) => (
            <button
              key={item.key}
              type="button"
              onClick={() => setTab(item.key)}
              className={`flex h-9 w-full items-center rounded-lg px-3 text-left text-sm transition-colors duration-150 ${
                tab === item.key
                  ? "bg-[#1a1e28] font-medium text-[#eef0f5] shadow-[inset_0_1px_0_rgba(255,255,255,0.08)]"
                  : "text-[#a3a9b8] hover:bg-[#11141c] hover:text-[#eef0f5]"
              }`}
            >
              {item.label}
            </button>
          ))}
        </nav>

        <div className="border-t border-[rgba(238,240,245,0.08)] p-4">
          <p className="truncate text-xs font-medium text-[#eef0f5]">
            {user.full_name || user.email}
          </p>
          <p className="truncate font-mono text-[11px] text-[#7a8296]">
            {user.email}
          </p>
          <button
            type="button"
            onClick={() => void handleSignOut()}
            className="mt-3 h-8 w-full rounded-md border border-[rgba(238,240,245,0.12)] bg-[#11141c] text-xs font-medium text-[#a3a9b8] transition-colors hover:text-[#eef0f5]"
          >
            Sign out
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-14 items-center justify-between border-b border-[rgba(238,240,245,0.08)] bg-[#0b0d14] px-6">
          <div className="flex items-center gap-3">
            <h1 className="text-base font-medium text-[#eef0f5]">
              {navItems.find((n) => n.key === tab)?.label}
            </h1>
            <span className="hidden font-mono text-xs text-[#7a8296] sm:inline">
              {activeMembership.institution_code}
            </span>
          </div>

          <div className="flex items-center gap-2 md:hidden">
            <select
              aria-label="Workspace section"
              value={tab}
              onChange={(e) => setTab(e.target.value as TabKey)}
              className="rounded-md border border-[rgba(238,240,245,0.12)] bg-[#11141c] px-2 py-1 text-xs"
            >
              {navItems.map((n) => (
                <option key={n.key} value={n.key}>
                  {n.label}
                </option>
              ))}
            </select>
            <button
              type="button"
              onClick={() => void handleSignOut()}
              className="rounded-md border border-[rgba(238,240,245,0.12)] bg-[#11141c] px-2.5 py-1 text-xs"
            >
              Sign out
            </button>
          </div>

          <button
            type="button"
            onClick={() => void refreshAll()}
            className="hidden h-8 items-center rounded-md border border-[rgba(238,240,245,0.12)] bg-[#11141c] px-3 text-xs text-[#a3a9b8] hover:text-[#eef0f5] md:inline-flex"
          >
            Refresh
          </button>
        </header>

        <main className="mx-auto w-full max-w-6xl flex-1 space-y-6 p-6">
          {bannerError && (
            <div
              role="alert"
              className="rounded-lg border border-[rgba(229,72,77,0.35)] bg-[#1a1216] px-4 py-3 text-sm text-[#f28b8d]"
            >
              {bannerError}
            </div>
          )}
          {bannerSuccess && (
            <div className="rounded-lg border border-[rgba(76,195,138,0.35)] bg-[#101c17] px-4 py-3 text-sm text-[#4cc38a]">
              {bannerSuccess}
            </div>
          )}

          {loading ? (
            <p className="text-sm text-[#7a8296]">Loading workspace records...</p>
          ) : (
            <>
              {/* OVERVIEW TAB */}
              {tab === "overview" && (
                <div className="space-y-6">
                  <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                    <div className="rounded-xl border border-[rgba(238,240,245,0.08)] bg-[#11141c] p-5">
                      <p className="text-xs text-[#7a8296]">Evidence artifacts</p>
                      <p className="mt-2 font-mono text-2xl font-medium tabular-nums">
                        {evidence.length}
                      </p>
                    </div>
                    <div className="rounded-xl border border-[rgba(238,240,245,0.08)] bg-[#11141c] p-5">
                      <p className="text-xs text-[#7a8296]">Verified skills</p>
                      <p className="mt-2 font-mono text-2xl font-medium tabular-nums text-[#4cc38a]">
                        {verifiedSkillsCount}
                      </p>
                    </div>
                    <div className="rounded-xl border border-[rgba(238,240,245,0.08)] bg-[#11141c] p-5">
                      <p className="text-xs text-[#7a8296]">Open drives</p>
                      <p className="mt-2 font-mono text-2xl font-medium tabular-nums">
                        {drives.filter((d) => d.status === "open").length}
                      </p>
                    </div>
                    <div className="rounded-xl border border-[rgba(238,240,245,0.08)] bg-[#11141c] p-5">
                      <p className="text-xs text-[#7a8296]">
                        {role === "recruiter"
                          ? "Approved candidates"
                          : "Pending officer sign-off"}
                      </p>
                      <p className="mt-2 font-mono text-2xl font-medium tabular-nums text-[#fb923c]">
                        {role === "recruiter"
                          ? applications.length
                          : pendingDecisionsCount}
                      </p>
                    </div>
                  </div>

                  {role === "student" && myStudent && (
                    <div className="rounded-xl border border-[rgba(238,240,245,0.08)] bg-[#11141c] p-6">
                      <div className="flex flex-wrap items-start justify-between gap-4">
                        <div>
                          <h2 className="text-base font-medium">
                            {myStudent.full_name}
                          </h2>
                          <p className="mt-1 font-mono text-xs text-[#a3a9b8]">
                            {myStudent.enrollment_number} · {myStudent.department} · CGPA{" "}
                            {myStudent.cgpa}
                          </p>
                          <p className="mt-3 max-w-2xl text-sm text-[#a3a9b8]">
                            {myStudent.bio}
                          </p>
                        </div>

                        <button
                          type="button"
                          onClick={async () => {
                            try {
                              const updated =
                                await tenantService.updateMyStudentProfile(instId, {
                                  is_recruiter_visible:
                                    !myStudent.is_recruiter_visible,
                                });
                              setMyStudent(updated);
                              notify(
                                `Recruiter dossier sharing ${
                                  updated.is_recruiter_visible
                                    ? "enabled"
                                    : "disabled"
                                }.`,
                              );
                            } catch (err) {
                              handleError(err);
                            }
                          }}
                          className={`rounded-lg border px-4 py-2 text-xs font-medium transition-colors ${
                            myStudent.is_recruiter_visible
                              ? "border-[rgba(76,195,138,0.4)] bg-[#101c17] text-[#4cc38a]"
                              : "border-[rgba(238,240,245,0.12)] bg-[#1a1e28] text-[#a3a9b8]"
                          }`}
                        >
                          Recruiter sharing:{" "}
                          {myStudent.is_recruiter_visible ? "Consented" : "Private"}
                        </button>
                      </div>
                    </div>
                  )}

                  {role !== "student" && (
                    <div className="grid gap-6 lg:grid-cols-2">
                      <div className="rounded-xl border border-[rgba(238,240,245,0.08)] bg-[#11141c] p-6">
                        <div className="flex items-center justify-between">
                          <h2 className="text-base font-medium">
                            {role === "recruiter"
                              ? "Consented student dossiers"
                              : "Institution student roster"}
                          </h2>
                          <span className="font-mono text-xs text-[#7a8296]">
                            {students.length} profile(s)
                          </span>
                        </div>
                        <div className="mt-4 divide-y divide-[rgba(238,240,245,0.06)]">
                          {students.map((st) => (
                            <div
                              key={st.id}
                              className="flex flex-wrap items-center justify-between gap-4 py-3"
                            >
                              <div>
                                <p className="text-sm font-medium text-[#eef0f5]">
                                  {st.full_name}
                                </p>
                                <p className="font-mono text-xs text-[#7a8296]">
                                  {st.enrollment_number} · {st.department} · CGPA{" "}
                                  {st.cgpa}
                                </p>
                              </div>
                              <span className="font-mono text-xs text-[#a3a9b8]">
                                {st.is_recruiter_visible
                                  ? "Consented"
                                  : "Private"}
                              </span>
                            </div>
                          ))}
                        </div>
                      </div>

                      <div className="rounded-xl border border-[rgba(238,240,245,0.08)] bg-[#11141c] p-6">
                        <div className="flex items-center justify-between">
                          <h2 className="text-base font-medium">
                            {role === "recruiter"
                              ? "Officer-approved candidates"
                              : "Placement review queue"}
                          </h2>
                          <button
                            type="button"
                            onClick={() => setTab("placements")}
                            className="text-xs text-[#fb923c] hover:underline"
                          >
                            Open placements
                          </button>
                        </div>
                        <div className="mt-4 divide-y divide-[rgba(238,240,245,0.06)]">
                          {applications.slice(0, 5).map((app) => (
                            <div
                              key={app.id}
                              className="flex items-center justify-between gap-4 py-3"
                            >
                              <div>
                                <p className="text-sm font-medium text-[#eef0f5]">
                                  {app.student_name}
                                </p>
                                <p className="font-mono text-xs text-[#7a8296]">
                                  {app.drive_title} · Advisory {app.ai_advisory_score}/100
                                </p>
                              </div>
                              <span
                                className={`font-mono text-xs ${
                                  app.human_decision === "approved"
                                    ? "text-[#4cc38a]"
                                    : "text-[#fb923c]"
                                }`}
                              >
                                {app.human_decision}
                              </span>
                            </div>
                          ))}
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Shared live feed across roles */}
                  <div className="grid gap-6 lg:grid-cols-2">
                    <div className="rounded-xl border border-[rgba(238,240,245,0.08)] bg-[#11141c] p-6">
                      <div className="flex items-center justify-between">
                        <h2 className="text-base font-medium">
                          Recent evidence artifacts
                        </h2>
                        <button
                          type="button"
                          onClick={() => setTab("evidence")}
                          className="text-xs text-[#fb923c] hover:underline"
                        >
                          View all
                        </button>
                      </div>
                      <div className="mt-4 divide-y divide-[rgba(238,240,245,0.06)]">
                        {evidence.slice(0, 4).map((ev) => (
                          <div
                            key={ev.id}
                            className="flex items-center justify-between gap-4 py-3"
                          >
                            <div className="min-w-0">
                              <p className="truncate text-sm font-medium text-[#eef0f5]">
                                {ev.title}
                              </p>
                              <p className="font-mono text-xs text-[#7a8296]">
                                {ev.student_name} · {ev.kind}
                              </p>
                            </div>
                            <span
                              className={`shrink-0 font-mono text-xs ${
                                ev.verification_status === "verified"
                                  ? "text-[#4cc38a]"
                                  : "text-[#fb923c]"
                              }`}
                            >
                              {ev.verification_status}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>

                    <div className="rounded-xl border border-[rgba(238,240,245,0.08)] bg-[#11141c] p-6">
                      <div className="flex items-center justify-between">
                        <h2 className="text-base font-medium">
                          {role === "student"
                            ? "Your competency trace"
                            : isStaff && auditLedger
                              ? "Recent audit events"
                              : "Active placement drives"}
                        </h2>
                        <button
                          type="button"
                          onClick={() =>
                            setTab(
                              role === "student"
                                ? "skills"
                                : isStaff
                                  ? "governance"
                                  : "placements",
                            )
                          }
                          className="text-xs text-[#fb923c] hover:underline"
                        >
                          Open tab
                        </button>
                      </div>
                      <div className="mt-4 divide-y divide-[rgba(238,240,245,0.06)]">
                        {role === "student"
                          ? competencies.slice(0, 5).map((comp) => (
                              <div
                                key={comp.id}
                                className="flex items-center justify-between gap-4 py-3"
                              >
                                <p className="text-sm font-medium text-[#eef0f5]">
                                  {comp.skill_name}
                                </p>
                                <span
                                  className={`font-mono text-xs ${
                                    comp.verification_state === "verified"
                                      ? "text-[#4cc38a]"
                                      : "text-[#fb923c]"
                                  }`}
                                >
                                  {comp.verification_state} ({comp.confidence_score}%)
                                </span>
                              </div>
                            ))
                          : isStaff && auditLedger
                            ? auditLedger.events.slice(0, 4).map((ev) => (
                                <div key={ev.id} className="py-3">
                                  <p className="font-mono text-xs text-[#eef0f5]">
                                    {ev.action}
                                  </p>
                                  <p className="mt-0.5 truncate text-xs text-[#7a8296]">
                                    {ev.summary}
                                  </p>
                                </div>
                              ))
                            : drives.slice(0, 4).map((d) => (
                                <div
                                  key={d.id}
                                  className="flex items-center justify-between gap-4 py-3"
                                >
                                  <div>
                                    <p className="text-sm font-medium text-[#eef0f5]">
                                      {d.company_name} — {d.role_title}
                                    </p>
                                    <p className="font-mono text-xs text-[#7a8296]">
                                      {d.location} · {d.package_lpa}
                                    </p>
                                  </div>
                                  <span className="font-mono text-xs text-[#4cc38a]">
                                    {d.status}
                                  </span>
                                </div>
                              ))}
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* EVIDENCE TAB */}
              {tab === "evidence" && (
                <div className="space-y-6">
                  {role === "student" && (
                    <form
                      onSubmit={async (e) => {
                        e.preventDefault();
                        try {
                          await tenantService.submitEvidence(instId, {
                            kind: evKind,
                            title: evTitle,
                            source_url: evUrl,
                            summary: evSummary,
                            claimed_skills: evSkills
                              .split(",")
                              .map((s) => s.trim())
                              .filter(Boolean),
                          });
                          setEvTitle("");
                          setEvUrl("");
                          setEvSummary("");
                          notify("Evidence submitted and SHA-256 fingerprint recorded.");
                          await refreshAll();
                        } catch (err) {
                          handleError(err);
                        }
                      }}
                      className="rounded-xl border border-[rgba(238,240,245,0.08)] bg-[#11141c] p-6"
                    >
                      <h2 className="text-base font-medium">
                        Submit proof artifact
                      </h2>
                      <div className="mt-4 grid gap-4 sm:grid-cols-2">
                        <div>
                          <label className="block text-xs text-[#a3a9b8]">
                            Artifact type
                          </label>
                          <select
                            value={evKind}
                            onChange={(e) =>
                              setEvKind(
                                e.target.value as EvidenceArtifact["kind"],
                              )
                            }
                            className="mt-1 h-10 w-full rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#07080d] px-3 text-sm"
                          >
                            <option value="repository">Code Repository</option>
                            <option value="project">Project</option>
                            <option value="certificate">Certificate</option>
                            <option value="internship">Internship</option>
                          </select>
                        </div>
                        <div>
                          <label className="block text-xs text-[#a3a9b8]">
                            Title
                          </label>
                          <input
                            required
                            value={evTitle}
                            onChange={(e) => setEvTitle(e.target.value)}
                            placeholder="e.g. Distributed Task Queue in Python"
                            className="mt-1 h-10 w-full rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#07080d] px-3 text-sm"
                          />
                        </div>
                        <div>
                          <label className="block text-xs text-[#a3a9b8]">
                            Source URL
                          </label>
                          <input
                            type="url"
                            value={evUrl}
                            onChange={(e) => setEvUrl(e.target.value)}
                            placeholder="https://github.com/..."
                            className="mt-1 h-10 w-full rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#07080d] px-3 text-sm"
                          />
                        </div>
                        <div>
                          <label className="block text-xs text-[#a3a9b8]">
                            Claimed skills (comma-separated)
                          </label>
                          <input
                            value={evSkills}
                            onChange={(e) => setEvSkills(e.target.value)}
                            className="mt-1 h-10 w-full rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#07080d] px-3 text-sm"
                          />
                        </div>
                        <div className="sm:col-span-2">
                          <label className="block text-xs text-[#a3a9b8]">
                            Technical summary
                          </label>
                          <textarea
                            required
                            rows={2}
                            value={evSummary}
                            onChange={(e) => setEvSummary(e.target.value)}
                            placeholder="Describe architecture, tests, and measurable work."
                            className="mt-1 w-full rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#07080d] p-3 text-sm"
                          />
                        </div>
                      </div>
                      <button
                        type="submit"
                        className="mt-4 h-10 rounded-lg bg-[#eef0f5] px-4 text-sm font-medium text-[#0b0d14] hover:bg-white"
                      >
                        Submit artifact
                      </button>
                    </form>
                  )}

                  <div className="space-y-4">
                    {evidence.map((ev) => (
                      <article
                        key={ev.id}
                        className="rounded-xl border border-[rgba(238,240,245,0.08)] bg-[#11141c] p-5"
                      >
                        <div className="flex flex-wrap items-start justify-between gap-4">
                          <div>
                            <div className="flex items-center gap-2">
                              <GitBranchIcon className="h-4 w-4 text-[#7a8296]" />
                              <h3 className="text-base font-medium text-[#eef0f5]">
                                {ev.title}
                              </h3>
                            </div>
                            <p className="mt-1 font-mono text-xs text-[#7a8296]">
                              {ev.student_name} ({ev.enrollment_number}) ·{" "}
                              {ev.kind} · SHA-256{" "}
                              {ev.sha256_fingerprint.slice(0, 12)}
                            </p>
                          </div>
                          <span
                            className={`rounded-md border px-2.5 py-1 font-mono text-xs ${
                              ev.verification_status === "verified"
                                ? "border-[rgba(76,195,138,0.4)] text-[#4cc38a]"
                                : ev.verification_status === "flagged"
                                  ? "border-[rgba(229,72,77,0.4)] text-[#f28b8d]"
                                  : "border-[rgba(249,115,22,0.4)] text-[#fb923c]"
                            }`}
                          >
                            {ev.verification_status}
                          </span>
                        </div>

                        <p className="mt-3 text-sm text-[#a3a9b8]">
                          {ev.summary}
                        </p>

                        {ev.source_url && (
                          <p className="mt-2 font-mono text-xs text-[#7a8296]">
                            Source: {ev.source_url}
                          </p>
                        )}

                        {ev.ai_analysis_notes?.summary && (
                          <div className="mt-3 rounded-lg border border-[rgba(238,240,245,0.06)] bg-[#07080d] p-3 text-xs text-[#a3a9b8]">
                            <span className="font-mono text-[#fb923c]">
                              LangGraph signal check:
                            </span>{" "}
                            {ev.ai_analysis_notes.summary} (confidence{" "}
                            {ev.ai_analysis_notes.suggested_confidence ?? 0}%)
                          </div>
                        )}

                        <div className="mt-4 flex flex-wrap gap-2">
                          {(role === "student" || isStaff) && (
                            <button
                              type="button"
                              onClick={async () => {
                                try {
                                  await tenantService.analyzeEvidence(
                                    instId,
                                    ev.id,
                                  );
                                  notify("LangGraph evidence analysis complete.");
                                  await refreshAll();
                                } catch (err) {
                                  handleError(err);
                                }
                              }}
                              className="h-8 rounded-md border border-[rgba(238,240,245,0.12)] bg-[#1a1e28] px-3 text-xs font-medium text-[#eef0f5] hover:bg-[#222734]"
                            >
                              Run AI signal check
                            </button>
                          )}

                          {isStaff && (
                            <>
                              <button
                                type="button"
                                onClick={async () => {
                                  try {
                                    await tenantService.verifyEvidence(
                                      instId,
                                      ev.id,
                                      "verified",
                                      "Verified by placement officer.",
                                    );
                                    notify("Evidence verified and skills promoted.");
                                    await refreshAll();
                                  } catch (err) {
                                    handleError(err);
                                  }
                                }}
                                className="h-8 rounded-md bg-[#eef0f5] px-3 text-xs font-medium text-[#0b0d14] hover:bg-white"
                              >
                                Approve & verify
                              </button>
                              <button
                                type="button"
                                onClick={async () => {
                                  try {
                                    await tenantService.verifyEvidence(
                                      instId,
                                      ev.id,
                                      "flagged",
                                      "Needs clearer authorship proof.",
                                    );
                                    notify("Evidence flagged for revision.");
                                    await refreshAll();
                                  } catch (err) {
                                    handleError(err);
                                  }
                                }}
                                className="h-8 rounded-md border border-[rgba(229,72,77,0.4)] px-3 text-xs text-[#f28b8d]"
                              >
                                Flag
                              </button>
                            </>
                          )}
                        </div>
                      </article>
                    ))}
                  </div>
                </div>
              )}

              {/* SKILLS & GAP ANALYSIS TAB */}
              {tab === "skills" && (
                <div className="space-y-6">
                  {role === "student" && (
                    <div className="grid gap-6 lg:grid-cols-2">
                      <form
                        onSubmit={async (e) => {
                          e.preventDefault();
                          try {
                            await tenantService.claimSkill(instId, {
                              skill_name: newSkill,
                              category: newSkillCat,
                              claimed_level: "intermediate",
                            });
                            setNewSkill("");
                            notify("Skill claim added.");
                            await refreshAll();
                          } catch (err) {
                            handleError(err);
                          }
                        }}
                        className="rounded-xl border border-[rgba(238,240,245,0.08)] bg-[#11141c] p-5"
                      >
                        <h2 className="text-base font-medium">Claim a skill</h2>
                        <div className="mt-4 grid gap-3 sm:grid-cols-2">
                          <input
                            required
                            value={newSkill}
                            onChange={(e) => setNewSkill(e.target.value)}
                            placeholder="Skill (e.g. FastAPI)"
                            className="h-10 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#07080d] px-3 text-sm"
                          />
                          <input
                            value={newSkillCat}
                            onChange={(e) => setNewSkillCat(e.target.value)}
                            placeholder="Category"
                            className="h-10 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#07080d] px-3 text-sm"
                          />
                        </div>
                        <button
                          type="submit"
                          className="mt-3 h-9 rounded-lg bg-[#eef0f5] px-4 text-xs font-medium text-[#0b0d14]"
                        >
                          Add skill claim
                        </button>
                      </form>

                      <div className="rounded-xl border border-[rgba(238,240,245,0.08)] bg-[#11141c] p-5">
                        <h2 className="text-base font-medium">
                          Skill-gap & learning path analyzer
                        </h2>
                        <p className="mt-1 text-xs text-[#a3a9b8]">
                          Compare your competencies against an active campus drive
                          via LangGraph.
                        </p>
                        <div className="mt-4 flex flex-wrap gap-2">
                          {drives.map((d) => (
                            <button
                              key={d.id}
                              type="button"
                              onClick={async () => {
                                try {
                                  const res = await tenantService.runSkillGap(
                                    instId,
                                    { drive_id: d.id },
                                  );
                                  setSkillGap(res);
                                } catch (err) {
                                  handleError(err);
                                }
                              }}
                              className="h-9 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#1a1e28] px-3 text-xs font-medium text-[#eef0f5] hover:bg-[#222734]"
                            >
                              Analyze vs {d.company_name}
                            </button>
                          ))}
                        </div>
                      </div>
                    </div>
                  )}

                  {skillGap && (
                    <div className="rounded-xl border border-[rgba(249,115,22,0.3)] bg-[#11141c] p-6">
                      <div className="flex flex-wrap items-center justify-between gap-4">
                        <div>
                          <p className="text-xs text-[#fb923c]">
                            LangGraph Skill-Gap & Learning Path
                          </p>
                          <h3 className="mt-1 text-lg font-medium">
                            {skillGap.target_role}
                          </h3>
                        </div>
                        <span className="font-mono text-2xl font-medium tabular-nums text-[#eef0f5]">
                          {skillGap.readiness_score}% ready
                        </span>
                      </div>

                      <div className="mt-4 grid gap-4 sm:grid-cols-2">
                        <div className="rounded-lg bg-[#07080d] p-4">
                          <p className="text-xs font-medium text-[#4cc38a]">
                            Matched skills
                          </p>
                          <p className="mt-2 font-mono text-xs text-[#eef0f5]">
                            {skillGap.matched_skills.join(", ") || "None yet"}
                          </p>
                        </div>
                        <div className="rounded-lg bg-[#07080d] p-4">
                          <p className="text-xs font-medium text-[#fb923c]">
                            Missing skills (gaps)
                          </p>
                          <p className="mt-2 font-mono text-xs text-[#eef0f5]">
                            {skillGap.missing_skills.join(", ") || "No gaps"}
                          </p>
                        </div>
                      </div>

                      {skillGap.learning_path.length > 0 && (
                        <div className="mt-4 space-y-2">
                          <p className="text-xs font-medium text-[#a3a9b8]">
                            Recommended learning path
                          </p>
                          {skillGap.learning_path.map((step) => (
                            <div
                              key={step.skill}
                              className="rounded-lg border border-[rgba(238,240,245,0.06)] bg-[#07080d] px-4 py-3 text-xs"
                            >
                              <span className="font-mono font-medium text-[#fb923c]">
                                {step.skill}:
                              </span>{" "}
                              <span className="text-[#eef0f5]">
                                {step.milestone}
                              </span>{" "}
                              <span className="text-[#7a8296]">
                                ({step.suggested_check})
                              </span>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}

                  <div className="overflow-hidden rounded-xl border border-[rgba(238,240,245,0.08)] bg-[#11141c]">
                    <div className="divide-y divide-[rgba(238,240,245,0.06)]">
                      {competencies.map((comp) => (
                        <div
                          key={comp.id}
                          className="flex flex-wrap items-center justify-between gap-4 px-5 py-4"
                        >
                          <div>
                            <p className="text-sm font-medium text-[#eef0f5]">
                              {comp.skill_name}
                            </p>
                            <p className="font-mono text-xs text-[#7a8296]">
                              {comp.student_name} · {comp.category} ·{" "}
                              {comp.evidence_count} artifact(s)
                            </p>
                          </div>
                          <div className="flex items-center gap-4">
                            <span className="font-mono text-xs tabular-nums text-[#a3a9b8]">
                              {comp.confidence_score}%
                            </span>
                            <span
                              className={`font-mono text-xs ${
                                comp.verification_state === "verified"
                                  ? "text-[#4cc38a]"
                                  : "text-[#fb923c]"
                              }`}
                            >
                              {comp.verification_state}
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}

              {/* ASSESSMENTS TAB */}
              {tab === "assessments" && (
                <div className="space-y-6">
                  <div className="space-y-4">
                    {assessments.map((ass) => (
                      <div
                        key={ass.id}
                        className="rounded-xl border border-[rgba(238,240,245,0.08)] bg-[#11141c] p-5"
                      >
                        <div className="flex items-center justify-between gap-4">
                          <div className="flex items-center gap-2">
                            <TerminalIcon className="h-4 w-4 text-[#7a8296]" />
                            <h3 className="text-base font-medium">
                              {ass.title}
                            </h3>
                          </div>
                          <span className="font-mono text-xs text-[#fb923c]">
                            {ass.target_skill} · {ass.difficulty}
                          </span>
                        </div>
                        <p className="mt-2 text-sm text-[#a3a9b8]">
                          {ass.prompt_spec}
                        </p>

                        {role === "student" && (
                          <form
                            onSubmit={async (e) => {
                              e.preventDefault();
                              try {
                                await tenantService.submitAttempt(instId, {
                                  assessment_id: ass.id,
                                  submission_url: attemptSubUrl,
                                  submission_notes: attemptNotes,
                                });
                                setAttemptSubUrl("");
                                setAttemptNotes("");
                                notify("Assessment attempt submitted for review.");
                                await refreshAll();
                              } catch (err) {
                                handleError(err);
                              }
                            }}
                            className="mt-4 grid gap-3 border-t border-[rgba(238,240,245,0.06)] pt-4 sm:grid-cols-3"
                          >
                            <input
                              type="url"
                              value={attemptSubUrl}
                              onChange={(e) => setAttemptSubUrl(e.target.value)}
                              placeholder="Submission PR / repo URL"
                              className="h-9 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#07080d] px-3 text-xs"
                            />
                            <input
                              required
                              value={attemptNotes}
                              onChange={(e) => setAttemptNotes(e.target.value)}
                              placeholder="Implementation & test notes"
                              className="h-9 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#07080d] px-3 text-xs"
                            />
                            <button
                              type="submit"
                              className="h-9 rounded-lg bg-[#eef0f5] px-4 text-xs font-medium text-[#0b0d14]"
                            >
                              Submit attempt
                            </button>
                          </form>
                        )}
                      </div>
                    ))}
                  </div>

                  <div className="rounded-xl border border-[rgba(238,240,245,0.08)] bg-[#11141c] p-5">
                    <h3 className="text-base font-medium">Assessment attempts</h3>
                    <div className="mt-4 divide-y divide-[rgba(238,240,245,0.06)]">
                      {attempts.map((att) => (
                        <div
                          key={att.id}
                          className="flex flex-wrap items-center justify-between gap-4 py-3"
                        >
                          <div>
                            <p className="text-sm font-medium">
                              {att.assessment_title} — {att.student_name}
                            </p>
                            <p className="text-xs text-[#a3a9b8]">
                              {att.submission_notes}
                            </p>
                          </div>
                          <div className="flex items-center gap-3">
                            <span className="font-mono text-xs tabular-nums text-[#4cc38a]">
                              {att.status} ({att.score}/100)
                            </span>
                            {isStaff && att.status === "submitted" && (
                              <button
                                type="button"
                                onClick={async () => {
                                  try {
                                    await tenantService.reviewAttempt(
                                      instId,
                                      att.id,
                                      {
                                        status: "passed",
                                        score: 90,
                                        evaluator_notes:
                                          "Verified solution and test assertions.",
                                      },
                                    );
                                    notify("Attempt marked passed.");
                                    await refreshAll();
                                  } catch (err) {
                                    handleError(err);
                                  }
                                }}
                                className="h-8 rounded-md bg-[#eef0f5] px-3 text-xs font-medium text-[#0b0d14]"
                              >
                                Pass (90/100)
                              </button>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}

              {/* PLACEMENTS TAB */}
              {tab === "placements" && (
                <div className="space-y-6">
                  {(isStaff || role === "recruiter") && (
                    <form
                      onSubmit={async (e) => {
                        e.preventDefault();
                        try {
                          await tenantService.createDrive(instId, {
                            company_name: driveCompany,
                            role_title: driveRole,
                            description: "Campus hiring drive",
                            required_skills: driveSkills
                              .split(",")
                              .map((s) => s.trim())
                              .filter(Boolean),
                            min_cgpa: Number(driveCgpa) || 0,
                            location: driveLocation,
                            package_lpa: drivePackage,
                          });
                          setDriveCompany("");
                          setDriveRole("");
                          notify("Placement drive created.");
                          await refreshAll();
                        } catch (err) {
                          handleError(err);
                        }
                      }}
                      className="rounded-xl border border-[rgba(238,240,245,0.08)] bg-[#11141c] p-5"
                    >
                      <h2 className="text-base font-medium">
                        Create placement drive
                      </h2>
                      <div className="mt-4 grid gap-3 sm:grid-cols-3">
                        <input
                          required
                          value={driveCompany}
                          onChange={(e) => setDriveCompany(e.target.value)}
                          placeholder="Company name"
                          className="h-9 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#07080d] px-3 text-xs"
                        />
                        <input
                          required
                          value={driveRole}
                          onChange={(e) => setDriveRole(e.target.value)}
                          placeholder="Role title"
                          className="h-9 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#07080d] px-3 text-xs"
                        />
                        <input
                          value={driveSkills}
                          onChange={(e) => setDriveSkills(e.target.value)}
                          placeholder="Required skills"
                          className="h-9 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#07080d] px-3 text-xs"
                        />
                        <input
                          value={driveCgpa}
                          onChange={(e) => setDriveCgpa(e.target.value)}
                          placeholder="Min CGPA"
                          className="h-9 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#07080d] px-3 text-xs"
                        />
                        <input
                          value={driveLocation}
                          onChange={(e) => setDriveLocation(e.target.value)}
                          placeholder="Location"
                          className="h-9 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#07080d] px-3 text-xs"
                        />
                        <input
                          value={drivePackage}
                          onChange={(e) => setDrivePackage(e.target.value)}
                          placeholder="Package"
                          className="h-9 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#07080d] px-3 text-xs"
                        />
                      </div>
                      <button
                        type="submit"
                        className="mt-3 h-9 rounded-lg bg-[#eef0f5] px-4 text-xs font-medium text-[#0b0d14]"
                      >
                        Publish drive
                      </button>
                    </form>
                  )}

                  <div className="space-y-4">
                    {drives.map((drive) => (
                      <div
                        key={drive.id}
                        className="rounded-xl border border-[rgba(238,240,245,0.08)] bg-[#11141c] p-5"
                      >
                        <div className="flex flex-wrap items-start justify-between gap-4">
                          <div>
                            <h3 className="text-base font-medium">
                              {drive.company_name} — {drive.role_title}
                            </h3>
                            <p className="mt-1 font-mono text-xs text-[#7a8296]">
                              {drive.location} · {drive.package_lpa} · Min CGPA{" "}
                              {drive.min_cgpa} · {drive.applications_count}{" "}
                              applicant(s)
                            </p>
                            <p className="mt-2 font-mono text-xs text-[#a3a9b8]">
                              Skills: {drive.required_skills.join(", ")}
                            </p>
                          </div>

                          <div className="flex gap-2">
                            {role === "student" && drive.status === "open" && (
                              <button
                                type="button"
                                onClick={async () => {
                                  try {
                                    await tenantService.applyToDrive(
                                      instId,
                                      drive.id,
                                    );
                                    notify(`Applied to ${drive.company_name}.`);
                                    await refreshAll();
                                  } catch (err) {
                                    handleError(err);
                                  }
                                }}
                                className="h-9 rounded-lg bg-[#eef0f5] px-4 text-xs font-medium text-[#0b0d14]"
                              >
                                Apply
                              </button>
                            )}
                            {isStaff && (
                              <button
                                type="button"
                                onClick={async () => {
                                  try {
                                    await tenantService.runShortlist(
                                      instId,
                                      drive.id,
                                    );
                                    notify(
                                      "LangGraph advisory scores updated (human sign-off unchanged).",
                                    );
                                    await refreshAll();
                                  } catch (err) {
                                    handleError(err);
                                  }
                                }}
                                className="h-9 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#1a1e28] px-3 text-xs font-medium text-[#eef0f5]"
                              >
                                Run AI advisory shortlist
                              </button>
                            )}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>

                  {/* Applications + Human Approval Gate */}
                  <div className="rounded-xl border border-[rgba(238,240,245,0.08)] bg-[#11141c] p-6">
                    <div className="flex items-center gap-2">
                      <UserCheckIcon className="h-4 w-4 text-[#fb923c]" />
                      <h2 className="text-base font-medium">
                        {role === "recruiter"
                          ? "Officer-approved & consented candidates"
                          : "Drive applications & human approval gate"}
                      </h2>
                    </div>

                    <div className="mt-4 divide-y divide-[rgba(238,240,245,0.06)]">
                      {applications.length === 0 ? (
                        <p className="py-4 text-xs text-[#7a8296]">
                          No applications visible for your role yet.
                        </p>
                      ) : (
                        applications.map((app) => (
                          <div key={app.id} className="space-y-3 py-4">
                            <div className="flex flex-wrap items-center justify-between gap-4">
                              <div>
                                <p className="text-sm font-medium text-[#eef0f5]">
                                  {app.student_name} ({app.enrollment_number})
                                </p>
                                <p className="font-mono text-xs text-[#7a8296]">
                                  {app.drive_title} · CGPA {app.cgpa} · Advisory{" "}
                                  {app.ai_advisory_score}/100
                                </p>
                              </div>
                              <span
                                className={`font-mono text-xs ${
                                  app.human_decision === "approved"
                                    ? "text-[#4cc38a]"
                                    : app.human_decision === "rejected"
                                      ? "text-[#f28b8d]"
                                      : "text-[#fb923c]"
                                }`}
                              >
                                {app.human_decision}
                              </span>
                            </div>

                            {app.decision_reason && (
                              <p className="text-xs text-[#a3a9b8]">
                                Decision rationale ({app.decided_by_email}):{" "}
                                {app.decision_reason}
                              </p>
                            )}

                            {isStaff && (
                              <div className="flex flex-wrap items-center gap-2">
                                <input
                                  value={decisionReasons[app.id] ?? ""}
                                  onChange={(e) =>
                                    setDecisionReasons((prev) => ({
                                      ...prev,
                                      [app.id]: e.target.value,
                                    }))
                                  }
                                  placeholder="Required human decision rationale..."
                                  className="h-8 min-w-[240px] flex-1 rounded-md border border-[rgba(238,240,245,0.12)] bg-[#07080d] px-3 text-xs"
                                />
                                <button
                                  type="button"
                                  onClick={async () => {
                                    try {
                                      await tenantService.decideApplication(
                                        instId,
                                        app.id,
                                        "approved",
                                        decisionReasons[app.id] ||
                                          "Verified competency dossier meets drive bar.",
                                      );
                                      notify("Eligibility approved and logged.");
                                      await refreshAll();
                                    } catch (err) {
                                      handleError(err);
                                    }
                                  }}
                                  className="h-8 rounded-md bg-[#eef0f5] px-3 text-xs font-medium text-[#0b0d14]"
                                >
                                  Approve eligibility
                                </button>
                                <button
                                  type="button"
                                  onClick={async () => {
                                    try {
                                      await tenantService.decideApplication(
                                        instId,
                                        app.id,
                                        "rejected",
                                        decisionReasons[app.id] ||
                                          "Insufficient verified evidence for role.",
                                      );
                                      notify("Eligibility rejected and logged.");
                                      await refreshAll();
                                    } catch (err) {
                                      handleError(err);
                                    }
                                  }}
                                  className="h-8 rounded-md border border-[rgba(229,72,77,0.4)] px-3 text-xs text-[#f28b8d]"
                                >
                                  Reject
                                </button>
                              </div>
                            )}
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                </div>
              )}

              {/* GOVERNANCE & AUDIT TAB */}
              {tab === "governance" && isStaff && (
                <div className="space-y-6">
                  <div className="rounded-xl border border-[rgba(238,240,245,0.08)] bg-[#11141c] p-6">
                    <h2 className="text-base font-medium">
                      Institution memberships
                    </h2>
                    <div className="mt-4 divide-y divide-[rgba(238,240,245,0.06)]">
                      {memberships.map((m) => (
                        <div
                          key={m.id}
                          className="flex flex-wrap items-center justify-between gap-4 py-3"
                        >
                          <div>
                            <p className="text-sm font-medium">
                              {m.user_full_name || m.user_email}
                            </p>
                            <p className="font-mono text-xs text-[#7a8296]">
                              {m.user_email} · {ROLE_LABELS[m.role]} ·{" "}
                              {m.is_active ? "Active" : "Inactive"}
                            </p>
                          </div>
                          {role === "university_admin" && m.user !== user.id && (
                            <button
                              type="button"
                              onClick={async () => {
                                try {
                                  await tenantService.updateMembership(
                                    instId,
                                    m.id,
                                    {
                                      is_active: !m.is_active,
                                      status: !m.is_active ? "active" : "inactive",
                                    } as Partial<InstitutionMembershipRecord>,
                                  );
                                  notify("Membership status updated.");
                                  await refreshAll();
                                } catch (err) {
                                  handleError(err);
                                }
                              }}
                              className="h-8 rounded-md border border-[rgba(238,240,245,0.12)] bg-[#1a1e28] px-3 text-xs"
                            >
                              {m.is_active ? "Deactivate" : "Activate"}
                            </button>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>

                  {auditLedger && (
                    <div className="rounded-xl border border-[rgba(238,240,245,0.08)] bg-[#11141c] p-6">
                      <div className="flex flex-wrap items-center justify-between gap-4">
                        <div className="flex items-center gap-2">
                          <ShieldCheckIcon className="h-4 w-4 text-[#4cc38a]" />
                          <h2 className="text-base font-medium">
                            SHA-256 hash-chained audit ledger
                          </h2>
                        </div>
                        <span className="inline-flex items-center gap-1.5 font-mono text-xs text-[#4cc38a]">
                          <CheckIcon />
                          {auditLedger.chain_valid
                            ? `Chain verified (${auditLedger.event_count} events)`
                            : "Chain mismatch detected"}
                        </span>
                      </div>

                      <div className="mt-4 divide-y divide-[rgba(238,240,245,0.06)]">
                        {auditLedger.events.map((ev) => (
                          <div key={ev.id} className="py-3 text-xs">
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <span className="font-mono font-medium text-[#eef0f5]">
                                {ev.action}
                              </span>
                              <span className="font-mono text-[#7a8296]">
                                {ev.event_hash.slice(0, 16)}…
                              </span>
                            </div>
                            <p className="mt-1 text-[#a3a9b8]">{ev.summary}</p>
                            <p className="mt-0.5 font-mono text-[11px] text-[#7a8296]">
                              Actor: {ev.actor_email || ev.actor_type} · Prev:{" "}
                              {ev.prev_event_hash.slice(0, 12)}…
                            </p>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </>
          )}
        </main>
      </div>
    </div>
  );
}
