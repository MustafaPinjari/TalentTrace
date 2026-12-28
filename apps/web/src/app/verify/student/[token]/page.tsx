"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useMemo, useRef, useState } from "react";
import { ArrowLeft, BadgeCheck, CheckCircle2, Lock, ShieldAlert, ShieldCheck, XCircle } from "lucide-react";

import { BrandMark } from "@/components/ui/BrandMark";
import { StudentIdCard, type StudentIdCardViewData } from "@/features/digital-id/StudentIdCard";
import { tenantService } from "@/services/talenttrace";
import { ApiClientError } from "@/lib/api-client";
import type { PublicStudentVerifyPayload } from "@/types/domain";

export default function PublicStudentVerifyPage() {
  const params = useParams<{ token: string }>();
  const token = typeof params?.token === "string" ? params.token : "";

  const [loading, setLoading] = useState(() => Boolean(token));
  const [payload, setPayload] = useState<PublicStudentVerifyPayload | null>(null);
  const [errorDetail, setErrorDetail] = useState<string | null>(() =>
    token ? null : "Verification token is missing.",
  );

  const stageRef = useRef<HTMLDivElement | null>(null);
  const cardRef = useRef<HTMLDivElement | null>(null);
  const [scale, setScale] = useState(1);
  const [intrinsicHeight, setIntrinsicHeight] = useState(960);

  useEffect(() => {
    if (!token) {
      return;
    }
    let active = true;

    tenantService
      .getPublicStudentVerify(token)
      .then((res) => {
        if (!active) return;
        setPayload(res);
        setErrorDetail(null);
      })
      .catch((err) => {
        if (!active) return;
        if (err instanceof ApiClientError) {
          setErrorDetail(err.message);
        } else {
          setErrorDetail("Unable to reach TalentTrace verification endpoint.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [token]);

  useEffect(() => {
    const stageEl = stageRef.current;
    const innerEl = cardRef.current;
    if (!stageEl || !innerEl) return;

    const recalc = () => {
      const available = stageEl.clientWidth;
      const nextScale = available > 0 ? Math.min(1, available / 620) : 1;
      setScale(nextScale);
      if (innerEl.offsetHeight > 0) {
        setIntrinsicHeight(innerEl.offsetHeight);
      }
    };

    recalc();
    const ro = new ResizeObserver(recalc);
    ro.observe(stageEl);
    ro.observe(innerEl);
    return () => ro.disconnect();
  }, [payload]);

  const origin =
    typeof window !== "undefined" ? window.location.origin : "http://127.0.0.1:3000";

  const cardViewData: StudentIdCardViewData | null = useMemo(() => {
    if (!payload) return null;
    return {
      credential_code: payload.credential_code,
      public_token: token,
      verification_url: `${origin}/verify/student/${token}`,
      credential_status: payload.credential_status,
      identity_verified: payload.identity_verified,
      institution_verified: payload.institution_verified,
      issued_at: payload.issued_at,
      student_name: payload.student_name,
      designation: payload.designation || "VERIFIED STUDENT",
      student_id: payload.student_id_masked || payload.credential_code,
      institution_name: payload.institution_name,
      course: payload.course || "Verified Academic Program",
      batch: payload.batch || "Academic Cohort",
      photo_url: payload.photo_url,
      verified_competencies: payload.verified_competencies ?? [],
      readiness: payload.readiness ?? {
        score: null,
        status: "assessment_pending",
        label: "Assessment Pending",
        career_label: "Verification Record",
      },
      achievements: payload.achievements ?? [
        { key: "hackathon_participation", label: "Hackathon Participation", count: 0, verified: true },
        { key: "project_excellence", label: "Project Excellence", count: 0, verified: true },
        { key: "verified_certifications", label: "Verified Certifications", count: 0, verified: true },
        { key: "leadership_recognition", label: "Leadership Recognition", count: 0, verified: true },
      ],
      social_links: payload.social_links ?? {},
    };
  }, [origin, payload, token]);

  return (
    <div className="min-h-screen bg-[#f7f7f5] px-4 py-8 text-[#151313]">
      <div className="mx-auto max-w-5xl space-y-6">
        <header className="flex flex-wrap items-center justify-between gap-3">
          <Link href="/" className="inline-flex items-center gap-2 text-sm font-bold text-[#151313]">
            <BrandMark size={34} showWordmark />
          </Link>
          <Link
            href="/login"
            className="inline-flex items-center gap-1.5 rounded-full border-2 border-[#151313] bg-white px-4 py-2 text-xs font-bold shadow-[0_2px_0_#151313] hover:bg-[#efeee9]"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Enter TalentTrace Workspace
          </Link>
        </header>

        {loading ? (
          <div className="rounded-3xl border-2 border-[#151313] bg-white p-12 text-center shadow-[0_4px_0_#151313]">
            <p className="text-sm font-semibold text-[#4a4746]">
              Validating public Student Identity Credential...
            </p>
          </div>
        ) : errorDetail || !payload || !cardViewData ? (
          <div className="mx-auto max-w-xl rounded-3xl border-2 border-[#151313] bg-white p-8 text-center shadow-[0_4px_0_#151313]">
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-[#fee4e2] text-[#a61d14]">
              <XCircle className="h-6 w-6" />
            </div>
            <h1 className="mt-4 text-2xl font-extrabold text-[#151313]">
              Unrecognized Student Credential
            </h1>
            <p className="mt-2 text-sm text-[#4a4746]">
              {errorDetail ?? "This verification token does not match any active TalentTrace student credential."}
            </p>
          </div>
        ) : (
          <div className="grid items-start gap-7 lg:grid-cols-12">
            {/* Verification Audit Summary */}
            <div className="min-w-0 space-y-4 lg:col-span-5">
              <div className="rounded-3xl border-2 border-[#151313] bg-white p-6 shadow-[0_4px_0_#151313]">
                {payload.credential_status === "verified" ? (
                  <div className="inline-flex items-center gap-1.5 rounded-full bg-[#dcf7e8] px-3 py-1 text-xs font-bold text-[#146c43]">
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    Verified Student Identity Credential
                  </div>
                ) : payload.credential_status === "revoked" || payload.credential_status === "expired" ? (
                  <div className="inline-flex items-center gap-1.5 rounded-full bg-[#fee4e2] px-3 py-1 text-xs font-bold text-[#a61d14]">
                    <ShieldAlert className="h-3.5 w-3.5" />
                    Credential {payload.credential_status.toUpperCase()}
                  </div>
                ) : (
                  <div className="inline-flex items-center gap-1.5 rounded-full bg-[#fef3c7] px-3 py-1 text-xs font-bold text-[#7c4d00]">
                    <ShieldAlert className="h-3.5 w-3.5" />
                    Institutional Verification Pending
                  </div>
                )}

                <h1 className="mt-3 text-2xl font-extrabold tracking-tight text-[#151313]">
                  {payload.student_name}
                </h1>
                <p className="mt-1 text-sm font-medium text-[#4a4746]">
                  Issued by <strong className="text-[#151313]">{payload.institution_name}</strong>
                </p>

                {payload.credential_status === "revoked" ? (
                  <div className="mt-4 rounded-2xl border border-[#f59d96] bg-[#fee4e2] p-4 text-xs text-[#a61d14]">
                    <p className="font-bold">This digital credential has been revoked.</p>
                    {payload.revocation_reason ? (
                      <p className="mt-1">Reason: {payload.revocation_reason}</p>
                    ) : null}
                  </div>
                ) : null}

                <dl className="mt-5 space-y-2.5 rounded-2xl border border-[#e2dfd7] bg-[#f7f7f5] p-4 text-xs">
                  <div className="flex justify-between gap-2">
                    <dt className="text-[#6e6a68]">Credential ID</dt>
                    <dd className="font-mono font-bold text-[#151313]">{payload.credential_code}</dd>
                  </div>
                  <div className="flex justify-between gap-2">
                    <dt className="text-[#6e6a68]">Issued Date</dt>
                    <dd className="font-semibold text-[#151313]">
                      {new Date(payload.issued_at).toLocaleDateString()}
                    </dd>
                  </div>
                  <div className="flex justify-between gap-2">
                    <dt className="text-[#6e6a68]">Identity Check</dt>
                    <dd className="inline-flex items-center gap-1 font-semibold text-[#151313]">
                      <ShieldCheck className="h-3.5 w-3.5 text-[#146c43]" />
                      {payload.identity_verified ? "Verified" : "Pending"}
                    </dd>
                  </div>
                  <div className="flex justify-between gap-2">
                    <dt className="text-[#6e6a68]">Institution Status</dt>
                    <dd className="inline-flex items-center gap-1 font-semibold text-[#5a3494]">
                      <BadgeCheck className="h-3.5 w-3.5" />
                      {payload.institution_verified ? "Accredited Active Tenant" : "Inactive"}
                    </dd>
                  </div>
                </dl>

                <div className="mt-4 flex items-start gap-2 rounded-2xl border border-[#e6e1d7] bg-white p-3 text-[11px] leading-relaxed text-[#4a4746]">
                  <Lock className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#5a3494]" />
                  <span>
                    Verified live against TalentTrace institutional records. Private contact details,
                    unverified claims, and full student identifiers are omitted per student privacy rules.
                  </span>
                </div>
              </div>
            </div>

            {/* Verified Credential Card Rendering */}
            <div className="min-w-0 lg:col-span-7">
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
                  <StudentIdCard data={cardViewData} cardRef={cardRef} showLanyard={false} />
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
