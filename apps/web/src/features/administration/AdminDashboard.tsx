"use client";

import { useCallback, useEffect, useState } from "react";
import {
  Building2,
  KeyRound,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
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
  ConfirmDialog,
  DashboardLoadingSkeleton,
  EmptyState,
  InlineAlert,
  Input,
  Select,
} from "@/components/ui/Primitives";
import { ROLE_LABELS } from "@/config/navigation";
import {
  NotificationsPanel,
  ReportsAndBankPanel,
} from "@/features/placement/Phase3SharedPanels";
import { AchievementBadgesGallery } from "@/features/badges/AchievementBadgesGallery";
import { EnterpriseGovernancePanel } from "@/features/administration/EnterpriseGovernancePanel";
import { SecuritySettingsPanel } from "@/features/authentication/SecuritySettingsPanel";
import { ApiClientError } from "@/lib/api-client";
import { tenantService } from "@/services/talenttrace";
import type {
  AuditLedgerResponse,
  BadgeCollectionResponse,
  BadgeDefinitionRecord,
  DashboardOverviewResponse,
  Department,
  DriveApplication,
  InstitutionInvitationRecord,
  InstitutionalReportResponse,
  InstitutionMembershipRecord,
  MembershipRole,
  NotificationItem,
  OpsStatusResponse,
  PlacementDrive,
  QuestionBankItem,
  RbacMatrixResponse,
  StudentAnalytics,
} from "@/types/domain";

export function AdminDashboard({
  membership,
  activeTab,
}: DashboardRenderContext) {
  const instId = membership.institution_id;

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [overview, setOverview] = useState<DashboardOverviewResponse | null>(null);
  const [memberships, setMemberships] = useState<InstitutionMembershipRecord[]>([]);
  const [rbac, setRbac] = useState<RbacMatrixResponse | null>(null);
  const [drives, setDrives] = useState<PlacementDrive[]>([]);
  const [applications, setApplications] = useState<DriveApplication[]>([]);
  const [auditLedger, setAuditLedger] = useState<AuditLedgerResponse | null>(null);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [studentAnalytics, setStudentAnalytics] = useState<StudentAnalytics | null>(null);
  const [report, setReport] = useState<InstitutionalReportResponse | null>(null);
  const [questionBank, setQuestionBank] = useState<QuestionBankItem[]>([]);
  const [opsStatus, setOpsStatus] = useState<OpsStatusResponse | null>(null);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [badgeCollection, setBadgeCollection] = useState<BadgeCollectionResponse | null>(null);
  const [badgeDefs, setBadgeDefs] = useState<BadgeDefinitionRecord[]>([]);
  const [invitations, setInvitations] = useState<InstitutionInvitationRecord[]>([]);
  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteRole, setInviteRole] = useState<MembershipRole>("student");
  const [issuedToken, setIssuedToken] = useState<string | null>(null);
  const [issuingInvite, setIssuingInvite] = useState(false);
  const [confirmToggleMem, setConfirmToggleMem] =
    useState<InstitutionMembershipRecord | null>(null);
  const [togglingMem, setTogglingMem] = useState(false);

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
        mems,
        rbacRes,
        drvs,
        apps,
        auditRes,
        depts,
        studStats,
        repRes,
        bankRes,
        opsRes,
        notifRes,
        badgeColRes,
        badgeDefsRes,
        invRes,
      ] = await Promise.all([
        tenantService.getDashboard(instId),
        tenantService.listMemberships(instId),
        tenantService.getRbacMatrix(instId),
        tenantService.listDrives(instId),
        tenantService.listApplications(instId),
        tenantService.getAuditLedger(instId),
        tenantService.listDepartments(instId).catch(() => []),
        tenantService.getStudentAnalytics(instId).catch(() => null),
        tenantService.getReports(instId, "summary").catch(() => null),
        tenantService.listQuestionBank(instId).catch(() => []),
        tenantService.getOpsStatus(instId).catch(() => null),
        tenantService.listNotifications(instId).catch(() => []),
        tenantService.getBadgeCollection(instId, { scope: "all" }).catch(() => null),
        tenantService.listBadgeDefinitions(instId).catch(() => []),
        tenantService.listInvitations(instId).catch(() => []),
      ]);
      setOverview(dash);
      setMemberships(mems);
      setRbac(rbacRes);
      setDrives(drvs);
      setApplications(apps);
      setAuditLedger(auditRes);
      setDepartments(depts);
      setStudentAnalytics(studStats);
      setReport(repRes);
      setQuestionBank(bankRes);
      setOpsStatus(opsRes);
      setNotifications(notifRes);
      setBadgeCollection(badgeColRes);
      setBadgeDefs(badgeDefsRes);
      setInvitations(invRes);
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Failed to load admin governance.");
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

  const roleCountsChart: ChartDatum[] = memberships.length
    ? (["student", "tp_officer", "recruiter", "university_admin"] as MembershipRole[]).map(
        (role) => ({
          label: ROLE_LABELS[role],
          value: memberships.filter((m) => m.role === role && m.is_active).length,
          color:
            role === "university_admin"
              ? "ink"
              : role === "tp_officer"
                ? "yellow"
                : role === "recruiter"
                  ? "coral"
                  : "lavender",
        }),
      )
    : [];

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-4 border-b border-[#e2dfd7] pb-5">
        <div>
          <Badge tone="neutral">UNIVERSITY GOVERNANCE &amp; RBAC</Badge>
          <h1 className="mt-2 text-2xl font-bold tracking-tight text-[#151313] sm:text-3xl">
            {membership.institution_name}
          </h1>
        </div>
        <Button variant="secondary" size="sm" onClick={() => void refresh()}>
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh Governance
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
              label="Active Memberships"
              value={String(metrics.memberships_active ?? memberships.length)}
              hint={`${metrics.students_count ?? 0} students · ${metrics.tp_officers_count ?? 0} TPOs`}
              icon={<Users className="h-4 w-4 text-[#ff5734]" />}
            />
            <StatCard
              label="Verified Evidence"
              value={String(metrics.evidence_verified ?? 0)}
              tone="yellow"
            />
            <StatCard
              label="Human-Approved Outcomes"
              value={`${metrics.applications_approved ?? 0} / ${metrics.applications_total ?? 0}`}
              tone="lavender"
            />
            <StatCard
              label="Audit Hash Chain"
              value={auditLedger?.chain_valid ? "Intact" : "Tamper Alert"}
              hint={`${auditLedger?.event_count ?? 0} append-only events`}
              icon={
                auditLedger?.chain_valid ? (
                  <ShieldCheck className="h-4 w-4 text-[#146c43]" />
                ) : (
                  <ShieldAlert className="h-4 w-4 text-[#a61d14]" />
                )
              }
            />
          </div>

          <Panel
            title="Active Role Distribution"
            subtitle="Verified active memberships across all four authoritative institutional roles."
          >
            <HorizontalBarChart data={roleCountsChart} />
          </Panel>

          <ModuleStatusList items={overview?.module_statuses ?? []} />
        </div>
      ) : null}

      {activeTab === "institution" ? (
        <div className="space-y-6">
          <Panel
            title="Institution Profile"
            subtitle="Verified tenant record controlling multi-institution data isolation."
            action={<Building2 className="h-4 w-4 text-[#5a3494]" />}
          >
            {overview ? (
              <dl className="grid gap-4 rounded-xl border border-[#e2dfd7] bg-[#f7f7f5] p-4 text-sm sm:grid-cols-2">
                <div>
                  <dt className="text-xs text-[#6e6a68]">Name</dt>
                  <dd className="mt-1 font-semibold text-[#151313]">
                    {overview.institution.name}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs text-[#6e6a68]">Code</dt>
                  <dd className="mt-1 font-mono font-bold text-[#ff5734]">
                    {overview.institution.code}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs text-[#6e6a68]">Slug</dt>
                  <dd className="mt-1 font-mono text-[#151313]">{overview.institution.slug}</dd>
                </div>
                <div>
                  <dt className="text-xs text-[#6e6a68]">Primary Domain</dt>
                  <dd className="mt-1 font-mono text-[#151313]">
                    {overview.institution.domain || "Not configured"}
                  </dd>
                </div>
              </dl>
            ) : null}
          </Panel>

          <Panel
            title="Departments & Cohort Standing (Read-Only Oversight)"
            subtitle="Operational department administration and academic updates remain isolated to T&P Officers."
          >
            <div className="flex flex-wrap gap-2">
              {departments.map((d) => (
                <StatusBadge key={d.id} tone={d.is_active ? "success" : "neutral"}>
                  {d.code} — {d.name}
                </StatusBadge>
              ))}
              {!departments.length ? (
                <p className="text-xs text-[#6e6a68]">No departments registered yet.</p>
              ) : null}
            </div>
            {studentAnalytics ? (
              <div className="mt-4 grid gap-3 sm:grid-cols-4">
                <StatCard label="Students" value={studentAnalytics.total_students} />
                <StatCard label="Active" value={studentAnalytics.active_students} />
                <StatCard label="Consented" value={studentAnalytics.consented_students} tone="yellow" />
                <StatCard label="Mean CGPA" value={studentAnalytics.average_cgpa} tone="lavender" />
              </div>
            ) : null}
          </Panel>
        </div>
      ) : null}

      {activeTab === "memberships" ? (
        <div className="space-y-6">
          <Panel
            title="Issue Institutional User Invitation"
            subtitle="Generate an email-bound SHA-256 single-use invitation token for onboarding institutional users."
          >
            <form
              className="grid gap-3 sm:grid-cols-3"
              onSubmit={async (e) => {
                e.preventDefault();
                if (!inviteEmail.trim() || issuingInvite) return;
                setIssuingInvite(true);
                setIssuedToken(null);
                try {
                  const res = await tenantService.createInvitation(instId, {
                    email: inviteEmail.trim(),
                    role: inviteRole,
                    ttl_hours: 72,
                  });
                  setIssuedToken(res.invite_token);
                  setInviteEmail("");
                  await refresh();
                  notify(`Issued ${inviteRole} invitation for ${res.invitation.email}.`);
                } catch (err) {
                  fail(err);
                } finally {
                  setIssuingInvite(false);
                }
              }}
            >
              <Input
                type="email"
                required
                value={inviteEmail}
                onChange={(e) => setInviteEmail(e.target.value)}
                placeholder="new.member@institution.edu"
              />
              <Select
                aria-label="Invited role"
                value={inviteRole}
                onChange={(e) => setInviteRole(e.target.value as MembershipRole)}
              >
                <option value="student">Student</option>
                <option value="tp_officer">T&amp;P Officer</option>
                <option value="recruiter">Recruiter</option>
                <option value="university_admin">University Admin</option>
              </Select>
              <Button type="submit" variant="primary" size="sm" disabled={issuingInvite}>
                {issuingInvite ? "Issuing..." : "Send Invitation"}
              </Button>
            </form>
            {issuedToken ? (
              <div className="mt-4 rounded-xl border border-[#8dd9b0] bg-[#dcf7e8]/60 p-3 text-xs">
                <p className="font-bold text-[#146c43]">
                  One-time Invite Token (hashed server-side; share securely with invitee):
                </p>
                <p
                  data-testid="issued-invite-token"
                  className="mt-1 break-all font-mono text-[#151313]"
                >
                  {issuedToken}
                </p>
              </div>
            ) : null}
            {invitations.length > 0 ? (
              <div className="mt-4 space-y-2 border-t border-[#e2dfd7] pt-4">
                <p className="text-xs font-bold text-[#4a4746]">Recent Invitations ({invitations.length})</p>
                {invitations.slice(0, 8).map((inv) => (
                  <div
                    key={inv.id}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#e2dfd7] bg-[#f7f7f5] px-3.5 py-2 text-xs"
                  >
                    <span className="font-mono font-semibold text-[#151313]">{inv.email}</span>
                    <div className="flex items-center gap-2">
                      <Badge tone="lavender">{ROLE_LABELS[inv.role]}</Badge>
                      <StatusBadge tone={inv.status === "accepted" ? "success" : inv.status === "pending" ? "yellow" : "neutral"}>
                        {inv.status}
                      </StatusBadge>
                    </div>
                  </div>
                ))}
              </div>
            ) : null}
          </Panel>

          <Panel
            title="User & Institutional Membership Governance"
            subtitle="All membership role and activation updates emit an immutable AuditEvent. Last active admin cannot be demoted."
          >
            <div className="space-y-3">
            {memberships.map((m) => (
              <div
                key={m.id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#e2dfd7] bg-[#f7f7f5] p-4"
              >
                <div>
                  <p className="text-sm font-bold text-[#151313]">
                    {m.user_full_name || m.user_email}
                  </p>
                  <p className="font-mono text-xs text-[#6e6a68]">
                    {m.user_email} · {m.status}
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-2.5">
                  <Select
                    aria-label={`Role for ${m.user_email}`}
                    value={m.role}
                    onChange={async (e) => {
                      try {
                        await tenantService.updateMembership(instId, m.id, {
                          role: e.target.value as MembershipRole,
                        });
                        await refresh();
                        notify(`Updated role for ${m.user_email}.`);
                      } catch (err) {
                        fail(err);
                      }
                    }}
                    className="h-9 w-44 text-xs"
                  >
                    <option value="student">Student</option>
                    <option value="tp_officer">T&amp;P Officer</option>
                    <option value="recruiter">Recruiter</option>
                    <option value="university_admin">University Admin</option>
                  </Select>
                  <Button
                    size="sm"
                    variant={m.is_active ? "danger" : "primary"}
                    onClick={() => setConfirmToggleMem(m)}
                  >
                    {m.is_active ? "Active (Revoke)" : "Inactive (Activate)"}
                  </Button>
                </div>
              </div>
            ))}
            </div>
          </Panel>
        </div>
      ) : null}

      {activeTab === "rbac" ? (
        <Panel
          title="Centralized RBAC Permission Matrix"
          subtitle="Live server-authoritative permission codes enforced by HasPermissionCode."
          action={<KeyRound className="h-4 w-4 text-[#5a3494]" />}
        >
          {rbac?.full_matrix_available ? (
            <div className="grid gap-4 md:grid-cols-2">
              {Object.entries(rbac.roles).map(([roleKey, codes]) => (
                <div
                  key={roleKey}
                  className="rounded-2xl border border-[#e2dfd7] bg-[#f7f7f5] p-4"
                >
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-sm font-bold text-[#151313]">
                      {ROLE_LABELS[roleKey as MembershipRole] ?? roleKey}
                    </p>
                    <Badge tone="lavender">{codes.length} codes</Badge>
                  </div>
                  <div className="mt-3 flex flex-wrap gap-1.5">
                    {codes.map((code) => (
                      <StatusBadge key={code} tone="neutral">
                        {code}
                      </StatusBadge>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState
              title="Full RBAC catalog unavailable"
              description="Role policy details require an authenticated University Admin session."
            />
          )}
        </Panel>
      ) : null}

      {activeTab === "governance" ? (
        <div className="space-y-6">
          <Panel
            title="Placement & Competency Governance Oversight"
            subtitle="Read-only institutional visibility. Operational verification and candidate approval remain isolated to T&P Officers."
          >
            <div className="space-y-2.5">
              {drives.map((d) => (
                <div
                  key={d.id}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#e2dfd7] bg-[#f7f7f5] px-4 py-3 text-xs"
                >
                  <span className="font-semibold text-[#151313]">
                    {d.company_name} — {d.role_title}
                  </span>
                  <span className="tt-tabular font-mono text-[#6e6a68]">
                    {d.applications_count} applications · Min CGPA {d.min_cgpa}
                  </span>
                  <StatusBadge tone={d.status === "open" ? "success" : "neutral"}>
                    {d.status}
                  </StatusBadge>
                </div>
              ))}
            </div>
          </Panel>

          <Panel title="Recent Eligibility Decisions (Read-Only)">
            <div className="space-y-2">
              {applications.slice(0, 12).map((app) => (
                <div
                  key={app.id}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#e2dfd7] bg-[#f7f7f5] px-4 py-3 text-xs"
                >
                  <span className="font-medium text-[#151313]">
                    {app.student_name} · {app.drive_title}
                  </span>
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
              ))}
            </div>
          </Panel>
        </div>
      ) : null}

      {activeTab === "audit" ? (
        <Panel
          title="Cryptographic Hash-Chained Audit Centre"
          subtitle="Append-only ledger verifying SHA-256 chain continuity across institutional events."
          action={
            <StatusBadge tone={auditLedger?.chain_valid ? "success" : "danger"}>
              {auditLedger?.chain_valid ? "SHA-256 Chain Valid" : "Chain Broken"}
            </StatusBadge>
          }
        >
          <div className="space-y-2.5">
            {(auditLedger?.events ?? []).map((ev) => (
              <div
                key={ev.id}
                className="rounded-xl border border-[#e2dfd7] bg-[#f7f7f5] p-3.5 text-xs"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <Badge tone="lavender">{ev.action}</Badge>
                  <span className="font-mono text-[#6e6a68]">
                    hash:{ev.event_hash.slice(0, 16)}...
                  </span>
                </div>
                <p className="mt-1.5 font-medium text-[#151313]">{ev.summary}</p>
              </div>
            ))}
            </div>
          </Panel>
      ) : null}

      {activeTab === "compliance" ? (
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
          <AchievementBadgesGallery
            instId={instId}
            role="university_admin"
            collection={badgeCollection}
            definitions={badgeDefs}
            onRefresh={refresh}
            onNotify={notify}
            onFail={fail}
          />
          <EnterpriseGovernancePanel instId={instId} onNotify={notify} onFail={fail} />
          <SecuritySettingsPanel onNotify={notify} onFail={fail} />
        </div>
      ) : null}

      <ConfirmDialog
        open={confirmToggleMem !== null}
        title={
          confirmToggleMem?.is_active
            ? "Revoke institutional membership?"
            : "Activate institutional membership?"
        }
        description={`${confirmToggleMem?.user_email ?? ""} will ${
          confirmToggleMem?.is_active ? "immediately lose access to" : "regain access to"
        } ${membership.institution_name}.`}
        confirmLabel={confirmToggleMem?.is_active ? "Revoke Access" : "Activate Access"}
        confirmVariant={confirmToggleMem?.is_active ? "danger" : "primary"}
        busy={togglingMem}
        onCancel={() => setConfirmToggleMem(null)}
        onConfirm={async () => {
          if (!confirmToggleMem) return;
          setTogglingMem(true);
          try {
            await tenantService.updateMembership(instId, confirmToggleMem.id, {
              is_active: !confirmToggleMem.is_active,
            });
            setConfirmToggleMem(null);
            await refresh();
            notify("Updated membership activation state.");
          } catch (err) {
            fail(err);
          } finally {
            setTogglingMem(false);
          }
        }}
      />
    </div>
  );
}
