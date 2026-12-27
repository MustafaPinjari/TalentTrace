"use client";

import { useCallback, useEffect, useState } from "react";
import { KeyRound, Laptop, Fingerprint, LogOut } from "lucide-react";

import { Panel } from "@/components/shared/DashboardWidgets";
import { Badge, Button, InlineAlert, Input } from "@/components/ui/Primitives";
import { tenantService } from "@/services/talenttrace";

export function SecuritySettingsPanel({
  onNotify,
  onFail,
}: {
  onNotify: (msg: string) => void;
  onFail: (err: unknown) => void;
}) {
  const [mfaStatus, setMfaStatus] = useState<{
    mfa_enabled: boolean;
    devices: Array<{ id: string; device_type: string; label: string; is_verified: boolean; last_used_at?: string | null }>;
    remaining_recovery_codes: number;
  } | null>(null);
  const [sessions, setSessions] = useState<
    Array<{ id: string; session_key_prefix: string; user_agent: string; ip_prefix: string; is_revoked: boolean; is_current: boolean; last_seen_at: string }>
  >([]);
  const [setupData, setSetupData] = useState<{
    otpauth_uri: string;
    manual_secret: string;
    recovery_codes: string[];
  } | null>(null);
  const [totpCode, setTotpCode] = useState("");
  const [disablePwd, setDisablePwd] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    try {
      const [mfa, sess] = await Promise.all([
        tenantService.getMfaStatus(),
        tenantService.listSessions(),
      ]);
      setMfaStatus(mfa);
      setSessions(sess);
    } catch (err) {
      onFail(err);
    }
  }, [onFail]);

  useEffect(() => {
    let cancelled = false;
    Promise.all([tenantService.getMfaStatus(), tenantService.listSessions()])
      .then(([mfa, sess]) => {
        if (cancelled) return;
        setMfaStatus(mfa);
        setSessions(sess);
      })
      .catch((err) => {
        if (!cancelled) onFail(err);
      });
    return () => {
      cancelled = true;
    };
  }, [onFail]);

  return (
    <div className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-2">
        <Panel
          title="Multi-Factor Authentication (TOTP)"
          subtitle="Protect interactive login with a 6-digit RFC 6238 authenticator app and single-use recovery codes."
          action={
            <Badge tone={mfaStatus?.mfa_enabled ? "success" : "warning"}>
              {mfaStatus?.mfa_enabled ? "MFA Enabled" : "MFA Optional"}
            </Badge>
          }
        >
          <div className="space-y-4">
            {mfaStatus?.devices?.length ? (
              <div className="space-y-2">
                {mfaStatus.devices.map((dev) => (
                  <div
                    key={dev.id}
                    className="flex items-center justify-between rounded-xl border border-[#151313]/15 bg-[#f7f7f5] px-3 py-2 text-xs"
                  >
                    <span className="font-bold">
                      {dev.label} ({dev.device_type.toUpperCase()})
                    </span>
                    <Badge tone={dev.is_verified ? "success" : "warning"}>
                      {dev.is_verified ? "Active" : "Pending"}
                    </Badge>
                  </div>
                ))}
              </div>
            ) : null}

            {setupData ? (
              <div className="space-y-3 rounded-xl border border-[#151313]/20 bg-[#f7f7f5] p-4 text-xs">
                <p className="font-bold text-[#151313]">1. Add Secret to Authenticator App</p>
                <p className="break-all font-mono text-[#151313]">{setupData.manual_secret}</p>
                <p className="font-bold text-[#151313]">2. Save One-Time Recovery Codes</p>
                <div className="grid grid-cols-2 gap-1.5 font-mono text-[11px]">
                  {setupData.recovery_codes.map((c) => (
                    <span key={c} className="rounded bg-white px-2 py-1 border border-[#151313]/10">
                      {c}
                    </span>
                  ))}
                </div>
                <div className="flex gap-2 pt-2">
                  <Input
                    value={totpCode}
                    onChange={(e) => setTotpCode(e.target.value)}
                    placeholder="Enter 6-digit OTP code"
                    aria-label="Enter 6-digit OTP code"
                  />
                  <Button
                    size="sm"
                    disabled={busy}
                    onClick={async () => {
                      setBusy(true);
                      try {
                        await tenantService.verifyMfaSetup(totpCode);
                        setSetupData(null);
                        setTotpCode("");
                        onNotify("TOTP multi-factor authentication enabled.");
                        await load();
                      } catch (err) {
                        onFail(err);
                      } finally {
                        setBusy(false);
                      }
                    }}
                  >
                    Verify & Activate
                  </Button>
                </div>
              </div>
            ) : (
              <div className="flex flex-wrap gap-2">
                <Button
                  size="sm"
                  disabled={busy}
                  onClick={async () => {
                    setBusy(true);
                    try {
                      const res = await tenantService.startMfaSetup("Authenticator App");
                      setSetupData(res);
                      onNotify("Generated TOTP secret and one-time recovery codes.");
                    } catch (err) {
                      onFail(err);
                    } finally {
                      setBusy(false);
                    }
                  }}
                >
                  <KeyRound className="h-4 w-4" />
                  Setup TOTP Authenticator
                </Button>
                <Button
                  variant="secondary"
                  size="sm"
                  disabled={busy}
                  onClick={async () => {
                    setBusy(true);
                    try {
                      const opt = await tenantService.requestWebAuthnOptions("register");
                      onNotify(
                        `WebAuthn challenge generated (${opt.challenge_id.slice(0, 8)}...) for RP '${String((opt.options as { rp?: { id?: string } }).rp?.id ?? "localhost")}'.`,
                      );
                    } catch (err) {
                      onFail(err);
                    } finally {
                      setBusy(false);
                    }
                  }}
                >
                  <Fingerprint className="h-4 w-4" />
                  Request Passkey Challenge
                </Button>
              </div>
            )}

            {mfaStatus?.mfa_enabled ? (
              <div className="flex gap-2 border-t border-[#151313]/10 pt-3">
                <Input
                  type="password"
                  value={disablePwd}
                  onChange={(e) => setDisablePwd(e.target.value)}
                  placeholder="Account password to disable MFA"
                />
                <Button
                  variant="secondary"
                  size="sm"
                  disabled={busy || !disablePwd}
                  onClick={async () => {
                    setBusy(true);
                    try {
                      await tenantService.disableMfa({ password: disablePwd });
                      setDisablePwd("");
                      onNotify("Disabled MFA devices.");
                      await load();
                    } catch (err) {
                      onFail(err);
                    } finally {
                      setBusy(false);
                    }
                  }}
                >
                  Disable MFA
                </Button>
              </div>
            ) : null}
          </div>
        </Panel>

        <Panel
          title="Active Session Inventory"
          subtitle="Inspect authenticated browser/mobile sessions and revoke stale devices immediately."
        >
          <div className="space-y-3">
            {sessions.length === 0 ? (
              <InlineAlert
                tone="info"
                message="No tracked sessions recorded yet for this login session."
              />
            ) : (
              sessions.map((sess) => (
                <div
                  key={sess.id}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#151313]/15 bg-[#f7f7f5] px-3 py-2.5 text-xs"
                >
                  <div className="space-y-0.5">
                    <div className="flex items-center gap-2 font-bold text-[#151313]">
                      <Laptop className="h-3.5 w-3.5" />
                      Session {sess.session_key_prefix || "active"}...
                      {sess.is_current ? <Badge tone="lavender">Current</Badge> : null}
                      {sess.is_revoked ? <Badge tone="danger">Revoked</Badge> : <Badge tone="success">Active</Badge>}
                    </div>
                    <p className="text-[11px] text-[#6e6b68]">
                      IP Subnet: {sess.ip_prefix || "localhost"} &bull; Last seen:{" "}
                      {new Date(sess.last_seen_at).toLocaleString()}
                    </p>
                  </div>
                  {!sess.is_revoked ? (
                    <Button
                      size="sm"
                      variant="secondary"
                      onClick={async () => {
                        try {
                          await tenantService.revokeSession(sess.id);
                          onNotify("Revoked tracked session.");
                          await load();
                        } catch (err) {
                          onFail(err);
                        }
                      }}
                    >
                      <LogOut className="h-3.5 w-3.5" />
                      Revoke
                    </Button>
                  ) : null}
                </div>
              ))
            )}
          </div>
        </Panel>
      </div>

      <InlineAlert
        tone="info"
        message="All MFA secrets are encrypted at rest via HMAC/keystream isolation and active session keys are hashed with SHA-256."
      />
    </div>
  );
}
