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
import { ROLE_LABELS } from "@/config/navigation";
import { ApiClientError } from "@/lib/api-client";
import { tenantService } from "@/services/talenttrace";
import type {
  AuditLedgerResponse,
  DashboardOverviewResponse,
  DriveApplication,
  InstitutionMembershipRecord,
  MembershipRole,
  PlacementDrive,
  RbacMatrixResponse,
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
      const [dash, mems, rbacRes, drvs, apps, auditRes] = await Promise.all([
        tenantService.getDashboard(instId),
        tenantService.listMemberships(instId),
        tenantService.getRbacMatrix(instId),
        tenantService.listDrives(instId),
        tenantService.listApplications(instId),
        tenantService.getAuditLedger(instId),
      ]);
      setOverview(dash);
      setMemberships(mems);
      setRbac(rbacRes);
      setDrives(drvs);
      setApplications(apps);
      setAuditLedger(auditRes);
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

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-4 border-b border-[rgba(238,240,245,0.08)] pb-4">
        <div>
          <p className="font-mono text-xs text-[#fb923c]">UNIVERSITY GOVERNANCE &amp; RBAC</p>
          <h1 className="mt-1 text-xl font-semibold text-[#eef0f5]">
            {membership.institution_name}
          </h1>
        </div>
        <button
          type="button"
          onClick={() => void refresh()}
          className="h-8 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#11141c] px-3 text-xs text-[#eef0f5] hover:bg-[#1a1e28]"
        >
          Refresh Governance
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

      {loading ? <p className="text-sm text-[#7a8296]">Loading governance data...</p> : null}

      {activeTab === "overview" && !loading ? (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard
              label="Active Memberships"
              value={String(metrics.memberships_active ?? memberships.length)}
              hint={`${metrics.students_count ?? 0} students · ${metrics.tp_officers_count ?? 0} TPOs`}
            />
            <StatCard
              label="Verified Evidence"
              value={String(metrics.evidence_verified ?? 0)}
              accent
            />
            <StatCard
              label="Human-Approved Outcomes"
              value={`${metrics.applications_approved ?? 0} / ${metrics.applications_total ?? 0}`}
            />
            <StatCard
              label="Audit Hash Chain"
              value={auditLedger?.chain_valid ? "Intact" : "Tamper Alert"}
              hint={`${auditLedger?.event_count ?? 0} append-only events`}
            />
          </div>
          <ModuleStatusList items={overview?.module_statuses ?? []} />
        </div>
      ) : null}

      {activeTab === "institution" ? (
        <Panel
          title="Institution Profile"
          subtitle="Verified tenant record controlling multi-institution data isolation."
        >
          {overview ? (
            <dl className="grid gap-4 text-sm sm:grid-cols-2">
              <div>
                <dt className="text-xs text-[#7a8296]">Name</dt>
                <dd className="mt-0.5 text-[#eef0f5]">{overview.institution.name}</dd>
              </div>
              <div>
                <dt className="text-xs text-[#7a8296]">Code</dt>
                <dd className="mt-0.5 font-mono text-[#fb923c]">{overview.institution.code}</dd>
              </div>
              <div>
                <dt className="text-xs text-[#7a8296]">Slug</dt>
                <dd className="mt-0.5 font-mono text-[#eef0f5]">{overview.institution.slug}</dd>
              </div>
              <div>
                <dt className="text-xs text-[#7a8296]">Primary Domain</dt>
                <dd className="mt-0.5 font-mono text-[#eef0f5]">
                  {overview.institution.domain || "Not configured"}
                </dd>
              </div>
            </dl>
          ) : null}
        </Panel>
      ) : null}

      {activeTab === "memberships" ? (
        <Panel
          title="User & Institutional Membership Governance"
          subtitle="All membership role and activation updates emit an immutable AuditEvent."
        >
          <div className="space-y-3">
            {memberships.map((m) => (
              <div
                key={m.id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-[rgba(238,240,245,0.08)] bg-[#0b0d14] p-4"
              >
                <div>
                  <p className="text-sm font-medium text-[#eef0f5]">
                    {m.user_full_name || m.user_email}
                  </p>
                  <p className="font-mono text-xs text-[#7a8296]">
                    {m.user_email} · {m.status}
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <select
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
                    className="h-8 rounded border border-[rgba(238,240,245,0.12)] bg-[#11141c] px-2 text-xs text-[#eef0f5]"
                  >
                    <option value="student">Student</option>
                    <option value="tp_officer">T&amp;P Officer</option>
                    <option value="recruiter">Recruiter</option>
                    <option value="university_admin">University Admin</option>
                  </select>
                  <button
                    type="button"
                    onClick={async () => {
                      try {
                        await tenantService.updateMembership(instId, m.id, {
                          is_active: !m.is_active,
                        });
                        await refresh();
                        notify("Updated membership activation state.");
                      } catch (err) {
                        fail(err);
                      }
                    }}
                    className="h-8 rounded border border-[rgba(238,240,245,0.12)] bg-[#11141c] px-3 text-xs text-[#eef0f5]"
                  >
                    {m.is_active ? "Active (Revoke)" : "Inactive (Activate)"}
                  </button>
                </div>
              </div>
            ))}
          </div>
        </Panel>
      ) : null}

      {activeTab === "rbac" ? (
        <Panel
          title="Centralized RBAC Permission Matrix"
          subtitle="Live server-authoritative permission codes enforced by HasPermissionCode."
        >
          {rbac?.full_matrix_available ? (
            <div className="space-y-4">
              <div className="grid gap-4 md:grid-cols-2">
                {Object.entries(rbac.roles).map(([roleKey, codes]) => (
                  <div
                    key={roleKey}
                    className="rounded-lg border border-[rgba(238,240,245,0.08)] bg-[#0b0d14] p-4"
                  >
                    <p className="font-mono text-xs text-[#fb923c]">
                      {ROLE_LABELS[roleKey as MembershipRole] ?? roleKey} ({codes.length} codes)
                    </p>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {codes.map((code) => (
                        <StatusBadge key={code} tone="neutral">
                          {code}
                        </StatusBadge>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <p className="text-sm text-[#7a8296]">Full RBAC catalog unavailable.</p>
          )}
        </Panel>
      ) : null}

      {activeTab === "governance" ? (
        <div className="space-y-6">
          <Panel
            title="Placement & Competency Governance Oversight"
            subtitle="Read-only institutional visibility. Operational verification and candidate approval remain isolated to T&P Officers."
          >
            <div className="space-y-3">
              {drives.map((d) => (
                <div
                  key={d.id}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[rgba(238,240,245,0.08)] bg-[#0b0d14] px-4 py-3 text-xs"
                >
                  <span className="font-medium text-[#eef0f5]">
                    {d.company_name} — {d.role_title}
                  </span>
                  <span className="font-mono text-[#7a8296]">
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
                  className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[rgba(238,240,245,0.08)] bg-[#0b0d14] px-4 py-2.5 text-xs"
                >
                  <span className="text-[#eef0f5]">
                    {app.student_name} · {app.drive_title}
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
          <div className="space-y-2">
            {(auditLedger?.events ?? []).map((ev) => (
              <div
                key={ev.id}
                className="rounded-lg border border-[rgba(238,240,245,0.08)] bg-[#0b0d14] p-3 text-xs"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-mono text-[#fb923c]">{ev.action}</span>
                  <span className="font-mono text-[#7a8296]">
                    hash:{ev.event_hash.slice(0, 16)}...
                  </span>
                </div>
                <p className="mt-1 text-[#eef0f5]">{ev.summary}</p>
              </div>
            ))}
          </div>
        </Panel>
      ) : null}

      {activeTab === "compliance" ? (
        <UnimplementedCapabilityNotice
          title="Departments, Compliance Exports & Subscription Plans"
          status="PLANNED"
          description="Department hierarchy administration, regulatory compliance export bundles, and institutional SaaS billing are planned for later phases."
          dependencies={[
            "PostgreSQL 16 Row-Level Security (RLS)",
            "Department/Branch schema & subscription metering module",
          ]}
        />
      ) : null}
    </div>
  );
}
