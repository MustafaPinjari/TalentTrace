"use client";

import { useCallback, useEffect, useState } from "react";
import {
  CheckCircle2,
  ClipboardCheck,
  Download,
  Flag,
  History,
  RefreshCw,
  ShieldCheck,
  Users,
  XCircle,
} from "lucide-react";

import {
  HorizontalBarChart,
  ReadinessGauge,
  type ChartDatum,
} from "@/components/charts/BrandCharts";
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
  SearchField,
  Select,
} from "@/components/ui/Primitives";
import { EvidenceRevisionsPanel } from "@/features/evidence/EvidenceVaultWorkspace";
import { AchievementBadgesGallery } from "@/features/badges/AchievementBadgesGallery";
import {
  InterviewAndOfferPanel,
  NotificationsPanel,
  ReportsAndBankPanel,
  TpoIntegrityQueuePanel,
} from "@/features/placement/Phase3SharedPanels";
import { TpoStudentManagementPanel } from "@/features/placement/TpoStudentManagementPanel";
import { ApiClientError } from "@/lib/api-client";
import { tenantService } from "@/services/talenttrace";
import type {
  AssessmentAttempt,
  BadgeCollectionResponse,
  DashboardOverviewResponse,
  DriveApplication,
  EvidenceArtifact,
  InstitutionalReportResponse,
  InterviewRound,
  NotificationItem,
  OpsStatusResponse,
  PlacementDrive,
  PlacementOffer,
  PracticalAssessment,
  QuestionBankItem,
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
  const [interviews, setInterviews] = useState<InterviewRound[]>([]);
  const [offers, setOffers] = useState<PlacementOffer[]>([]);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [questionBank, setQuestionBank] = useState<QuestionBankItem[]>([]);
  const [report, setReport] = useState<InstitutionalReportResponse | null>(null);
  const [opsStatus, setOpsStatus] = useState<OpsStatusResponse | null>(null);
  const [badgeCollection, setBadgeCollection] = useState<BadgeCollectionResponse | null>(null);
  const [badgeScope, setBadgeScope] = useState<"core" | "all">("core");

  const [selectedStudentId, setSelectedStudentId] = useState<string>("");
  const [targetRole, setTargetRole] = useState("Backend Engineer");
  const [skillGap, setSkillGap] = useState<SkillGapResult | null>(null);

  const [companyName, setCompanyName] = useState("");
  const [roleTitle, setRoleTitle] = useState("");
  const [driveSkills, setDriveSkills] = useState("Python, Django, PostgreSQL");
  const [minCgpa, setMinCgpa] = useState("7.0");
  const [evSearch, setEvSearch] = useState("");
  const [evStatusFilter, setEvStatusFilter] = useState<string>("");
  const [openRevId, setOpenRevId] = useState<string | null>(null);
  const [reviewNotesById, setReviewNotesById] = useState<Record<string, string>>({});

  const notify = useCallback((msg: string) => {
    setNotice(msg);
    setError(null);
    setTimeout(() => setNotice(null), 4000);
  }, []);

  const fail = useCallback((err: unknown) => {
    setError(err instanceof ApiClientError ? err.message : "Operation failed.");
  }, []);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [
        dash,
        studs,
        evs,
        comps,
        assmts,
        atts,
        drvs,
        apps,
        ivRows,
        offerRows,
        notifRows,
        bankRows,
        repRes,
        opsRes,
        badgeColRes,
      ] = await Promise.all([
        tenantService.getDashboard(instId),
        tenantService.listStudents(instId),
        tenantService.listEvidence(instId),
        tenantService.listCompetencies(instId),
        tenantService.listAssessments(instId),
        tenantService.listAttempts(instId),
        tenantService.listDrives(instId),
        tenantService.listApplications(instId),
        tenantService.listInterviews(instId).catch(() => []),
        tenantService.listOffers(instId).catch(() => []),
        tenantService.listNotifications(instId).catch(() => []),
        tenantService.listQuestionBank(instId).catch(() => []),
        tenantService.getReports(instId, "summary").catch(() => null),
        tenantService.getOpsStatus(instId).catch(() => null),
        tenantService
          .getBadgeCollection(instId, {
            student_id: selectedStudentId || undefined,
            scope: badgeScope,
          })
          .catch(() => null),
      ]);
      setOverview(dash);
      setStudents(studs);
      const effectiveStudId = selectedStudentId || (studs.length ? studs[0].id : "");
      if (studs.length && !selectedStudentId) {
        setSelectedStudentId(studs[0].id);
      }
      setEvidence(evs);
      setCompetencies(comps);
      setAssessments(assmts);
      setAttempts(atts);
      setDrives(drvs);
      setApplications(apps);
      setInterviews(ivRows);
      setOffers(offerRows);
      setNotifications(notifRows);
      setQuestionBank(bankRows);
      setReport(repRes);
      setOpsStatus(opsRes);
      if (badgeColRes) {
        setBadgeCollection(badgeColRes);
      } else if (effectiveStudId) {
        tenantService
          .getBadgeCollection(instId, { student_id: effectiveStudId, scope: badgeScope })
          .then(setBadgeCollection)
          .catch(() => null);
      }
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Failed to load TPO dashboard.");
    } finally {
      setLoading(false);
    }
  }, [instId, selectedStudentId, badgeScope]);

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
  const filteredEvidence = evidence.filter((ev) => {
    if (evStatusFilter && ev.verification_status !== evStatusFilter) return false;
    if (evSearch.trim()) {
      const q = evSearch.trim().toLowerCase();
      return (
        ev.title.toLowerCase().includes(q) ||
        ev.student_name.toLowerCase().includes(q) ||
        ev.enrollment_number.toLowerCase().includes(q)
      );
    }
    return true;
  });

  const evidenceQueueChart: ChartDatum[] = evidence.length
    ? [
        {
          label: "Submitted",
          value: evidence.filter((e) => e.verification_status === "submitted").length,
          color: "yellow",
        },
        {
          label: "AI Analyzed",
          value: evidence.filter((e) => e.verification_status === "analyzed").length,
          color: "lavender",
        },
        {
          label: "Verified",
          value: evidence.filter((e) => e.verification_status === "verified").length,
          color: "green",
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

  const drivePipelineChart: ChartDatum[] = applications.length
    ? [
        {
          label: "Pending Human Approval",
          value: applications.filter((a) => a.human_decision === "pending").length,
          color: "yellow",
        },
        {
          label: "Officer Approved",
          value: applications.filter((a) => a.human_decision === "approved").length,
          color: "green",
        },
        {
          label: "Rejected",
          value: applications.filter((a) => a.human_decision === "rejected").length,
          color: "coral",
        },
      ]
    : [];

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-4 border-b border-[#e2dfd7] pb-5">
        <div>
          <Badge tone="yellow">TRAINING &amp; PLACEMENT OFFICER WORKSPACE</Badge>
          <h1 className="mt-2 text-2xl font-bold tracking-tight text-[#151313] sm:text-3xl">
            {membership.institution_name}
          </h1>
        </div>
        <Button variant="secondary" size="sm" onClick={() => void refresh()}>
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh Queues
        </Button>
      </header>

      {error ? <InlineAlert tone="error" message={error} onDismiss={() => setError(null)} /> : null}
      {notice ? (
        <InlineAlert tone="success" message={notice} onDismiss={() => setNotice(null)} />
      ) : null}

      {loading ? <DashboardLoadingSkeleton /> : null}

      {activeTab === "overview" && !loading ? (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard
              label="Institutional Students"
              value={String(metrics.students_total ?? students.length)}
              hint={`${metrics.students_consented ?? 0} recruiter-consented`}
              icon={<Users className="h-4 w-4 text-[#ff5734]" />}
            />
            <StatCard
              label="Pending Evidence Review"
              value={String(metrics.evidence_pending_review ?? 0)}
              tone="yellow"
              icon={<ClipboardCheck className="h-4 w-4" />}
            />
            <StatCard
              label="Pending Placement Decisions"
              value={String(metrics.applications_pending_decision ?? 0)}
              hint={`${metrics.applications_approved ?? 0} human-approved`}
              tone="lavender"
            />
            <StatCard
              label="Audit Chain"
              value={metrics.audit_chain_valid ? "Valid" : "Attention"}
              hint={`${metrics.audit_event_count ?? 0} chained events`}
              icon={<ShieldCheck className="h-4 w-4 text-[#146c43]" />}
            />
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <Panel
              title="Evidence Review Funnel"
              subtitle="Live institutional distribution of submitted proof artifacts."
            >
              <HorizontalBarChart data={evidenceQueueChart} />
            </Panel>
            <Panel
              title="Eligibility Decision Breakdown"
              subtitle="Human-in-the-loop placement outcomes across active drives."
            >
              <HorizontalBarChart data={drivePipelineChart} />
            </Panel>
          </div>

          <ModuleStatusList items={overview?.module_statuses ?? []} />
        </div>
      ) : null}

      {activeTab === "students" ? (
        <TpoStudentManagementPanel
          instId={instId}
          competencies={competencies}
          onParentRefresh={refresh}
          onNotify={notify}
          onFail={fail}
        />
      ) : null}

      {activeTab === "evidence_review" ? (
        <Panel
          title="Evidence Verification Queue"
          subtitle="Inspect uploaded proof bundles, compare versions, and issue human verification decisions. AI signals remain advisory."
        >
          <div className="mb-5 grid gap-2.5 sm:grid-cols-3">
            <SearchField
              value={evSearch}
              onChange={setEvSearch}
              placeholder="Filter by title, student, or enrollment..."
              className="sm:col-span-2"
            />
            <Select
              value={evStatusFilter}
              onChange={(e) => setEvStatusFilter(e.target.value)}
            >
              <option value="">All verification states</option>
              <option value="submitted">Submitted</option>
              <option value="analyzed">Analyzed</option>
              <option value="flagged">Flagged</option>
              <option value="verified">Verified</option>
              <option value="rejected">Rejected</option>
            </Select>
          </div>
          <div className="space-y-4">
            {filteredEvidence.map((ev) => {
              const noteDraft = reviewNotesById[ev.id] ?? "";
              return (
                <div
                  key={ev.id}
                  className="rounded-2xl border border-[#e2dfd7] bg-[#f7f7f5] p-4 sm:p-5"
                >
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <p className="text-base font-semibold text-[#151313]">{ev.title}</p>
                        <Badge tone="lavender">v{ev.version}</Badge>
                      </div>
                      <p className="mt-1 font-mono text-xs text-[#6e6a68]">
                        {ev.student_name} ({ev.enrollment_number}) · {ev.kind}
                        {ev.file_sha256 ? ` · file:${ev.file_sha256.slice(0, 12)}` : ""}
                      </p>
                    </div>
                    <div className="flex flex-wrap items-center gap-2">
                      {ev.has_attachment ? (
                        <Button
                          size="sm"
                          variant="secondary"
                          onClick={async () => {
                            try {
                              await tenantService.downloadEvidenceAttachment(
                                instId,
                                ev.id,
                                undefined,
                                ev.original_filename || "evidence_attachment",
                              );
                            } catch (err) {
                              fail(err);
                            }
                          }}
                        >
                          <Download className="h-3.5 w-3.5" />
                          Download ({ev.original_filename || "file"})
                        </Button>
                      ) : null}
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() =>
                          setOpenRevId((curr) => (curr === ev.id ? null : ev.id))
                        }
                      >
                        <History className="h-3.5 w-3.5" />
                        {openRevId === ev.id ? "Hide History" : "Revisions"}
                      </Button>
                      <StatusBadge
                        tone={
                          ev.verification_status === "verified"
                            ? "success"
                            : ev.verification_status === "flagged" ||
                                ev.verification_status === "rejected"
                              ? "danger"
                              : ev.verification_status === "analyzed"
                                ? "info"
                                : "warning"
                        }
                      >
                        {ev.verification_status}
                      </StatusBadge>
                    </div>
                  </div>
                  <p className="mt-2.5 text-sm text-[#4a4746]">{ev.summary}</p>
                  <div className="mt-4 flex flex-wrap items-center gap-2.5">
                    <Input
                      value={noteDraft}
                      onChange={(e) =>
                        setReviewNotesById((prev) => ({
                          ...prev,
                          [ev.id]: e.target.value,
                        }))
                      }
                      placeholder="Optional officer review note / rejection reason..."
                      className="h-9 min-w-[220px] flex-1"
                    />
                    <Button
                      size="sm"
                      variant="primary"
                      onClick={async () => {
                        try {
                          await tenantService.verifyEvidence(
                            instId,
                            ev.id,
                            "verified",
                            noteDraft || "Officer verified",
                          );
                          await refresh();
                          notify(`Verified ${ev.title}.`);
                        } catch (err) {
                          fail(err);
                        }
                      }}
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      Verify Artifact
                    </Button>
                    <Button
                      size="sm"
                      variant="secondary"
                      onClick={async () => {
                        try {
                          await tenantService.verifyEvidence(
                            instId,
                            ev.id,
                            "flagged",
                            noteDraft || "Needs revision",
                            noteDraft || "Needs additional evidence or benchmark output",
                          );
                          await refresh();
                          notify(`Flagged ${ev.title}.`);
                        } catch (err) {
                          fail(err);
                        }
                      }}
                    >
                      <Flag className="h-3.5 w-3.5" />
                      Flag Artifact
                    </Button>
                    <Button
                      size="sm"
                      variant="danger"
                      onClick={async () => {
                        try {
                          await tenantService.verifyEvidence(
                            instId,
                            ev.id,
                            "rejected",
                            noteDraft || "Rejected during officer review",
                            noteDraft || "Artifact does not substantiate claimed skills.",
                          );
                          await refresh();
                          notify(`Rejected ${ev.title}.`);
                        } catch (err) {
                          fail(err);
                        }
                      }}
                    >
                      <XCircle className="h-3.5 w-3.5" />
                      Reject Artifact
                    </Button>
                  </div>
                  {openRevId === ev.id ? (
                    <EvidenceRevisionsPanel instId={instId} evidenceId={ev.id} onFail={fail} />
                  ) : null}
                </div>
              );
            })}
            {!filteredEvidence.length ? (
              <EmptyState
                title="No matching evidence artifacts"
                description="All submitted artifacts matching your filter have been processed."
              />
            ) : null}
          </div>
        </Panel>
      ) : null}

      {activeTab === "competency_review" ? (
        <div className="space-y-6">
          <Panel
            title="Institutional Skill-Gap Analytics"
            subtitle="Run targeted skill-gap analysis for an enrolled student against industry benchmarks."
          >
            <div className="flex flex-wrap gap-3">
              <Select
                value={selectedStudentId}
                onChange={(e) => setSelectedStudentId(e.target.value)}
                className="w-auto min-w-[240px]"
              >
                {students.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.full_name} ({s.enrollment_number})
                  </option>
                ))}
              </Select>
              <Input
                value={targetRole}
                onChange={(e) => setTargetRole(e.target.value)}
                className="flex-1 min-w-[200px]"
              />
              <Button
                variant="primary"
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
              >
                Evaluate Student Readiness
              </Button>
            </div>
            {skillGap ? (
              <div className="mt-5 space-y-4 rounded-2xl border-2 border-[#151313] bg-[#f7f7f5] p-5 text-xs">
                <ReadinessGauge
                  score={skillGap.readiness_score}
                  label={`${skillGap.target_role} — Readiness ${skillGap.readiness_score}%`}
                  sublabel="Verified skills matched against role baseline"
                />
                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="rounded-xl border border-[#8dd9b0] bg-[#dcf7e8] p-3">
                    <p className="font-semibold text-[#146c43]">
                      Matched: {skillGap.matched_skills.join(", ") || "None"}
                    </p>
                  </div>
                  <div className="rounded-xl border border-[#ffb19e] bg-[#ffe8e2] p-3">
                    <p className="font-semibold text-[#a6290e]">
                      Missing: {skillGap.missing_skills.join(", ") || "None"}
                    </p>
                  </div>
                </div>
              </div>
            ) : null}
          </Panel>

          <Panel
            title="Human Verification & Appeal Queue"
            subtitle="Certificates and AI inferences never auto-verify skills. Approve or reassess evaluated student competencies below."
          >
            {competencies.length ? (
              <div className="space-y-3">
                {competencies.map((comp) => (
                  <div
                    key={comp.id}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#e2dfd7] bg-[#f7f7f5] p-4"
                  >
                    <div>
                      <p className="text-sm font-bold text-[#151313]">
                        {comp.skill_name} · {comp.student_name ?? comp.enrollment_number}
                      </p>
                      <p className="text-xs text-[#4a4746]">
                        State: <strong>{comp.verification_state}</strong> · Confidence:{" "}
                        {comp.confidence_score}% · Appeal: {comp.appeal_status ?? "none"}
                      </p>
                      {comp.appeal_notes ? (
                        <p className="mt-1 text-xs text-[#a6290e]">Appeal: {comp.appeal_notes}</p>
                      ) : null}
                    </div>
                    <div className="flex flex-wrap gap-2">
                      {["pending_human_approval", "assessed", "failed", "appeal_requested"].includes(
                        comp.verification_state,
                      ) || comp.appeal_status === "requested" ? (
                        <>
                          <Button
                            size="sm"
                            variant="primary"
                            onClick={async () => {
                              try {
                                await tenantService.reviewCompetency(instId, comp.id, {
                                  verification_state: "verified",
                                  confidence_score: Math.max(comp.confidence_score, 85),
                                  rationale: "Approved by T&P Officer",
                                });
                                await refresh();
                                notify(`Verified competency ${comp.skill_name}.`);
                              } catch (err) {
                                fail(err);
                              }
                            }}
                          >
                            Verify Skill
                          </Button>
                          <Button
                            size="sm"
                            variant="secondary"
                            onClick={async () => {
                              try {
                                await tenantService.reviewCompetency(instId, comp.id, {
                                  verification_state: "reassessment_required",
                                  rationale: "Officer requested fresh practical evaluation",
                                });
                                await refresh();
                                notify(`Requested reassessment for ${comp.skill_name}.`);
                              } catch (err) {
                                fail(err);
                              }
                            }}
                          >
                            Require Reassessment
                          </Button>
                        </>
                      ) : (
                        <StatusBadge tone={comp.verification_state === "verified" ? "success" : "neutral"}>
                          {comp.verification_state}
                        </StatusBadge>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <EmptyState title="No competencies queued" description="Declared and assessed student competencies will appear here." />
            )}
          </Panel>

          <AchievementBadgesGallery
            instId={instId}
            role="tp_officer"
            collection={badgeCollection}
            students={students}
            selectedStudentId={selectedStudentId}
            onSelectStudent={setSelectedStudentId}
            scope={badgeScope}
            onScopeChange={setBadgeScope}
            onRefresh={refresh}
            onNotify={notify}
            onFail={fail}
          />
        </div>
      ) : null}

      {activeTab === "assessments" ? (
        <div className="space-y-6">
          <TpoIntegrityQueuePanel
            instId={instId}
            attempts={attempts}
            onRefresh={refresh}
            onNotify={notify}
            onFail={fail}
          />
          <Panel
            title="Practical Assessment Evaluation"
            subtitle={`${assessments.length} active assessment(s). Grade student submissions below.`}
          >
          <div className="space-y-3">
            {attempts.map((att) => (
              <div
                key={att.id}
                className="rounded-2xl border border-[#e2dfd7] bg-[#f7f7f5] p-4"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="text-sm font-semibold text-[#151313]">
                    {att.assessment_title} — {att.student_name} ({att.enrollment_number})
                  </p>
                  <StatusBadge tone={att.status === "passed" ? "success" : "warning"}>
                    {att.status} ({att.score}/100)
                  </StatusBadge>
                </div>
                <p className="mt-1.5 text-xs text-[#4a4746]">{att.submission_notes}</p>
                <div className="mt-3 flex flex-wrap gap-2">
                  <Button
                    size="sm"
                    variant="primary"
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
                  >
                    Mark Passed (88)
                  </Button>
                  <Button
                    size="sm"
                    variant="danger"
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
                  >
                    Needs Work (45)
                  </Button>
                </div>
              </div>
            ))}
            {!attempts.length ? (
              <EmptyState
                title="No assessment attempts submitted"
                description="Student submissions for active practical challenges will appear here for grading."
              />
            ) : null}
          </div>
        </Panel>
        </div>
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
              <Input
                required
                value={companyName}
                onChange={(e) => setCompanyName(e.target.value)}
                placeholder="Company name"
              />
              <Input
                required
                value={roleTitle}
                onChange={(e) => setRoleTitle(e.target.value)}
                placeholder="Role title"
              />
              <Input
                value={driveSkills}
                onChange={(e) => setDriveSkills(e.target.value)}
                placeholder="Required skills"
              />
              <Input
                value={minCgpa}
                onChange={(e) => setMinCgpa(e.target.value)}
                placeholder="Min CGPA"
              />
              <div className="sm:col-span-2">
                <Button type="submit" variant="primary" size="sm">
                  Publish Drive
                </Button>
              </div>
            </form>
          </Panel>

          <Panel title="Active Campus Drives">
            <div className="space-y-3">
              {drives.map((d) => (
                <div
                  key={d.id}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#e2dfd7] bg-[#f7f7f5] p-4"
                >
                  <div>
                    <p className="text-sm font-bold text-[#151313]">
                      {d.company_name} — {d.role_title}
                    </p>
                    <p className="tt-tabular font-mono text-xs text-[#6e6a68]">
                      {d.applications_count} applicants · Min CGPA {d.min_cgpa}
                    </p>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <StatusBadge tone={d.status === "open" ? "success" : "neutral"}>
                      {d.status}
                    </StatusBadge>
                    <Button
                      size="sm"
                      variant="lavender"
                      onClick={async () => {
                        try {
                          await tenantService.runShortlist(instId, d.id);
                          await refresh();
                          notify(
                            "Computed advisory shortlist scores (Human approval still required).",
                          );
                        } catch (err) {
                          fail(err);
                        }
                      }}
                    >
                      Run Advisory Shortlist
                    </Button>
                    <Button
                      size="sm"
                      variant="secondary"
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
                    >
                      {d.status === "open" ? "Close" : "Reopen"}
                    </Button>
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
                className="rounded-2xl border border-[#e2dfd7] bg-[#f7f7f5] p-4"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="text-sm font-bold text-[#151313]">
                      {app.student_name} ({app.enrollment_number}) → {app.drive_title}
                    </p>
                    <p className="tt-tabular font-mono text-xs text-[#6e6a68]">
                      Advisory Score: {app.ai_advisory_score}% · CGPA {app.cgpa}
                    </p>
                  </div>
                  <StatusBadge
                    tone={
                      app.human_decision === "approved"
                        ? "success"
                        : app.human_decision === "rejected"
                          ? "danger"
                          : "warning"
                    }
                  >
                    {app.human_decision}
                  </StatusBadge>
                </div>
                <div className="mt-3 flex flex-wrap gap-2">
                  <Button
                    size="sm"
                    variant="primary"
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
                  >
                    Approve Candidate
                  </Button>
                  <Button
                    size="sm"
                    variant="danger"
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
                  >
                    Reject Candidate
                  </Button>
                </div>
              </div>
            ))}
            {!applications.length ? (
              <EmptyState
                title="No applications queued for decision"
                description="Student drive applications awaiting human-in-the-loop sign-off will appear here."
              />
            ) : null}
          </div>
        </Panel>
      ) : null}

      {activeTab === "interviews" ? (
        <InterviewAndOfferPanel
          instId={instId}
          role="tp_officer"
          applications={applications}
          interviews={interviews}
          offers={offers}
          onRefresh={refresh}
          onNotify={notify}
          onFail={fail}
        />
      ) : null}

      {activeTab === "reports" ? (
        <div className="space-y-6">
          <ReportsAndBankPanel
            instId={instId}
            report={report}
            questionBank={questionBank}
            opsStatus={opsStatus}
            showBankAndOps={true}
            onReportTypeChange={async (nextType) => {
              try {
                setReport(await tenantService.getReports(instId, nextType));
              } catch (err) {
                fail(err);
              }
            }}
            onRefresh={refresh}
            onNotify={notify}
            onFail={fail}
          />
          <NotificationsPanel
            instId={instId}
            notifications={notifications}
            onRefresh={refresh}
            onFail={fail}
          />
        </div>
      ) : null}
    </div>
  );
}
