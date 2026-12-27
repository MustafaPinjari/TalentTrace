"use client";

import Image from "next/image";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Award, CheckCircle2, ShieldAlert, ArrowLeft } from "lucide-react";

import { env } from "@/config/env";
import { BrandMark } from "@/components/ui/BrandMark";

interface VerifiedBadgeResult {
  verified: boolean;
  revoked?: boolean;
  verification_code: string;
  badge_name: string;
  description?: string;
  category?: string;
  rarity?: string;
  image_path?: string;
  institution_id?: string;
  institution_name: string;
  holder: string;
  earned_at: string;
  verification_requirement: string;
  detail?: string;
}

export default function PublicVerifyBadgePage() {
  const params = useParams<{ code: string }>();
  const code = typeof params?.code === "string" ? params.code : "";
  const [loading, setLoading] = useState(() => Boolean(code));
  const [result, setResult] = useState<VerifiedBadgeResult | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!code) return;
    let cancelled = false;
    fetch(`${env.coreApiUrl}/badges/verify/${encodeURIComponent(code)}/`)
      .then(async (res) => {
        const body = (await res.json()) as VerifiedBadgeResult;
        if (!cancelled) {
          if (res.ok && body.verified) {
            setResult(body);
            setErrorMsg(null);
          } else {
            setErrorMsg(body.detail ?? "Badge verification record not found or revoked.");
          }
        }
      })
      .catch(() => {
        if (!cancelled) {
          setErrorMsg("Unable to reach TalentTrace verification service right now.");
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [code]);

  return (
    <div className="min-h-screen bg-[#f7f7f5] px-4 py-10 text-[#151313]">
      <div className="mx-auto max-w-2xl space-y-6">
        <header className="flex items-center justify-between">
          <Link href="/" className="inline-flex items-center gap-2 text-sm font-bold text-[#151313]">
            <BrandMark size={32} showWordmark />
          </Link>
          <Link
            href="/login"
            className="inline-flex items-center gap-1.5 rounded-full border border-[#151313]/15 bg-white px-4 py-2 text-xs font-bold hover:bg-[#151313]/5"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Workspace Login
          </Link>
        </header>

        <main className="rounded-[24px] border-2 border-[#151313] bg-white p-8 shadow-[6px_6px_0_0_#151313]">
          <div className="mb-4 inline-flex items-center gap-2 rounded-full bg-[#be94f5]/25 px-3 py-1 text-xs font-bold uppercase tracking-wider text-[#151313]">
            <Award className="h-3.5 w-3.5" />
            Cryptographic Credential Check
          </div>

          {loading ? (
            <div className="py-12 text-center text-sm font-medium text-[#6e6b68]">
              Verifying cryptographic badge identifier {code}...
            </div>
          ) : result ? (
            <div className="space-y-6">
              <div className="flex flex-col gap-5 sm:flex-row sm:items-center">
                {result.image_path ? (
                  <Image
                    src={result.image_path}
                    alt={result.badge_name}
                    width={96}
                    height={96}
                    unoptimized
                    className="h-24 w-24 shrink-0 rounded-2xl border-2 border-[#151313] bg-[#f7f7f5] object-contain p-2"
                  />
                ) : null}
                <div className="space-y-1.5">
                  <div className="inline-flex items-center gap-1.5 rounded-full bg-emerald-100 px-3 py-1 text-xs font-bold text-emerald-900">
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    Verified Institutional Credential
                  </div>
                  <h1 className="text-2xl font-extrabold tracking-tight">{result.badge_name}</h1>
                  <p className="text-sm text-[#4f4c49]">
                    Issued by <span className="font-bold text-[#151313]">{result.institution_name}</span>
                  </p>
                </div>
              </div>

              <dl className="grid gap-4 rounded-2xl border border-[#151313]/15 bg-[#f7f7f5] p-5 sm:grid-cols-2">
                <div>
                  <dt className="text-xs font-bold uppercase tracking-wider text-[#6e6b68]">Holder</dt>
                  <dd className="mt-1 text-sm font-bold">{result.holder}</dd>
                </div>
                <div>
                  <dt className="text-xs font-bold uppercase tracking-wider text-[#6e6b68]">Earned At</dt>
                  <dd className="mt-1 text-sm font-bold">{new Date(result.earned_at).toLocaleString()}</dd>
                </div>
                <div>
                  <dt className="text-xs font-bold uppercase tracking-wider text-[#6e6b68]">Category / Rarity</dt>
                  <dd className="mt-1 text-sm font-bold capitalize">
                    {result.category ?? "Technical"} &bull; {result.rarity ?? "Verified"}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs font-bold uppercase tracking-wider text-[#6e6b68]">Verification Code</dt>
                  <dd className="mt-1 break-all font-mono text-xs">{result.verification_code}</dd>
                </div>
              </dl>

              <div className="rounded-xl border border-[#151313]/10 bg-[#fccc42]/20 p-4 text-sm">
                <p className="font-bold text-[#151313]">Verification Requirement</p>
                <p className="mt-1 text-[#4f4c49]">{result.verification_requirement}</p>
              </div>
            </div>
          ) : (
            <div className="space-y-4 py-6">
              <div className="inline-flex items-center gap-2 rounded-full bg-rose-100 px-3 py-1 text-xs font-bold text-rose-900">
                <ShieldAlert className="h-4 w-4" />
                Verification Failed
              </div>
              <h1 className="text-2xl font-extrabold">Credential Could Not Be Verified</h1>
              <p className="text-sm text-[#4f4c49]">{errorMsg}</p>
              <p className="font-mono text-xs text-[#6e6b68]">Checked code: {code || "—"}</p>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
