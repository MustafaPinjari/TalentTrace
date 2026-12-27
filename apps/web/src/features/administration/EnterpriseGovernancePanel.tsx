"use client";

import { useCallback, useEffect, useState } from "react";
import { CreditCard, RefreshCw, Shield } from "lucide-react";

import { Panel } from "@/components/shared/DashboardWidgets";
import { Badge, Button, Input } from "@/components/ui/Primitives";
import { tenantService } from "@/services/talenttrace";

export function EnterpriseGovernancePanel({
  instId,
  onNotify,
  onFail,
}: {
  instId: string;
  onNotify: (msg: string) => void;
  onFail: (err: unknown) => void;
}) {
  const [billing, setBilling] = useState<Awaited<ReturnType<typeof tenantService.getBillingOverview>> | null>(null);
  const [ssoProviders, setSsoProviders] = useState<Array<{ id: string; provider_name: string; protocol: string; issuer_url: string; is_active: boolean }>>([]);
  const [sisInfo, setSisInfo] = useState<Awaited<ReturnType<typeof tenantService.getSisStatus>> | null>(null);

  const [ssoName, setSsoName] = useState("Campus OIDC IdP");
  const [ssoIssuer, setSsoIssuer] = useState("https://sso.campus.edu/realms/main");
  const [ssoClientId, setSsoClientId] = useState("talenttrace-web");
  const [ssoAuthUrl, setSsoAuthUrl] = useState("https://sso.campus.edu/auth");
  const [sisCsv, setSisCsv] = useState("enrollment_number,department,cgpa\nQT2026001,Computer Science,8.90");
  const [applySis, setApplySis] = useState(false);

  const load = useCallback(async () => {
    try {
      const [b, sso, sis] = await Promise.all([
        tenantService.getBillingOverview(instId),
        tenantService.listSsoProviders(instId),
        tenantService.getSisStatus(instId),
      ]);
      setBilling(b);
      setSsoProviders(sso);
      setSisInfo(sis);
    } catch (err) {
      onFail(err);
    }
  }, [instId, onFail]);

  useEffect(() => {
    let cancelled = false;
    Promise.all([
      tenantService.getBillingOverview(instId),
      tenantService.listSsoProviders(instId),
      tenantService.getSisStatus(instId),
    ])
      .then(([b, sso, sis]) => {
        if (cancelled) return;
        setBilling(b);
        setSsoProviders(sso);
        setSisInfo(sis);
      })
      .catch((err) => {
        if (!cancelled) onFail(err);
      });
    return () => {
      cancelled = true;
    };
  }, [instId, onFail]);

  return (
    <div className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-2">
        <Panel
          title="Subscription Plan & Usage Quotas"
          subtitle="Server-side student, assessment, AI orchestration, and storage quota accounting."
          action={
            <Badge tone={billing?.stripe_configured ? "success" : "warning"}>
              {billing?.stripe_configured ? "Stripe Connected" : "Trial Metering Mode"}
            </Badge>
          }
        >
          {billing ? (
            <div className="space-y-4 text-xs">
              <div className="grid grid-cols-2 gap-3 rounded-xl border border-[#151313]/15 bg-[#f7f7f5] p-3">
                <div>
                  <p className="font-bold text-[#6e6b68]">Active Plan &amp; Status</p>
                  <p className="mt-0.5 text-sm font-extrabold">
                    {billing.subscription.plan_name}{" "}
                    <span className="ml-1 rounded bg-white px-1.5 py-0.5 font-mono text-[10px] uppercase border border-[#d6d3cb]">
                      {billing.subscription.status}
                    </span>
                  </p>
                </div>
                <div>
                  <p className="font-bold text-[#6e6b68]">Period</p>
                  <p className="mt-0.5 text-sm font-extrabold">{billing.usage.period_ym}</p>
                </div>
                <div>
                  <p className="text-[#6e6b68]">Students</p>
                  <p className="font-bold">
                    {billing.usage.students_count} / {billing.subscription.limits.max_students}
                  </p>
                </div>
                <div>
                  <p className="text-[#6e6b68]">Assessments / AI Calls</p>
                  <p className="font-bold">
                    {billing.usage.assessments_count} / {billing.subscription.limits.max_assessments_per_month} · AI {billing.usage.ai_calls_count}
                  </p>
                </div>
              </div>
              <div className="flex flex-wrap gap-2">
                {billing.available_plans.map((p) => (
                  <Button
                    key={p.code}
                    size="sm"
                    variant={p.code === billing.subscription.plan_code ? "primary" : "secondary"}
                    onClick={async () => {
                      try {
                        await tenantService.switchBillingPlan(instId, p.code);
                        onNotify(`Switched subscription tier to ${p.name}.`);
                        await load();
                      } catch (err) {
                        onFail(err);
                      }
                    }}
                  >
                    <CreditCard className="h-3.5 w-3.5" />
                    {p.name}
                  </Button>
                ))}
              </div>
            </div>
          ) : null}
        </Panel>

        <Panel
          title="Enterprise SSO Providers (OIDC / SAML 2.0)"
          subtitle="Configure institutional identity providers without permitting client-supplied role escalation."
        >
          <div className="space-y-3">
            {ssoProviders.map((p) => (
              <div
                key={p.id}
                className="flex items-center justify-between rounded-xl border border-[#151313]/15 bg-[#f7f7f5] px-3 py-2 text-xs"
              >
                <div>
                  <p className="font-bold">
                    {p.provider_name} ({p.protocol.toUpperCase()})
                  </p>
                  <p className="text-[11px] text-[#6e6b68]">{p.issuer_url}</p>
                </div>
                <Badge tone={p.is_active ? "success" : "neutral"}>{p.is_active ? "Active" : "Disabled"}</Badge>
              </div>
            ))}
            <div className="grid gap-2 sm:grid-cols-2">
              <Input value={ssoName} onChange={(e) => setSsoName(e.target.value)} placeholder="Provider name" />
              <Input value={ssoClientId} onChange={(e) => setSsoClientId(e.target.value)} placeholder="OIDC client ID" />
              <Input value={ssoIssuer} onChange={(e) => setSsoIssuer(e.target.value)} placeholder="Issuer URL" />
              <Input value={ssoAuthUrl} onChange={(e) => setSsoAuthUrl(e.target.value)} placeholder="Authorize endpoint" />
            </div>
            <Button
              size="sm"
              onClick={async () => {
                try {
                  await tenantService.createSsoProvider(instId, {
                    protocol: "oidc",
                    provider_name: ssoName,
                    issuer_url: ssoIssuer,
                    client_id: ssoClientId,
                    authorization_endpoint: ssoAuthUrl,
                  });
                  onNotify("Configured OIDC identity provider.");
                  await load();
                } catch (err) {
                  onFail(err);
                }
              }}
            >
              <Shield className="h-3.5 w-3.5" />
              Add OIDC Provider
            </Button>
          </div>
        </Panel>
      </div>

      <Panel
        title="SIS / ERP Academic Roster Reconciliation"
        subtitle="Compare official ERP student records against TalentTrace enrollment, department, and CGPA with audit trail."
      >
        <div className="space-y-3">
          <textarea
            value={sisCsv}
            onChange={(e) => setSisCsv(e.target.value)}
            rows={3}
            className="w-full rounded-xl border border-[#151313]/20 bg-[#f7f7f5] p-3 font-mono text-xs"
            aria-label="SIS CSV Batch"
          />
          <div className="flex flex-wrap items-center justify-between gap-3">
            <label className="flex items-center gap-2 text-xs font-medium">
              <input
                type="checkbox"
                checked={applySis}
                onChange={(e) => setApplySis(e.target.checked)}
              />
              Apply matching department/CGPA updates to existing StudentProfiles
            </label>
            <Button
              size="sm"
              onClick={async () => {
                try {
                  const run = await tenantService.reconcileSisCsv(instId, sisCsv, applySis);
                  onNotify(
                    `SIS sync finished: ${run.records_matched}/${run.records_received} matched, ${run.discrepancies.length} discrepancy notes.`,
                  );
                  await load();
                } catch (err) {
                  onFail(err);
                }
              }}
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Run SIS Reconciliation
            </Button>
          </div>
          {sisInfo?.runs?.length ? (
            <div className="space-y-1.5 pt-2 text-xs">
              {sisInfo.runs.slice(0, 3).map((r) => (
                <div key={r.id} className="rounded-lg border border-[#151313]/10 bg-[#f7f7f5] px-3 py-2">
                  Run {r.status}: matched {r.records_matched}/{r.records_received}, updated {r.records_updated}
                </div>
              ))}
            </div>
          ) : null}
        </div>
      </Panel>
    </div>
  );
}
