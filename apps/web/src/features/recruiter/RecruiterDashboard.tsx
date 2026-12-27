"use client";

import { useCallback, useEffect, useState } from "react";
import {
  Briefcase,
  CheckCircle2,
  Download,
  ExternalLink,
  History,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Users,
} from "lucide-react";

import { HorizontalBarChart, type ChartDatum } from "@/components/charts/BrandCharts";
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
  Drawer,
  EmptyState,
  InlineAlert,
  Input,
  SearchField,
} from "@/components/ui/Primitives";
import { EvidenceRevisionsPanel } from "@/features/evidence/EvidenceVaultWorkspace";
import { AchievementBadgesGallery } from "@/features/badges/AchievementBadgesGallery";
import {
  InterviewAndOfferPanel,
  NotificationsPanel,
} from "@/features/placement/Phase3SharedPanels";
import { ApiClientError } from "@/lib/api-client";
import { tenantService } from "@/services/talenttrace";
import type {
  BadgeCollectionResponse,
  DashboardOverviewResponse,
  DriveApplication,
  EvidenceArtifact,
  InterviewRound,
  NotificationItem,
  PlacementDrive,
  PlacementOffer,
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
  const [interviews, setInterviews] = useState<InterviewRound[]>([]);
  const [offers, setOffers] = useState<PlacementOffer[]>([]);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [badgeCollection, setBadgeCollection] = useState<BadgeCollectionResponse | null>(null);

  const [companyName, setCompanyName] = useState("");
  const [roleTitle, setRoleTitle] = useState("");
  const [requiredSkills, setRequiredSkills] = useState("Python, Django");
  const [minCgpa, setMinCgpa] = useState("7.5");
  const [location, setLocation] = useState("Bengaluru / Hybrid");
  const [packageLpa, setPackageLpa] = useState("14 LPA");
  const [candidateSearch, setCandidateSearch] = useState("");
  const [openRevId, setOpenRevId] = useState<string | null>(null);
  const [dossierStudent, setDossierStudent] = useState<StudentProfile | null>(null);
  const [creatingDrive, setCreatingDrive] = useState(false);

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
      const [dash, studs, evs, comps, drvs, apps, ivRows, offerRows, notifRows, badgeRes] =
        await Promise.all([
          tenantService.getDashboard(instId),
          tenantService.listStudents(instId),
          tenantService.listEvidence(instId),
          tenantService.listCompetencies(instId),
          tenantService.listDrives(instId),
          tenantService.listApplications(instId),
          tenantService.listInterviews(instId).catch(() => []),
          tenantService.listOffers(instId).catch(() => []),
          tenantService.listNotifications(instId).catch(() => []),
          tenantService.getBadgeCollection(instId, { scope: "all" }).catch(() => null),
        ]);
      setOverview(dash);
      setStudents(studs);
      setEvidence(evs);
      setCompetencies(comps);
      setDrives(drvs);
      setApplications(apps);
      setInterviews(ivRows);
      setOffers(offerRows);
      setNotifications(notifRows);
      setBadgeCollection(badgeRes);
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

  const filteredCandidates = students.filter((s) => {
    const q = candidateSearch.trim().toLowerCase();
    if (!q) return true;
    return (
      s.full_name.toLowerCase().includes(q) ||
      s.enrollment_number.toLowerCase().includes(q) ||
      s.department.toLowerCase().includes(q)
    );
  });

  // Aggregate real consented skill prevalence strictly from server response
  const skillFrequencyMap = new Map<string, number>();
  for (const c of competencies) {
    skillFrequencyMap.set(c.skill_name, (skillFrequencyMap.get(c.skill_name) ?? 0) + 1);
  }
  const talentSkillChart: ChartDatum[] = Array.from(skillFrequencyMap.entries())
    .sort((a, b) => b[1] - a[1])
    .slice(0, 6)
    .map(([skill, count]) => ({
      label: skill,
      value: count,
      color: "lavender",
    }));

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-4 border-b border-[#e2dfd7] pb-5">
        <div>
          <Badge tone="accent">CONSENT-SCOPED RECRUITER WORKSPACE</Badge>
          <h1 className="mt-2 text-2xl font-bold tracking-tight text-[#151313] sm:text-3xl">
            {membership.institution_name}
          </h1>
        </div>
        <Button variant="secondary" size="sm" onClick={() => void refresh()}>
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh Talent Pool
        </Button>
      </header>

      <div className="flex items-start gap-3 rounded-2xl border border-[#be94f5] bg-[#f2eafe] px-4 py-3 text-xs text-[#151313]">
        <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-[#5a3494]" />
        <p>
          <strong>Privacy boundary active:</strong> only students who enabled explicit recruiter
          visibility and artifacts verified by a T&amp;P Officer appear in this workspace.
        </p>
      </div>

      {error ? <InlineAlert tone="error" message={error} onDismiss={() => setError(null)} /> : null}
      {notice ? (
        <InlineAlert tone="success" message={notice} onDismiss={() => setNotice(null)} />
      ) : null}

      {loading ? <DashboardLoadingSkeleton /> : null}

      {activeTab === "overview" && !loading ? (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard
              label="Consented Candidates"
              value={String(metrics.consented_candidates ?? students.length)}
              tone="yellow"
              icon={<Users className="h-4 w-4" />}
            />
            <StatCard
              label="Verified Consented Evidence"
              value={String(metrics.verified_consented_evidence ?? evidence.length)}
              tone="lavender"
            />
            <StatCard
              label="Own Created Drives"
              value={String(metrics.own_created_drives ?? 0)}
              hint={`${metrics.visible_drives ?? drives.length} visible institution drives`}
              icon={<Briefcase className="h-4 w-4 text-[#ff5734]" />}
            />
            <StatCard
              label="Approved Applicants"
              value={String(metrics.approved_consented_applicants ?? applications.length)}
            />
          </div>

          <Panel
            title="Verified Skill Supply in Consented Pool"
            subtitle="Skills substantiated by consented students within this institution."
          >
            <HorizontalBarChart
              data={talentSkillChart}
              emptyLabel="No verified consented competencies yet."
            />
          </Panel>

          <ModuleStatusList items={overview?.module_statuses ?? []} />
        </div>
      ) : null}

      {activeTab === "jobs" ? (
        <div className="space-y-6">
          <Panel
            title="Publish Job Drive"
            subtitle="Recruiters may only edit or close drives they created."
            highlight="ink"
          >
            <form
              className="grid gap-3.5 sm:grid-cols-2"
              onSubmit={async (e) => {
                e.preventDefault();
                if (creatingDrive) return;
                setCreatingDrive(true);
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
                } finally {
                  setCreatingDrive(false);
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
                value={requiredSkills}
                onChange={(e) => setRequiredSkills(e.target.value)}
                placeholder="Required skills"
              />
              <Input
                value={minCgpa}
                onChange={(e) => setMinCgpa(e.target.value)}
                placeholder="Min CGPA"
              />
              <Input
                value={location}
                onChange={(e) => setLocation(e.target.value)}
                placeholder="Location"
              />
              <Input
                value={packageLpa}
                onChange={(e) => setPackageLpa(e.target.value)}
                placeholder="Compensation package"
              />
              <div className="sm:col-span-2 flex flex-wrap gap-3">
                <Button type="submit" variant="primary" size="sm" disabled={creatingDrive}>
                  {creatingDrive ? "Creating..." : "Create Job Drive"}
                </Button>
                <Button
                  size="sm"
                  variant="lavender"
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
                >
                  <Sparkles className="h-3.5 w-3.5" />
                  Normalize Skills via JD Agent
                </Button>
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
                    className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#e2dfd7] bg-[#f7f7f5] p-4"
                  >
                    <div>
                      <p className="text-sm font-bold text-[#151313]">
                        {d.company_name} — {d.role_title}
                      </p>
                      <p className="font-mono text-xs text-[#6e6a68]">
                        {d.location} · {d.package_lpa} ·{" "}
                        {isOwner ? "Owned by you" : "Institution drive"}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <StatusBadge tone={d.status === "open" ? "success" : "neutral"}>
                        {d.status}
                      </StatusBadge>
                      {isOwner ? (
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
                          {d.status === "open" ? "Close Own Drive" : "Reopen Own Drive"}
                        </Button>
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
          <div className="mb-5">
            <SearchField
              value={candidateSearch}
              onChange={setCandidateSearch}
              placeholder="Filter consented candidates by name, enrollment, or department..."
            />
          </div>

          <div className="space-y-4">
            {filteredCandidates.map((s) => {
              const studentEvidence = evidence.filter(
                (e) => e.enrollment_number === s.enrollment_number,
              );
              const studentSkills = competencies.filter(
                (c) => c.enrollment_number === s.enrollment_number,
              );
              return (
                <div
                  key={s.id}
                  className="rounded-2xl border border-[#e2dfd7] bg-[#f7f7f5] p-5"
                >
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <p className="text-base font-bold text-[#151313]">{s.full_name}</p>
                      <p className="tt-tabular font-mono text-xs text-[#6e6a68]">
                        {s.enrollment_number} · {s.department} · CGPA {s.cgpa}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <StatusBadge tone="success">Consented</StatusBadge>
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() => setDossierStudent(s)}
                      >
                        <ExternalLink className="h-3.5 w-3.5" />
                        Inspect Dossier
                      </Button>
                    </div>
                  </div>
                  <p className="mt-2 text-sm text-[#4a4746]">{s.bio}</p>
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
                    <div className="mt-4 space-y-2 border-t border-[#ece9e2] pt-3">
                      <p className="font-mono text-[11px] font-semibold text-[#6e6a68]">
                        Verified Evidence Artifacts
                      </p>
                      {studentEvidence.map((ev) => (
                        <div
                          key={ev.id}
                          className="rounded-xl border border-[#e2dfd7] bg-white p-3 text-xs"
                        >
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <span className="font-semibold text-[#151313]">
                              {ev.title} (v{ev.version})
                            </span>
                            <div className="flex flex-wrap items-center gap-2">
                              {ev.has_attachment ? (
                                <Button
                                  size="sm"
                                  variant="primary"
                                  onClick={async () => {
                                    try {
                                      await tenantService.downloadEvidenceAttachment(
                                        instId,
                                        ev.id,
                                        undefined,
                                        ev.original_filename || "verified_evidence",
                                      );
                                    } catch (err) {
                                      fail(err);
                                    }
                                  }}
                                >
                                  <Download className="h-3.5 w-3.5" />
                                  Download Verified File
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
                                {openRevId === ev.id ? "Hide History" : "Verified Revisions"}
                              </Button>
                            </div>
                          </div>
                          {openRevId === ev.id ? (
                            <EvidenceRevisionsPanel
                              instId={instId}
                              evidenceId={ev.id}
                              onFail={fail}
                            />
                          ) : null}
                        </div>
                      ))}
                    </div>
                  ) : null}
                </div>
              );
            })}
            {!filteredCandidates.length ? (
              <EmptyState
                title="No consented candidates match"
                description="No consented students in this institution match the current search criteria."
              />
            ) : null}
          </div>
        </Panel>
      ) : null}

      {activeTab === "shortlist" ? (
        <Panel
          title="T&P-Approved Candidate Shortlist"
          subtitle="Only candidates explicitly approved by a human T&P Officer and consented to recruiters."
        >
          {applications.length ? (
            <div className="space-y-3">
              {applications.map((app) => (
                <div
                  key={app.id}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#e2dfd7] bg-[#f7f7f5] px-4 py-3 text-xs"
                >
                  <div>
                    <p className="text-sm font-bold text-[#151313]">
                      {app.student_name} ({app.enrollment_number})
                    </p>
                    <p className="tt-tabular mt-0.5 text-[#4a4746]">
                      {app.drive_title} · Advisory Match {app.ai_advisory_score}% · CGPA {app.cgpa}
                    </p>
                  </div>
                  <StatusBadge tone="success">
                    <CheckCircle2 className="h-3 w-3" />
                    Officer Approved
                  </StatusBadge>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState
              title="No officer-approved candidates yet"
              description="Approved candidates for your institution's placement drives will populate here once verified."
            />
          )}
        </Panel>
      ) : null}

      {activeTab === "interviews" ? (
        <InterviewAndOfferPanel
          instId={instId}
          role="recruiter"
          applications={applications}
          interviews={interviews}
          offers={offers}
          onRefresh={refresh}
          onNotify={notify}
          onFail={fail}
        />
      ) : null}

      {activeTab === "offers" ? (
        <div className="space-y-6">
          <InterviewAndOfferPanel
            instId={instId}
            role="recruiter"
            applications={applications}
            interviews={interviews}
            offers={offers}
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

      <Drawer
        open={dossierStudent !== null}
        title={dossierStudent?.full_name ?? "Candidate Dossier"}
        subtitle={
          dossierStudent
            ? `${dossierStudent.enrollment_number} · ${dossierStudent.department}`
            : undefined
        }
        onClose={() => setDossierStudent(null)}
      >
        {dossierStudent ? (
          <div className="space-y-5 text-sm">
            <div className="grid grid-cols-2 gap-3 rounded-xl border border-[#e2dfd7] bg-white p-4">
              <div>
                <p className="text-xs text-[#6e6a68]">Verified CGPA</p>
                <p className="tt-tabular font-mono font-bold text-[#ff5734]">
                  {dossierStudent.cgpa}
                </p>
              </div>
              <div>
                <p className="text-xs text-[#6e6a68]">Batch</p>
                <p className="tt-tabular font-mono font-semibold text-[#151313]">
                  {dossierStudent.graduation_year}
                </p>
              </div>
              <div>
                <p className="text-xs text-[#6e6a68]">GitHub</p>
                <p className="font-mono text-xs text-[#151313]">
                  {dossierStudent.github_username || "—"}
                </p>
              </div>
              <div>
                <p className="text-xs text-[#6e6a68]">Standing</p>
                <StatusBadge tone="success">{dossierStudent.status}</StatusBadge>
              </div>
            </div>

            <div className="rounded-xl border border-[#e2dfd7] bg-white p-4">
              <p className="text-xs font-semibold text-[#151313]">Engineering Summary</p>
              <p className="mt-1.5 text-sm text-[#4a4746]">
                {dossierStudent.bio || "No summary provided."}
              </p>
            </div>

            <div className="rounded-xl border border-[#e2dfd7] bg-white p-4">
              <p className="mb-2 text-xs font-semibold text-[#151313]">Verified Competencies</p>
              <div className="flex flex-wrap gap-2">
                {competencies
                  .filter((c) => c.enrollment_number === dossierStudent.enrollment_number)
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

            <div className="rounded-xl border border-[#e2dfd7] bg-white p-4">
              <AchievementBadgesGallery
                instId={instId}
                role="recruiter"
                compactDossierOnly
                collection={
                  badgeCollection
                    ? {
                        ...badgeCollection,
                        earned: badgeCollection.earned.filter(
                          (aw) => aw.student_id === dossierStudent.id,
                        ),
                      }
                    : null
                }
                onRefresh={refresh}
                onNotify={notify}
                onFail={fail}
              />
            </div>
          </div>
        ) : null}
      </Drawer>
    </div>
  );
}
