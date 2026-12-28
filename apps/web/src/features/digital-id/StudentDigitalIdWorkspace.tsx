"use client";

import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  Camera,
  Check,
  Copy,
  Download,
  ExternalLink,
  Eye,
  EyeOff,
  FileDown,
  Lock,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  Trash2,
} from "lucide-react";

import { Panel, StatusBadge } from "@/components/shared/DashboardWidgets";
import { Badge, Button, InlineAlert } from "@/components/ui/Primitives";
import { tenantService } from "@/services/talenttrace";
import type { StudentDigitalIdPayload } from "@/types/domain";
import { downloadDigitalIdPdf, downloadDigitalIdPng } from "./digitalIdExport";
import { StudentIdCard, type StudentIdCardViewData } from "./StudentIdCard";

interface StudentDigitalIdWorkspaceProps {
  instId: string;
  onNotify?: (message: string) => void;
  onFail?: (error: unknown) => void;
  onNavigateTab?: (tabKey: string) => void;
}

export function StudentDigitalIdWorkspace({
  instId,
  onNotify,
  onFail,
  onNavigateTab,
}: StudentDigitalIdWorkspaceProps) {
  const [data, setData] = useState<StudentDigitalIdPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [exportingType, setExportingType] = useState<"png" | "pdf" | null>(null);
  const [uploadingPhoto, setUploadingPhoto] = useState(false);
  const [savingPrivacy, setSavingPrivacy] = useState(false);
  const [copiedLink, setCopiedLink] = useState(false);

  const stageRef = useRef<HTMLDivElement | null>(null);
  const cardExportRef = useRef<HTMLDivElement | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const [scale, setScale] = useState(1);
  const [intrinsicHeight, setIntrinsicHeight] = useState(1060);

  const loadDigitalId = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const payload = await tenantService.getDigitalId(instId);
      setData(payload);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load Digital Identity Card.");
      onFail?.(err);
    } finally {
      setLoading(false);
    }
  }, [instId, onFail]);

  useEffect(() => {
    let active = true;
    Promise.resolve().then(() => {
      if (active) {
        void loadDigitalId();
      }
    });
    return () => {
      active = false;
    };
  }, [loadDigitalId]);

  useEffect(() => {
    const stageEl = stageRef.current;
    const cardEl = cardExportRef.current;
    if (!stageEl || !cardEl) return;

    const recalc = () => {
      const available = stageEl.clientWidth;
      const nextScale = available > 0 ? Math.min(1, available / 620) : 1;
      setScale(nextScale);
      if (cardEl.offsetHeight > 0) {
        setIntrinsicHeight(cardEl.offsetHeight);
      }
    };

    recalc();
    const ro = new ResizeObserver(recalc);
    ro.observe(stageEl);
    ro.observe(cardEl);
    return () => ro.disconnect();
  }, [data]);

  const origin =
    typeof window !== "undefined" ? window.location.origin : "http://127.0.0.1:3000";

  const cardViewData: StudentIdCardViewData | null = useMemo(() => {
    if (!data) return null;
    return {
      credential_code: data.credential_code,
      public_token: data.public_token,
      verification_url: `${origin}/verify/student/${data.public_token}`,
      credential_status: data.credential_status,
      identity_verified: data.identity_verified,
      institution_verified: data.institution_verified,
      issued_at: data.issued_at,
      student_name: data.student_name,
      designation: data.designation,
      student_id: data.student_id,
      institution_name: data.institution_name,
      course: data.course,
      batch: data.batch,
      photo_url: data.photo_url,
      verified_competencies: data.verified_competencies,
      readiness: data.readiness,
      achievements: data.achievements,
      social_links: data.social_links,
    };
  }, [data, origin]);

  const verificationUrl = data ? `${origin}/verify/student/${data.public_token}` : "";

  async function handleExport(kind: "png" | "pdf") {
    if (!cardExportRef.current || !data || exportingType) return;
    setExportingType(kind);
    try {
      const filename =
        kind === "png"
          ? await downloadDigitalIdPng(cardExportRef.current, data.student_id)
          : await downloadDigitalIdPdf(cardExportRef.current, data.student_id);
      onNotify?.(`Exported ${filename}.`);
    } catch (err) {
      onFail?.(err);
      setError(err instanceof Error ? err.message : `Failed to export ${kind.toUpperCase()}.`);
    } finally {
      setExportingType(null);
    }
  }

  async function handlePhotoSelected(event: React.ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    setUploadingPhoto(true);
    setError(null);
    try {
      await tenantService.uploadStudentPhoto(instId, file);
      await loadDigitalId();
      onNotify?.("Updated Student ID portrait photograph.");
    } catch (err) {
      onFail?.(err);
      setError(err instanceof Error ? err.message : "Failed to upload student portrait.");
    } finally {
      setUploadingPhoto(false);
    }
  }

  async function handleRemovePhoto() {
    setUploadingPhoto(true);
    setError(null);
    try {
      await tenantService.deleteStudentPhoto(instId);
      await loadDigitalId();
      onNotify?.("Removed Student ID portrait photograph.");
    } catch (err) {
      onFail?.(err);
    } finally {
      setUploadingPhoto(false);
    }
  }

  async function handleTogglePrivacy(
    field: "show_photo_publicly" | "show_social_links_publicly",
    nextValue: boolean,
  ) {
    if (!data || savingPrivacy) return;
    setSavingPrivacy(true);
    try {
      const updated = await tenantService.updateDigitalIdPrivacy({ [field]: nextValue }, instId);
      setData(updated);
      onNotify?.("Updated public QR verification privacy preferences.");
    } catch (err) {
      onFail?.(err);
    } finally {
      setSavingPrivacy(false);
    }
  }

  async function handleCopyVerificationLink() {
    if (!verificationUrl) return;
    try {
      await navigator.clipboard.writeText(verificationUrl);
      setCopiedLink(true);
      onNotify?.("Copied public QR verification URL.");
      setTimeout(() => setCopiedLink(false), 2500);
    } catch {
      setCopiedLink(false);
    }
  }

  if (loading) {
    return (
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="flex h-[760px] items-center justify-center rounded-3xl border-2 border-[#151313] bg-[#f7f7f5] lg:col-span-7">
          <div className="text-center text-sm font-semibold text-[#4a4746]">
            Generating cryptographic Student Digital Identity Card...
          </div>
        </div>
        <div className="h-[460px] animate-pulse rounded-3xl border-2 border-[#151313] bg-white lg:col-span-5" />
      </div>
    );
  }

  if (error && !data) {
    return (
      <Panel
        title="Digital Identity Card Unavailable"
        subtitle="Complete institutional student onboarding before issuing a verified identity credential."
      >
        <InlineAlert tone="error" message={error} />
        <div className="mt-4 flex flex-wrap gap-2.5">
          <Button variant="primary" onClick={() => void loadDigitalId()}>
            <RefreshCw className="h-4 w-4" />
            Retry
          </Button>
          {onNavigateTab ? (
            <Button variant="secondary" onClick={() => onNavigateTab("profile")}>
              Open My Profile &amp; Onboarding
            </Button>
          ) : null}
        </div>
      </Panel>
    );
  }

  if (!data || !cardViewData) return null;

  return (
    <div className="space-y-6">
      {error ? <InlineAlert tone="error" message={error} onDismiss={() => setError(null)} /> : null}

      <div className="grid items-start gap-7 lg:grid-cols-12">
        {/* Card Showcase Column */}
        <div className="min-w-0 lg:col-span-7">
          <div className="overflow-hidden rounded-3xl border-2 border-[#151313] bg-[#f4f1ea] p-4 sm:p-7 shadow-[0_6px_0_#151313]">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Badge tone="lavender">Live Credential Preview</Badge>
                <span className="font-mono text-xs font-semibold text-[#4a4746]">
                  {data.credential_code}
                </span>
              </div>
              <Button variant="secondary" size="sm" onClick={() => void loadDigitalId()}>
                <RefreshCw className="h-3.5 w-3.5" />
                Sync Latest Records
              </Button>
            </div>

            {/* Responsive scaled wrapper preserving true 620px proportions & zero mobile overflow */}
            <div
              ref={stageRef}
              className="relative mx-auto w-full max-w-[620px] overflow-hidden"
              style={{ height: `${Math.ceil(intrinsicHeight * scale) + 12}px` }}
            >
              <div
                style={{
                  position: "absolute",
                  top: 0,
                  left: "50%",
                  width: "620px",
                  transform: `translateX(-50%) scale(${scale})`,
                  transformOrigin: "top center",
                }}
              >
                <StudentIdCard data={cardViewData} cardRef={cardExportRef} showLanyard />
              </div>
            </div>
          </div>
        </div>

        {/* Actions, Privacy, Portrait & Verification Controls */}
        <div className="min-w-0 space-y-5 lg:col-span-5">
          <Panel
            title="Credential Actions & Export"
            subtitle="Download high-resolution PNG or print-ready PDF preserving exact lanyard geometry and scannable QR verification."
            highlight="lavender"
            action={
              <StatusBadge
                tone={
                  data.credential_status === "verified"
                    ? "success"
                    : data.credential_status === "revoked" || data.credential_status === "expired"
                      ? "danger"
                      : "warning"
                }
              >
                {data.credential_status === "verified" ? (
                  <ShieldCheck className="h-3 w-3" />
                ) : (
                  <ShieldAlert className="h-3 w-3" />
                )}
                {data.credential_status === "verified"
                  ? "Verified Active"
                  : data.credential_status.replaceAll("_", " ")}
              </StatusBadge>
            }
          >
            <div className="space-y-3">
              <div className="grid gap-2.5 sm:grid-cols-2">
                <Button
                  variant="primary"
                  disabled={exportingType !== null}
                  onClick={() => void handleExport("png")}
                  data-testid="download-digital-id-png"
                >
                  <Download className="h-4 w-4" />
                  {exportingType === "png" ? "Rendering PNG..." : "Download PNG"}
                </Button>
                <Button
                  variant="ink"
                  disabled={exportingType !== null}
                  onClick={() => void handleExport("pdf")}
                  data-testid="download-digital-id-pdf"
                >
                  <FileDown className="h-4 w-4" />
                  {exportingType === "pdf" ? "Generating PDF..." : "Download PDF"}
                </Button>
              </div>

              <div className="flex flex-wrap gap-2 pt-1">
                <Button
                  variant="secondary"
                  size="sm"
                  onClick={() => void handleCopyVerificationLink()}
                  data-testid="copy-verify-url"
                >
                  {copiedLink ? <Check className="h-3.5 w-3.5 text-[#146c43]" /> : <Copy className="h-3.5 w-3.5" />}
                  {copiedLink ? "Verification URL Copied" : "Copy Verification URL"}
                </Button>

                <Link
                  href={`/verify/student/${encodeURIComponent(data.public_token)}`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex h-9 items-center gap-1.5 rounded-xl border border-[#151313] bg-white px-3 text-xs font-bold text-[#151313] hover:bg-[#efeee9]"
                  data-testid="open-public-verify-link"
                >
                  <ExternalLink className="h-3.5 w-3.5" />
                  Open Public Verify Page
                </Link>
              </div>

              <dl className="mt-2 grid grid-cols-2 gap-3 rounded-2xl border border-[#e2dfd7] bg-[#f7f7f5] p-3.5 text-xs">
                <div>
                  <dt className="text-[#6e6a68]">Issued On</dt>
                  <dd className="mt-0.5 font-semibold text-[#151313]">
                    {new Date(data.issued_at).toLocaleDateString()}
                  </dd>
                </div>
                <div>
                  <dt className="text-[#6e6a68]">Identity Verification</dt>
                  <dd className="mt-0.5 font-semibold text-[#151313]">
                    {data.identity_verified ? "Verified by Institution" : "Pending T&P Check"}
                  </dd>
                </div>
              </dl>
            </div>
          </Panel>

          {/* Student Photo Upload */}
          <Panel
            title="Portrait Photograph"
            subtitle="PNG or JPEG up to 2 MB. Served securely over your institution boundary and embedded cleanly in PNG/PDF exports."
          >
            <input
              ref={fileInputRef}
              type="file"
              accept="image/png,image/jpeg"
              className="hidden"
              onChange={(e) => void handlePhotoSelected(e)}
              data-testid="digital-id-photo-input"
            />
            <div className="flex flex-wrap items-center gap-2.5">
              <Button
                variant="lavender"
                size="sm"
                disabled={uploadingPhoto}
                onClick={() => fileInputRef.current?.click()}
              >
                <Camera className="h-4 w-4" />
                {uploadingPhoto
                  ? "Uploading..."
                  : data.has_photo
                    ? "Replace Portrait Photo"
                    : "Upload Portrait Photo"}
              </Button>
              {data.has_photo ? (
                <Button
                  variant="secondary"
                  size="sm"
                  disabled={uploadingPhoto}
                  onClick={() => void handleRemovePhoto()}
                >
                  <Trash2 className="h-3.5 w-3.5 text-[#a61d14]" />
                  Remove Photo
                </Button>
              ) : null}
            </div>
          </Panel>

          {/* Public QR Privacy Preferences */}
          <Panel
            title="Public QR Privacy Controls"
            subtitle="Control what external verifiers and recruiters can see when scanning your QR code."
          >
            <div className="space-y-3 text-xs">
              <div className="flex items-center justify-between gap-3 rounded-xl border border-[#e2dfd7] bg-[#f7f7f5] px-3.5 py-2.5">
                <div className="flex items-center gap-2">
                  {data.show_photo_publicly ? (
                    <Eye className="h-4 w-4 text-[#146c43]" />
                  ) : (
                    <EyeOff className="h-4 w-4 text-[#6e6a68]" />
                  )}
                  <div>
                    <p className="font-semibold text-[#151313]">Show Portrait Publicly</p>
                    <p className="text-[#6e6a68]">Display photo on `/verify/student/...` scans</p>
                  </div>
                </div>
                <Button
                  size="sm"
                  variant={data.show_photo_publicly ? "ink" : "secondary"}
                  disabled={savingPrivacy}
                  onClick={() => void handleTogglePrivacy("show_photo_publicly", !data.show_photo_publicly)}
                >
                  {data.show_photo_publicly ? "Visible" : "Hidden"}
                </Button>
              </div>

              <div className="flex items-center justify-between gap-3 rounded-xl border border-[#e2dfd7] bg-[#f7f7f5] px-3.5 py-2.5">
                <div className="flex items-center gap-2">
                  <Lock className="h-4 w-4 text-[#5a3494]" />
                  <div>
                    <p className="font-semibold text-[#151313]">Show Social Verification Links</p>
                    <p className="text-[#6e6a68]">Expose GitHub, LinkedIn &amp; Portfolio publicly</p>
                  </div>
                </div>
                <Button
                  size="sm"
                  variant={data.show_social_links_publicly ? "ink" : "secondary"}
                  disabled={savingPrivacy}
                  onClick={() =>
                    void handleTogglePrivacy("show_social_links_publicly", !data.show_social_links_publicly)
                  }
                >
                  {data.show_social_links_publicly ? "Visible" : "Hidden"}
                </Button>
              </div>

              <p className="rounded-xl border border-[#e6e1d7] bg-white px-3 py-2 text-[11px] leading-relaxed text-[#4a4746]">
                Strict public verification policy: personal email, phone number, private notes,
                internal review logs, and unverified/pending skills are never disclosed publicly.
              </p>
            </div>
          </Panel>

          {/* Pending / Unverified Skills Disclosure */}
          {data.unverified_skills_total > 0 ? (
            <Panel
              title={`Pending Skills Excluded (${data.unverified_skills_total})`}
              subtitle="Only T&P / human-verified competencies appear on your Digital Identity Card."
            >
              <div className="flex flex-wrap gap-2">
                {data.unverified_competencies.slice(0, 6).map((item, idx) => (
                  <Badge key={`${item.skill_name}-${idx}`} tone="warning">
                    <AlertTriangle className="h-3 w-3" />
                    {item.skill_name} · {item.verification_state.replaceAll("_", " ")}
                  </Badge>
                ))}
              </div>
            </Panel>
          ) : null}
        </div>
      </div>
    </div>
  );
}
