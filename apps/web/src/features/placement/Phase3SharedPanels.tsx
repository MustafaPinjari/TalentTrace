"use client";

import { useState } from "react";
import {
  Bell,
  CalendarClock,
  CheckCircle2,
  Download,
  FileSpreadsheet,
  Gift,
  RefreshCw,
  ShieldAlert,
  Sparkles,
} from "lucide-react";

import { Panel, StatCard, StatusBadge } from "@/components/shared/DashboardWidgets";
import { Badge, Button, EmptyState, InlineAlert, Input, Select } from "@/components/ui/Primitives";
import { tenantService } from "@/services/talenttrace";
import type {
  AssessmentAttempt,
  DriveApplication,
  InstitutionalReportResponse,
  InterviewRound,
  MembershipRole,
  NotificationItem,
  OpsStatusResponse,
  PlacementOffer,
  QuestionBankItem,
} from "@/types/domain";

export function NotificationsPanel({
  instId,
  notifications,
  onRefresh,
  onFail,
}: {
  instId: string;
  notifications: NotificationItem[];
  onRefresh: () => Promise<void>;
  onFail: (err: unknown) => void;
}) {
  return (
    <Panel
      title="Notifications Feed"
      subtitle="Real-time institutional updates for assignments, verification reviews, interviews, and offers."
      action={<Badge tone="lavender">{notifications.filter((n) => !n.is_read).length} Unread</Badge>}
    >
      {notifications.length === 0 ? (
        <EmptyState
          title="No notifications yet"
          description="Verification, interview, and offer notifications appear here automatically."
        />
      ) : (
        <div className="space-y-3">
          {notifications.map((n) => (
            <div
              key={n.id}
              className={`flex flex-wrap items-center justify-between gap-3 rounded-xl border p-4 ${
                n.is_read
                  ? "border-[#e3dfd6] bg-white"
                  : "border-[#151313] bg-[#f2eafe]"
              }`}
            >
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <Bell className="h-4 w-4 text-[#ff5734]" />
                  <p className="font-bold text-[#151313]">{n.title}</p>
                  <Badge tone="neutral">{n.category}</Badge>
                </div>
                <p className="mt-1 text-sm text-[#4a4746]">{n.body}</p>
              </div>
              {!n.is_read ? (
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={async () => {
                    try {
                      await tenantService.markNotificationRead(instId, n.id);
                      await onRefresh();
                    } catch (err) {
                      onFail(err);
                    }
                  }}
                >
                  Mark Read
                </Button>
              ) : (
                <Badge tone="success">Read</Badge>
              )}
            </div>
          ))}
        </div>
      )}
    </Panel>
  );
}

export function InterviewAndOfferPanel({
  instId,
  role,
  applications,
  interviews,
  offers,
  onRefresh,
  onNotify,
  onFail,
}: {
  instId: string;
  role: MembershipRole;
  applications: DriveApplication[];
  interviews: InterviewRound[];
  offers: PlacementOffer[];
  onRefresh: () => Promise<void>;
  onNotify: (msg: string) => void;
  onFail: (err: unknown) => void;
}) {
  const approvedApps = applications.filter((a) => a.human_decision === "approved");
  const [selectedAppId, setSelectedAppId] = useState(approvedApps[0]?.id ?? "");
  const [stage, setStage] = useState("technical");
  const [interviewerName, setInterviewerName] = useState("Campus Panel Lead");
  const [locationOrLink, setLocationOrLink] = useState("Meet Room / Virtual");
  const [offerLpa, setOfferLpa] = useState("15 LPA");
  const [offerDetails, setOfferDetails] = useState("Full-time graduate software engineering role");
  const [feedbackByIv, setFeedbackByIv] = useState<Record<string, string>>({});
  const [busyKey, setBusyKey] = useState<string | null>(null);

  const canManage = role === "tp_officer" || role === "recruiter";

  async function runBusy(key: string, fn: () => Promise<void>) {
    if (busyKey) return;
    setBusyKey(key);
    try {
      await fn();
    } catch (err) {
      onFail(err);
    } finally {
      setBusyKey(null);
    }
  }

  return (
    <div className="space-y-6">
      {canManage ? (
        <div className="grid gap-6 lg:grid-cols-2">
          <Panel
            title="Schedule Interview Round"
            subtitle="Only T&P Officer-approved applications can be scheduled for multi-round interviews."
          >
            {approvedApps.length === 0 ? (
              <InlineAlert
                tone="info"
                message="No T&P-approved applications available yet. Approve candidates in Eligibility & Decisions first."
              />
            ) : (
              <div className="space-y-3">
                <Select
                  value={selectedAppId || approvedApps[0]?.id}
                  onChange={(e) => setSelectedAppId(e.target.value)}
                >
                  {approvedApps.map((app) => (
                    <option key={app.id} value={app.id}>
                      {app.student_name} — {app.drive_title}
                    </option>
                  ))}
                </Select>
                <div className="grid gap-3 sm:grid-cols-2">
                  <Select value={stage} onChange={(e) => setStage(e.target.value)}>
                    <option value="technical">Technical Round</option>
                    <option value="system_design">System Design</option>
                    <option value="behavioral">Behavioral</option>
                    <option value="hr">HR / Final</option>
                  </Select>
                  <Input
                    value={interviewerName}
                    onChange={(e) => setInterviewerName(e.target.value)}
                    placeholder="Interviewer Name"
                  />
                </div>
                <Input
                  value={locationOrLink}
                  onChange={(e) => setLocationOrLink(e.target.value)}
                  placeholder="Room or Meeting URL"
                />
                <Button
                  size="sm"
                  disabled={busyKey !== null}
                  onClick={() =>
                    void runBusy("schedule-iv", async () => {
                      const targetApp = selectedAppId || approvedApps[0]?.id;
                      if (!targetApp) return;
                      await tenantService.scheduleInterview(instId, {
                        application_id: targetApp,
                        round_number: interviews.filter((i) => i.application === targetApp).length + 1,
                        stage,
                        scheduled_at: new Date(Date.now() + 86_400_000).toISOString(),
                        interviewer_name: interviewerName,
                        location_or_link: locationOrLink,
                      });
                      onNotify("Interview round scheduled and candidate notified.");
                      await onRefresh();
                    })
                  }
                >
                  <CalendarClock className="h-4 w-4" />
                  {busyKey === "schedule-iv" ? "Scheduling..." : "Schedule Next Round"}
                </Button>
              </div>
            )}
          </Panel>

          <Panel
            title="Issue Confidential Offer"
            subtitle="Recruiter offers require T&P Officer release approval; student acceptance marks standing as Placed."
          >
            {approvedApps.length === 0 ? (
              <InlineAlert
                tone="info"
                message="Approved candidate applications are required before creating placement offers."
              />
            ) : (
              <div className="space-y-3">
                <Select
                  value={selectedAppId || approvedApps[0]?.id}
                  onChange={(e) => setSelectedAppId(e.target.value)}
                >
                  {approvedApps.map((app) => (
                    <option key={app.id} value={app.id}>
                      {app.student_name} — {app.drive_title}
                    </option>
                  ))}
                </Select>
                <Input
                  value={offerLpa}
                  onChange={(e) => setOfferLpa(e.target.value)}
                  placeholder="Compensation (e.g. 16 LPA)"
                />
                <Input
                  value={offerDetails}
                  onChange={(e) => setOfferDetails(e.target.value)}
                  placeholder="Confidential compensation breakdown"
                />
                <Button
                  size="sm"
                  variant="ink"
                  disabled={busyKey !== null}
                  onClick={() =>
                    void runBusy("create-offer", async () => {
                      const targetApp = selectedAppId || approvedApps[0]?.id;
                      if (!targetApp) return;
                      await tenantService.createOffer(instId, {
                        application_id: targetApp,
                        compensation_lpa: offerLpa,
                        compensation_details: offerDetails,
                      });
                      onNotify("Placement offer recorded in institutional workflow.");
                      await onRefresh();
                    })
                  }
                >
                  <Gift className="h-4 w-4" />
                  {busyKey === "create-offer" ? "Creating..." : "Create Offer"}
                </Button>
              </div>
            )}
          </Panel>
        </div>
      ) : null}

      {/* Interview Rounds List */}
      <Panel title="Interview Pipeline Rounds" subtitle="Multi-round schedule, feedback, and technical scores.">
        {interviews.length === 0 ? (
          <EmptyState
            title="No interviews scheduled yet"
            description="Scheduled candidate interview rounds and evaluation feedback will appear here."
          />
        ) : (
          <div className="space-y-3">
            {interviews.map((iv) => (
              <div key={iv.id} className="rounded-xl border border-[#d8d4ca] bg-[#f7f7f5] p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="font-bold text-[#151313]">
                      Round {iv.round_number} ({iv.stage}) · {iv.student_name} — {iv.company_name}
                    </p>
                    <p className="text-xs text-[#4a4746]">
                      Interviewer: {iv.interviewer_name} · {iv.location_or_link || "TBD"} · Rec:{" "}
                      <strong>{iv.recommendation}</strong>
                      {iv.technical_score !== null ? ` · Score ${iv.technical_score}/100` : ""}
                    </p>
                  </div>
                  <StatusBadge tone={iv.status === "completed" ? "success" : "lavender"}>
                    {iv.status}
                  </StatusBadge>
                </div>
                {iv.feedback ? (
                  <p className="mt-2 text-xs text-[#4a4746]">Feedback: {iv.feedback}</p>
                ) : null}
                {canManage && iv.status !== "completed" && iv.status !== "cancelled" ? (
                  <div className="mt-3 flex flex-wrap gap-2">
                    <Input
                      value={feedbackByIv[iv.id] ?? ""}
                      onChange={(e) =>
                        setFeedbackByIv((prev) => ({ ...prev, [iv.id]: e.target.value }))
                      }
                      placeholder="Technical evaluation notes..."
                    />
                    <Button
                      size="sm"
                      disabled={busyKey !== null}
                      onClick={() =>
                        void runBusy(`complete-iv-${iv.id}`, async () => {
                          await tenantService.updateInterview(instId, iv.id, {
                            status: "completed",
                            technical_score: 88,
                            recommendation: "yes",
                            feedback:
                              feedbackByIv[iv.id] || "Strong architectural & SQL/RBAC explanation.",
                          });
                          onNotify("Interview feedback saved.");
                          await onRefresh();
                        })
                      }
                    >
                      Complete &amp; Score (88/100)
                    </Button>
                    <Button
                      size="sm"
                      variant="secondary"
                      disabled={busyKey !== null}
                      onClick={() =>
                        void runBusy(`resched-iv-${iv.id}`, async () => {
                          await tenantService.updateInterview(instId, iv.id, {
                            status: "rescheduled",
                            scheduled_at: new Date(Date.now() + 2 * 86_400_000).toISOString(),
                          });
                          onNotify("Interview rescheduled (+48h) and candidate notified.");
                          await onRefresh();
                        })
                      }
                    >
                      Reschedule (+48h)
                    </Button>
                    <Button
                      size="sm"
                      variant="secondary"
                      disabled={busyKey !== null}
                      onClick={() =>
                        void runBusy(`cancel-iv-${iv.id}`, async () => {
                          await tenantService.updateInterview(instId, iv.id, {
                            status: "cancelled",
                          });
                          onNotify("Interview cancelled.");
                          await onRefresh();
                        })
                      }
                    >
                      Cancel
                    </Button>
                  </div>
                ) : null}
              </div>
            ))}
          </div>
        )}
      </Panel>

      {/* Offers List */}
      <Panel title="Placement Offers & Outcomes" subtitle="Protected offer lifecycle with T&P approval gate and candidate response.">
        {offers.length === 0 ? (
          <EmptyState
            title="No offers recorded yet"
            description="Released and pending placement offers appear here with role-based confidentiality."
          />
        ) : (
          <div className="space-y-3">
            {offers.map((offer) => (
              <div key={offer.id} className="rounded-xl border-[1.5px] border-[#151313] bg-white p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="font-bold text-[#151313]">
                      {offer.company_name} — {offer.role_title} ({offer.compensation_lpa})
                    </p>
                    <p className="text-xs text-[#4a4746]">
                      Candidate: {offer.student_name} ({offer.enrollment_number}) ·{" "}
                      {offer.compensation_details}
                    </p>
                  </div>
                  <StatusBadge
                    tone={
                      offer.status === "accepted"
                        ? "success"
                        : offer.status === "rejected" || offer.status === "withdrawn"
                        ? "danger"
                        : "yellow"
                    }
                  >
                    {offer.status}
                  </StatusBadge>
                </div>
                <div className="mt-3 flex flex-wrap gap-2">
                  {role === "tp_officer" && offer.status === "pending_approval" ? (
                    <Button
                      size="sm"
                      disabled={busyKey !== null}
                      onClick={() =>
                        void runBusy(`rel-${offer.id}`, async () => {
                          await tenantService.actionOffer(
                            instId,
                            offer.id,
                            "approve_and_release",
                            "Released by T&P Officer",
                          );
                          onNotify("Offer approved & released to student.");
                          await onRefresh();
                        })
                      }
                    >
                      Approve &amp; Release
                    </Button>
                  ) : null}
                  {role === "student" && offer.status === "released" ? (
                    <>
                      <Button
                        size="sm"
                        disabled={busyKey !== null}
                        onClick={() =>
                          void runBusy(`acc-${offer.id}`, async () => {
                            await tenantService.actionOffer(instId, offer.id, "accept", "Accepted!");
                            onNotify("Offer accepted — standing updated to Placed.");
                            await onRefresh();
                          })
                        }
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        Accept Offer
                      </Button>
                      <Button
                        size="sm"
                        variant="secondary"
                        disabled={busyKey !== null}
                        onClick={() =>
                          void runBusy(`rej-${offer.id}`, async () => {
                            await tenantService.actionOffer(instId, offer.id, "reject", "Declined");
                            onNotify("Offer declined.");
                            await onRefresh();
                          })
                        }
                      >
                        Decline
                      </Button>
                    </>
                  ) : null}
                </div>
              </div>
            ))}
          </div>
        )}
      </Panel>
    </div>
  );
}

export function TpoIntegrityQueuePanel({
  instId,
  attempts,
  onRefresh,
  onNotify,
  onFail,
}: {
  instId: string;
  attempts: AssessmentAttempt[];
  onRefresh: () => Promise<void>;
  onNotify: (msg: string) => void;
  onFail: (err: unknown) => void;
}) {
  const flaggedOrDefense = attempts.filter(
    (a) =>
      a.integrity_status === "advisory_flag" ||
      (a.code_defense_questions?.length ?? 0) > 0 ||
      (a.plagiarism_score ?? 0) > 0,
  );
  if (flaggedOrDefense.length === 0) return null;

  return (
    <Panel
      title="Integrity, AST Plagiarism & Code Defense Review"
      subtitle="Advisory telemetry & AST structural similarity must be evaluated by a human T&P Officer."
      action={<Badge tone="yellow">{flaggedOrDefense.length} Attempt(s)</Badge>}
    >
      <div className="space-y-4">
        {flaggedOrDefense.map((att) => (
          <div key={att.id} className="rounded-xl border border-[#151313] bg-[#fef5d4]/50 p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <p className="font-bold text-[#151313]">
                  {att.student_name} — {att.assessment_title}
                </p>
                <p className="text-xs text-[#4a4746]">
                  Deterministic Score: {att.deterministic_score ?? att.score}/100 · AST Similarity:{" "}
                  <strong>{att.plagiarism_score ?? 0}%</strong> · Telemetry:{" "}
                  {String((att.integrity_telemetry?.paste_events_count as number | undefined) ?? 0)} paste(s),{" "}
                  {String((att.integrity_telemetry?.focus_switches as number | undefined) ?? 0)} focus switches
                </p>
              </div>
              <StatusBadge tone={att.integrity_status === "advisory_flag" ? "warning" : "success"}>
                {att.integrity_status ?? "clean"}
              </StatusBadge>
            </div>
            {(att.integrity_flags ?? []).length > 0 ? (
              <ul className="mt-2 list-disc pl-5 text-xs text-[#7c4d00]">
                {att.integrity_flags!.map((f, idx) => (
                  <li key={idx}>{f}</li>
                ))}
              </ul>
            ) : null}
            {att.code_defense_evaluation?.summary ? (
              <p className="mt-2 rounded-lg bg-white p-2.5 text-xs text-[#151313]">
                <strong>Code Defense Eval ({att.code_defense_evaluation.overall_score ?? 0}/100):</strong>{" "}
                {att.code_defense_evaluation.summary}
              </p>
            ) : null}
            <div className="mt-3 flex flex-wrap gap-2">
              <Button
                size="sm"
                variant="secondary"
                onClick={async () => {
                  try {
                    await tenantService.reviewAttemptIntegrity(
                      instId,
                      att.id,
                      "cleared",
                      "Verified authorship after inspecting Code Defense answers.",
                    );
                    onNotify("Integrity advisory cleared.");
                    await onRefresh();
                  } catch (err) {
                    onFail(err);
                  }
                }}
              >
                Clear Advisory Flag
              </Button>
              <Button
                size="sm"
                variant="danger"
                onClick={async () => {
                  try {
                    await tenantService.reviewAttempt(instId, att.id, {
                      status: "needs_work",
                      score: att.score,
                      evaluator_notes: "Integrity/defense walkthrough incomplete; reassessment required.",
                      require_reassessment: true,
                    });
                    onNotify("Triggered mandatory reassessment.");
                    await onRefresh();
                  } catch (err) {
                    onFail(err);
                  }
                }}
              >
                <ShieldAlert className="h-3.5 w-3.5" />
                Require Reassessment
              </Button>
            </div>
          </div>
        ))}
      </div>
    </Panel>
  );
}

export function ReportsAndBankPanel({
  instId,
  report,
  questionBank,
  opsStatus,
  showBankAndOps,
  onReportTypeChange,
  onRefresh,
  onNotify,
  onFail,
}: {
  instId: string;
  report: InstitutionalReportResponse | null;
  questionBank: QuestionBankItem[];
  opsStatus: OpsStatusResponse | null;
  showBankAndOps: boolean;
  onReportTypeChange: (nextType: string) => void;
  onRefresh: () => Promise<void>;
  onNotify: (msg: string) => void;
  onFail: (err: unknown) => void;
}) {
  const [aiSkill, setAiSkill] = useState("Django");
  const [aiDiff, setAiDiff] = useState("intermediate");
  const [repType, setRepType] = useState(report?.report_type ?? "summary");

  return (
    <div className="space-y-6">
      <Panel
        title="Institutional Reports & Spreadsheet Exports"
        subtitle="Export verified competencies, assessment scores, interviews, and placement offers as CSV or XLSX."
        action={
          <div className="flex flex-wrap items-center gap-2">
            <Select
              value={repType}
              onChange={(e) => {
                setRepType(e.target.value);
                onReportTypeChange(e.target.value);
              }}
            >
              <option value="summary">Student Readiness Summary</option>
              <option value="competencies">Verified Competencies</option>
              <option value="assessments">Assessment Performance</option>
              <option value="interviews">Interview Conversion</option>
              <option value="offers">Offers &amp; Outcomes</option>
              <option value="naac">NAAC Criterion Mapping</option>
              <option value="nirf">NIRF Parameter Mapping</option>
            </Select>
            <Button
              size="sm"
              variant="secondary"
              onClick={() => tenantService.exportReport(instId, repType, "csv").catch(onFail)}
            >
              <Download className="h-3.5 w-3.5" />
              CSV
            </Button>
            <Button
              size="sm"
              onClick={() => tenantService.exportReport(instId, repType, "xlsx").catch(onFail)}
            >
              <FileSpreadsheet className="h-3.5 w-3.5" />
              Excel (.xlsx)
            </Button>
          </div>
        }
      >
        {report ? (
          <div className="overflow-x-auto rounded-xl border border-[#d8d4ca]">
            <table className="w-full text-left text-sm">
              <thead className="bg-[#f2eafe] text-xs font-bold text-[#151313] uppercase">
                <tr>
                  {report.headers.map((h) => (
                    <th key={h} className="px-4 py-2.5">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-[#ece9e0] bg-white">
                {report.rows.slice(0, 25).map((r, idx) => (
                  <tr key={idx}>
                    {r.map((cell, cIdx) => (
                      <td key={cIdx} className="px-4 py-2 text-[#4a4746]">
                        {String(cell)}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-sm text-[#4a4746]">Loading institutional report table...</p>
        )}
      </Panel>

      {showBankAndOps ? (
        <div className="grid gap-6 lg:grid-cols-2">
          <Panel
            title="Question Bank & AI Generator"
            subtitle="Reusable parameterized challenges linked to competency taxonomy. Hidden test suites stay hidden from students."
            action={<Badge tone="lavender">{questionBank.length} Active Items</Badge>}
          >
            <div className="mb-4 flex flex-wrap items-center gap-2">
              <Input
                value={aiSkill}
                onChange={(e) => setAiSkill(e.target.value)}
                placeholder="Skill (e.g. Django, PostgreSQL)"
              />
              <Select value={aiDiff} onChange={(e) => setAiDiff(e.target.value)}>
                <option value="beginner">Beginner</option>
                <option value="intermediate">Intermediate</option>
                <option value="advanced">Advanced</option>
              </Select>
              <Button
                size="sm"
                onClick={async () => {
                  try {
                    const res = await tenantService.generateQuestionBankItems(instId, {
                      skill_name: aiSkill,
                      difficulty: aiDiff,
                      count: 2,
                      save_to_bank: true,
                    });
                    onNotify(
                      `Generated ${res.saved_items.length} question(s) via ${res.inference_mode}.`,
                    );
                    await onRefresh();
                  } catch (err) {
                    onFail(err);
                  }
                }}
              >
                <Sparkles className="h-3.5 w-3.5" />
                Generate Questions
              </Button>
            </div>
            <div className="space-y-2.5">
              {questionBank.slice(0, 6).map((qb) => (
                <div key={qb.id} className="rounded-xl border border-[#e3dfd6] bg-[#f7f7f5] p-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p className="text-sm font-bold text-[#151313]">{qb.title}</p>
                    <Badge tone="neutral">
                      {qb.skill_name} · {qb.difficulty} · v{qb.version}
                    </Badge>
                  </div>
                </div>
              ))}
            </div>
          </Panel>

          {opsStatus ? (
            <Panel
              title="Async Queue & Sandbox Operations"
              subtitle="Redis/DB worker queue depth, dead-letter visibility, and assessment-runner status."
              action={
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={async () => {
                    try {
                      const res = await tenantService.processDueOpsJobs(instId);
                      onNotify(`Processed ${res.processed_count} due background job(s).`);
                      await onRefresh();
                    } catch (err) {
                      onFail(err);
                    }
                  }}
                >
                  <RefreshCw className="h-3.5 w-3.5" />
                  Process Due Jobs
                </Button>
              }
            >
              <div className="grid gap-3 sm:grid-cols-3">
                <StatCard label="Queued / Retrying" value={String((opsStatus.counts.queued ?? 0) + (opsStatus.counts.retrying ?? 0))} />
                <StatCard label="Succeeded" value={String(opsStatus.counts.succeeded ?? 0)} tone="lavender" />
                <StatCard label="Dead Letter" value={String(opsStatus.counts.dead_letter ?? 0)} tone="yellow" />
              </div>
              <p className="mt-3 text-xs text-[#4a4746]">
                Queue Mode: <strong>{opsStatus.redis_queue.mode}</strong> · Runner Reachable:{" "}
                <strong>{opsStatus.runner.reachable ? "Yes" : "No (check service on :8002)"}</strong>
              </p>
            </Panel>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}
