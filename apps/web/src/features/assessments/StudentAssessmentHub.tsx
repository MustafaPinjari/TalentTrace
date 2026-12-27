"use client";

import { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  Clock,
  Code2,
  GitBranch,
  History,
  Play,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

import { Panel, StatusBadge } from "@/components/shared/DashboardWidgets";
import { Badge, Button, EmptyState, InlineAlert, Input } from "@/components/ui/Primitives";
import { tenantService } from "@/services/talenttrace";
import type {
  AssessmentAssignment,
  AssessmentAttempt,
  CompetencyHistoryRecord,
  GitHubStatusResponse,
  SkillCompetency,
} from "@/types/domain";

export function StudentAssessmentHub({
  instId,
  competencies,
  assignments,
  attempts,
  history,
  githubStatus,
  onRefresh,
  onNotify,
  onFail,
}: {
  instId: string;
  competencies: SkillCompetency[];
  assignments: AssessmentAssignment[];
  attempts: AssessmentAttempt[];
  history: CompetencyHistoryRecord[];
  githubStatus: GitHubStatusResponse | null;
  onRefresh: () => Promise<void>;
  onNotify: (msg: string) => void;
  onFail: (err: unknown) => void;
}) {
  const [activeAttempt, setActiveAttempt] = useState<AssessmentAttempt | null>(null);
  const [codeValue, setCodeValue] = useState("");
  const [answersMap, setAnswersMap] = useState<Record<string, string>>({});
  const [defenseAnswers, setDefenseAnswers] = useState<Record<string, string>>({});
  const [appealNotes, setAppealNotes] = useState<Record<string, string>>({});
  const [repoNameInput, setRepoNameInput] = useState("");
  const [secondsLeft, setSecondsLeft] = useState<number | null>(null);
  const [submitting, setSubmitting] = useState(false);

  // Disclosed behavioral telemetry counters (strictly advisory)
  const telemetryRef = useRef({
    paste_events_count: 0,
    largest_paste_chars: 0,
    focus_switches: 0,
    keystroke_events: 0,
  });

  useEffect(() => {
    const onBlur = () => {
      if (activeAttempt && activeAttempt.status === "assigned") {
        telemetryRef.current.focus_switches += 1;
      }
    };
    window.addEventListener("blur", onBlur);
    return () => window.removeEventListener("blur", onBlur);
  }, [activeAttempt]);

  useEffect(() => {
    if (!activeAttempt?.expires_at || activeAttempt.status !== "assigned") {
      return;
    }
    const updateTimer = () => {
      const diff = Math.max(
        0,
        Math.floor((new Date(activeAttempt.expires_at!).getTime() - Date.now()) / 1000),
      );
      setSecondsLeft(diff);
    };
    updateTimer();
    const id = window.setInterval(updateTimer, 1000);
    return () => window.clearInterval(id);
  }, [activeAttempt]);

  async function handleStartAssignment(assignmentId: string) {
    setSubmitting(true);
    try {
      const attempt = await tenantService.startAssignment(instId, assignmentId);
      telemetryRef.current = {
        paste_events_count: 0,
        largest_paste_chars: 0,
        focus_switches: 0,
        keystroke_events: 0,
      };
      const firstStarter =
        attempt.question_snapshot?.find((q) => (q.starter_code || "").trim())?.starter_code ?? "";
      setCodeValue(firstStarter);
      setAnswersMap({});
      setActiveAttempt(attempt);
      onNotify("Randomized timed assessment started.");
      await onRefresh();
    } catch (err) {
      onFail(err);
    } finally {
      setSubmitting(false);
    }
  }

  async function handleSubmitAttempt() {
    if (!activeAttempt) return;
    setSubmitting(true);
    try {
      const updated = await tenantService.submitExistingAttempt(instId, activeAttempt.id, {
        submitted_code: codeValue,
        submitted_answers: answersMap,
        submission_notes: `Submitted via interactive coding workspace (${Object.keys(answersMap).length} answer(s)).`,
        integrity_telemetry: { ...telemetryRef.current },
      });
      setActiveAttempt(updated);
      onNotify(
        updated.code_defense_questions?.length
          ? "Submission scored & Code Defense questions ready below."
          : "Submission recorded for verification review.",
      );
      await onRefresh();
    } catch (err) {
      onFail(err);
    } finally {
      setSubmitting(false);
    }
  }

  async function handleSubmitDefense(attempt: AssessmentAttempt) {
    const qs = attempt.code_defense_questions ?? [];
    if (!qs.length) return;
    setSubmitting(true);
    try {
      const updated = await tenantService.submitCodeDefense(
        instId,
        attempt.id,
        qs.map((q) => ({ question_id: q.id, answer: defenseAnswers[q.id] ?? "" })),
      );
      setActiveAttempt(updated);
      onNotify("Code Defense responses evaluated and queued for T&P Officer review.");
      await onRefresh();
    } catch (err) {
      onFail(err);
    } finally {
      setSubmitting(false);
    }
  }

  const pendingDefenseAttempts = attempts.filter(
    (a) =>
      a.status === "submitted" &&
      (a.code_defense_questions?.length ?? 0) > 0 &&
      (a.code_defense_answers?.length ?? 0) === 0,
  );

  return (
    <div className="space-y-6">
      {/* Assigned Skill Verification Challenges */}
      <Panel
        title="Assigned Verification Challenges"
        subtitle="Automatically assigned when you claim a skill or upload a certificate. Questions & parameters are randomized per attempt."
        action={<Badge tone="lavender">{assignments.length} Assigned</Badge>}
      >
        {assignments.length === 0 ? (
          <EmptyState
            title="No pending verification challenges"
            description="Claim a technical skill or upload a certificate to trigger an automated verification challenge."
          />
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {assignments.map((a) => (
              <div
                key={a.id}
                className="rounded-xl border-[1.5px] border-[#151313] bg-[#f7f7f5] p-4 shadow-[0_3px_0_#151313]"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="text-base font-bold text-[#151313]">{a.target_skill}</p>
                    <p className="text-xs text-[#4a4746]">
                      Trigger: {a.trigger_reason.replace(/_/g, " ")} · {a.difficulty} · Attempts:{" "}
                      {a.attempts_used}/{a.max_attempts}
                    </p>
                  </div>
                  <StatusBadge tone={a.status === "completed" ? "success" : "warning"}>
                    {a.status}
                  </StatusBadge>
                </div>
                <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
                  <span className="inline-flex items-center gap-1.5 text-xs font-medium text-[#4a4746]">
                    <Clock className="h-3.5 w-3.5" />
                    {Math.round(a.time_limit_seconds / 60)} min limit · {a.question_count} questions
                  </span>
                  {a.attempts_used < a.max_attempts ? (
                    <Button
                      size="sm"
                      disabled={submitting}
                      onClick={() => handleStartAssignment(a.id)}
                    >
                      <Play className="h-3.5 w-3.5" />
                      {a.status === "in_progress" ? "Resume Attempt" : "Start Randomized Challenge"}
                    </Button>
                  ) : (
                    <Badge tone="danger">Max attempts reached</Badge>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </Panel>

      {/* Active Timed Challenge Workspace */}
      {activeAttempt && activeAttempt.status === "assigned" ? (
        <Panel
          title={`Live Verification Session · ${activeAttempt.target_skill} (Attempt #${activeAttempt.attempt_number ?? 1})`}
          subtitle="Hidden grading tests are kept strictly server-side. Disclosed telemetry records paste-burst & focus switches strictly as advisory signals."
          action={
            secondsLeft !== null ? (
              <Badge tone={secondsLeft < 120 ? "danger" : "yellow"}>
                <Clock className="h-3.5 w-3.5" />
                {Math.floor(secondsLeft / 60)}:{String(secondsLeft % 60).padStart(2, "0")} remaining
              </Badge>
            ) : null
          }
        >
          <InlineAlert
            tone="info"
            message="Assessment Integrity Notice: TalentTrace logs large paste events and window focus changes only as advisory indicators alongside AST structural checks and Code Defense. You are never auto-rejected by an AI detector."
          />

          <div className="mt-4 space-y-4">
            {(activeAttempt.question_snapshot ?? []).map((q, idx) => (
              <div
                key={q.id}
                className="rounded-xl border border-[#d8d4ca] bg-white p-4"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="font-bold text-[#151313]">
                    Q{idx + 1}. {q.title}
                  </p>
                  <div className="flex gap-2">
                    <Badge tone="lavender">{q.question_type}</Badge>
                    <Badge tone="neutral">{q.max_marks} marks</Badge>
                  </div>
                </div>
                <p className="mt-2 whitespace-pre-wrap text-sm leading-relaxed text-[#4a4746]">
                  {q.prompt}
                </p>
                {q.question_type !== "coding" && q.question_type !== "sql_orm" ? (
                  <textarea
                    rows={3}
                    value={answersMap[q.id] ?? ""}
                    onChange={(e) =>
                      setAnswersMap((prev) => ({ ...prev, [q.id]: e.target.value }))
                    }
                    placeholder="Write your technical reasoning or fix..."
                    className="mt-3 w-full rounded-xl border border-[#d6d3cb] bg-[#f7f7f5] p-3 text-sm text-[#151313] focus:border-[#151313] focus:outline-none"
                  />
                ) : null}
              </div>
            ))}

            <div className="rounded-xl border-[1.5px] border-[#151313] bg-white p-4">
              <div className="mb-2 flex items-center justify-between">
                <label className="inline-flex items-center gap-2 text-sm font-bold text-[#151313]">
                  <Code2 className="h-4 w-4 text-[#ff5734]" />
                  Python / Django Implementation Editor
                </label>
                <span className="text-xs text-[#6e6a68]">
                  Runs AST similarity check + isolated runner contract
                </span>
              </div>
              <textarea
                rows={10}
                value={codeValue}
                onPaste={(e) => {
                  const txt = e.clipboardData.getData("text");
                  telemetryRef.current.paste_events_count += 1;
                  if (txt.length > telemetryRef.current.largest_paste_chars) {
                    telemetryRef.current.largest_paste_chars = txt.length;
                  }
                }}
                onChange={(e) => {
                  telemetryRef.current.keystroke_events += 1;
                  setCodeValue(e.target.value);
                }}
                placeholder="def solve(...):"
                className="w-full rounded-xl border border-[#d6d3cb] bg-[#151313] p-4 font-mono text-sm text-[#f7f7f5] focus:outline-none"
              />
              <div className="mt-4 flex justify-end gap-3">
                <Button variant="secondary" onClick={() => setActiveAttempt(null)}>
                  Save &amp; Pause
                </Button>
                <Button variant="primary" disabled={submitting} onClick={handleSubmitAttempt}>
                  {submitting ? "Scoring & Generating Defense..." : "Submit Solution & Trigger Defense"}
                </Button>
              </div>
            </div>
          </div>
        </Panel>
      ) : null}

      {/* Code Defense Step */}
      {(pendingDefenseAttempts.length > 0 ||
        (activeAttempt &&
          activeAttempt.status === "submitted" &&
          (activeAttempt.code_defense_questions?.length ?? 0) > 0 &&
          (activeAttempt.code_defense_answers?.length ?? 0) === 0)) ? (
        <Panel
          title="Live AI Code Defense (Verify Authorship & Understanding)"
          subtitle="Answer these questions referencing your submitted code. Technical accuracy matters—writing style does not."
          action={<Badge tone="accent">Required Before Approval</Badge>}
        >
          {(activeAttempt &&
          activeAttempt.status === "submitted" &&
          (activeAttempt.code_defense_questions?.length ?? 0) > 0
            ? [activeAttempt]
            : pendingDefenseAttempts
          ).map((att) => (
            <div key={att.id} className="space-y-4">
              <div className="flex flex-wrap items-center gap-2 text-sm text-[#4a4746]">
                <Sparkles className="h-4 w-4 text-[#5a3494]" />
                <span>
                  {att.assessment_title} · Deterministic Score:{" "}
                  <strong className="text-[#151313]">{att.deterministic_score ?? att.score}/100</strong>
                </span>
                {att.submission_sha256 ? (
                  <code className="rounded bg-[#efeee9] px-2 py-0.5 text-xs">
                    sha256:{att.submission_sha256.slice(0, 12)}
                  </code>
                ) : null}
              </div>
              {(att.code_defense_questions ?? []).map((dq) => (
                <div key={dq.id} className="rounded-xl border border-[#d8d4ca] bg-[#f7f7f5] p-4">
                  <p className="text-xs font-bold text-[#5a3494] uppercase">
                    {dq.focus_concept.replace(/_/g, " ")} · {dq.code_reference}
                  </p>
                  <p className="mt-1.5 text-sm font-semibold text-[#151313]">{dq.question}</p>
                  <textarea
                    rows={3}
                    value={defenseAnswers[dq.id] ?? ""}
                    onChange={(e) =>
                      setDefenseAnswers((prev) => ({ ...prev, [dq.id]: e.target.value }))
                    }
                    placeholder="Explain your engineering decision concisely..."
                    className="mt-2.5 w-full rounded-xl border border-[#d6d3cb] bg-white p-3 text-sm text-[#151313]"
                  />
                </div>
              ))}
              <Button disabled={submitting} onClick={() => handleSubmitDefense(att)}>
                Submit Code Defense Answers
              </Button>
            </div>
          ))}
        </Panel>
      ) : null}

      {/* Competency Verification Timeline & Appeals */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Panel
          title="Verification Timeline & Appeals"
          subtitle="Controlled provenance across claimed, assessment, Code Defense, and human approval gates."
        >
          <div className="space-y-3">
            {competencies.map((c) => (
              <div key={c.id} className="rounded-xl border border-[#e3dfd6] bg-[#f7f7f5] p-3.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="font-bold text-[#151313]">{c.skill_name}</p>
                    <p className="text-xs text-[#4a4746]">
                      State: {c.verification_state.replace(/_/g, " ")} · Confidence {c.confidence_score}%
                      {c.reassessment_count ? ` · Reassessments: ${c.reassessment_count}` : ""}
                    </p>
                  </div>
                  <StatusBadge
                    tone={
                      c.verification_state === "verified"
                        ? "success"
                        : c.verification_state === "failed" || c.verification_state === "rejected"
                        ? "danger"
                        : "lavender"
                    }
                  >
                    {c.verification_state}
                  </StatusBadge>
                </div>
                {c.rejection_reason ? (
                  <p className="mt-2 text-xs font-medium text-[#a61d14]">
                    Officer note: {c.rejection_reason}
                  </p>
                ) : null}
                {["failed", "rejected", "expired", "reassessment_required", "assessed"].includes(
                  c.verification_state,
                ) && c.appeal_status !== "requested" ? (
                  <div className="mt-2.5 flex flex-wrap gap-2">
                    <Input
                      value={appealNotes[c.id] ?? ""}
                      onChange={(e) =>
                        setAppealNotes((prev) => ({ ...prev, [c.id]: e.target.value }))
                      }
                      placeholder="Appeal or reassessment reason..."
                    />
                    <Button
                      size="sm"
                      variant="secondary"
                      onClick={async () => {
                        try {
                          await tenantService.appealCompetency(
                            instId,
                            c.id,
                            appealNotes[c.id] || "Requesting reassessment & human officer review.",
                          );
                          onNotify(`Appeal recorded for ${c.skill_name}.`);
                          await onRefresh();
                        } catch (err) {
                          onFail(err);
                        }
                      }}
                    >
                      Request Appeal
                    </Button>
                  </div>
                ) : null}
              </div>
            ))}
            {history.length > 0 ? (
              <div className="pt-2">
                <p className="mb-2 inline-flex items-center gap-1.5 text-xs font-bold text-[#4a4746] uppercase">
                  <History className="h-3.5 w-3.5" />
                  Recent State Transitions
                </p>
                <div className="space-y-1.5">
                  {history.slice(0, 6).map((h) => (
                    <p key={h.id} className="text-xs text-[#4a4746]">
                      <strong>{h.skill_name}:</strong> {h.previous_state || "init"} →{" "}
                      <strong>{h.new_state}</strong> ({h.rationale})
                    </p>
                  ))}
                </div>
              </div>
            ) : null}
          </div>
        </Panel>

        {/* GitHub OAuth Verification */}
        <Panel
          title="GitHub Repository Verification"
          subtitle="Connect GitHub OAuth (read:user public_repo scope) to link repository commit signals cleanly."
          action={
            githubStatus?.connection?.is_active ? (
              <Badge tone="success">Connected @{githubStatus.connection.github_login}</Badge>
            ) : (
              <Badge tone="neutral">
                {githubStatus?.oauth_configured ? "Ready to Connect" : "OAuth Keys Unset"}
              </Badge>
            )
          }
        >
          <div className="space-y-4">
            {!githubStatus?.oauth_configured ? (
              <InlineAlert
                tone="info"
                message="GitHub OAuth requires GITHUB_CLIENT_ID and GITHUB_CLIENT_SECRET configured on services/core-api. Integration boundary, encrypted token storage, and revocation are active."
              />
            ) : null}
            <div className="flex flex-wrap gap-2">
              {githubStatus?.connection?.is_active ? (
                <>
                  <Input
                    value={repoNameInput}
                    onChange={(e) => setRepoNameInput(e.target.value)}
                    placeholder="owner/repository-name"
                  />
                  <Button
                    size="sm"
                    onClick={async () => {
                      if (!repoNameInput.trim()) return;
                      try {
                        await tenantService.linkGitHubRepo(instId, repoNameInput.trim());
                        setRepoNameInput("");
                        onNotify("GitHub repository linked as advisory evidence.");
                        await onRefresh();
                      } catch (err) {
                        onFail(err);
                      }
                    }}
                  >
                    <GitBranch className="h-3.5 w-3.5" />
                    Link Public Repo
                  </Button>
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={async () => {
                      try {
                        await tenantService.disconnectGitHub(instId);
                        onNotify("GitHub OAuth disconnected.");
                        await onRefresh();
                      } catch (err) {
                        onFail(err);
                      }
                    }}
                  >
                    Disconnect
                  </Button>
                </>
              ) : (
                <Button
                  size="sm"
                  disabled={!githubStatus?.oauth_configured}
                  onClick={async () => {
                    try {
                      const res = await tenantService.getGitHubAuthorizeUrl(instId);
                      window.location.href = res.authorize_url;
                    } catch (err) {
                      onFail(err);
                    }
                  }}
                >
                  <ShieldCheck className="h-4 w-4" />
                  Connect GitHub OAuth
                </Button>
              )}
            </div>

            {(githubStatus?.repositories ?? []).length > 0 ? (
              <div className="space-y-2.5">
                {githubStatus!.repositories.map((repo) => (
                  <div key={repo.id} className="rounded-xl border border-[#e3dfd6] bg-[#f7f7f5] p-3">
                    <p className="text-sm font-bold text-[#151313]">{repo.repo_full_name}</p>
                    <p className="text-xs text-[#4a4746]">
                      {repo.primary_language || "Code"} · {repo.author_commit_count}/{repo.commit_count} matched author commits
                    </p>
                    <p className="mt-1 text-xs text-[#4a4746]">{repo.advisory_notes}</p>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-xs text-[#6e6a68]">
                Linked public repositories generate advisory evidence records awaiting human officer review.
              </p>
            )}
          </div>
        </Panel>
      </div>

      {/* Warning note if any submitted attempt has advisory flags */}
      {attempts.some((a) => a.integrity_status === "advisory_flag") ? (
        <div className="flex items-start gap-2 rounded-xl border border-[#f5c76a] bg-[#fef5d4] p-3 text-xs text-[#7c4d00]">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>
            One or more submissions carry advisory integrity signals queued for human verification review.
          </span>
        </div>
      ) : null}
    </div>
  );
}
