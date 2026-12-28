"use client";

import React, { useMemo } from "react";
import {
  Award,
  BadgeCheck,
  Building2,
  Calendar,
  Check,
  Code2,
  Crown,
  FileBadge2,
  Globe,
  GraduationCap,
  IdCard,
  Layers,
  ShieldAlert,
  ShieldCheck,
  ShieldQuestion,
  Trophy,
} from "lucide-react";

import type {
  DigitalCredentialStatus,
  DigitalIdAchievementBlock,
  DigitalIdCompetencyItem,
  DigitalIdReadinessSummary,
  DigitalIdSocialLinks,
} from "@/types/domain";
import { IdCardRibbon } from "./IdCardRibbon";
import { QrVerificationSection } from "./QrVerificationSection";

export interface StudentIdCardViewData {
  credential_code: string;
  public_token: string;
  verification_url: string;
  credential_status: DigitalCredentialStatus;
  identity_verified: boolean;
  institution_verified: boolean;
  issued_at: string;
  student_name: string;
  designation: string;
  student_id: string;
  institution_name: string;
  course: string;
  batch: string;
  photo_url: string | null;
  verified_competencies: DigitalIdCompetencyItem[];
  readiness: DigitalIdReadinessSummary;
  achievements: DigitalIdAchievementBlock[];
  social_links: DigitalIdSocialLinks;
}

interface StudentIdCardProps {
  data: StudentIdCardViewData;
  cardRef?: React.RefObject<HTMLDivElement | null>;
  showLanyard?: boolean;
}

function splitNameLines(fullName: string): string[] {
  const parts = fullName.trim().toUpperCase().split(/\s+/).filter(Boolean);
  if (parts.length <= 1) return [parts[0] || "STUDENT"];
  if (parts.length === 2) return parts;
  return [parts[0], parts.slice(1).join(" ")];
}

function getInitials(fullName: string): string {
  const parts = fullName.trim().split(/\s+/).filter(Boolean);
  if (!parts.length) return "TT";
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}

function CompetencyBar({ item }: { item: DigitalIdCompetencyItem }) {
  const widthPct = Math.max(12, Math.min(100, item.progress_percent));
  const useVerifiedCheck =
    item.proficiency === "beginner" &&
    (item.skill_name.toLowerCase().includes("communication") || item.confidence_score >= 0.85);

  return (
    <div className="grid grid-cols-[106px_1fr_76px] items-center gap-2.5 text-[12px]">
      <span className="truncate font-semibold text-[#151313]" title={item.skill_name}>
        {item.skill_name}
      </span>

      <div className="h-[7px] w-full overflow-hidden rounded-full bg-[#ECE8DF]">
        <div
          className="h-full rounded-full"
          style={{
            width: `${widthPct}%`,
            background: "linear-gradient(90deg, #FF5734 0%, #D972A2 62%, #BE94F5 100%)",
          }}
        />
      </div>

      <div className="flex items-center justify-end">
        {useVerifiedCheck ? (
          <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-[#151313]">
            <span className="inline-flex h-3.5 w-3.5 items-center justify-center rounded-full bg-[#6E34C8] text-white">
              <Check className="h-2.5 w-2.5 stroke-[3]" />
            </span>
            Verified
          </span>
        ) : (
          <span className="text-[11px] font-medium text-[#3b3736]">{item.proficiency_label}</span>
        )}
      </div>
    </div>
  );
}

function AchievementTile({ block }: { block: DigitalIdAchievementBlock }) {
  const theme = useMemo(() => {
    switch (block.key) {
      case "hackathon_participation":
        return {
          bg: "#F3EAFE",
          border: "#E5D3FA",
          iconBg: "#7B45DA",
          iconColor: "#FFFFFF",
          titleLine1: "Hackathon",
          titleLine2: "Participation",
          Icon: Code2,
          formatCount: (n: number) => (n > 1 ? `${n}×` : String(n)),
        };
      case "project_excellence":
        return {
          bg: "#FEF1D6",
          border: "#F9E0AC",
          iconBg: "transparent",
          iconColor: "#F29D22",
          titleLine1: "Project",
          titleLine2: "Excellence",
          Icon: Layers,
          formatCount: (n: number) => (n > 1 ? `${n}×` : String(n)),
        };
      case "verified_certifications":
        return {
          bg: "#FDF0CF",
          border: "#F6DF9F",
          iconBg: "transparent",
          iconColor: "#EEB22B",
          titleLine1: "Verified",
          titleLine2: "Certifications",
          Icon: FileBadge2,
          formatCount: (n: number) => String(n),
        };
      case "leadership_recognition":
      default:
        return {
          bg: "#FCECE8",
          border: "#F7D3C9",
          iconBg: "transparent",
          iconColor: "#FF643B",
          titleLine1: "Leadership",
          titleLine2: "Recognition",
          Icon: Crown,
          formatCount: (n: number) => String(n),
        };
    }
  }, [block.key]);

  const Icon = theme.Icon;

  return (
    <div
      className="flex flex-col items-center justify-center rounded-[13px] border px-2 py-2.5 text-center"
      style={{ backgroundColor: theme.bg, borderColor: theme.border }}
    >
      {block.key === "hackathon_participation" ? (
        <div
          className="mb-1 flex h-6 w-8 items-center justify-center rounded-full"
          style={{ backgroundColor: theme.iconBg, color: theme.iconColor }}
        >
          <Icon className="h-3.5 w-3.5 stroke-[2.5]" />
        </div>
      ) : (
        <div className="mb-1 flex h-6 items-center justify-center" style={{ color: theme.iconColor }}>
          <Icon className="h-5 w-5 stroke-[2.3]" />
        </div>
      )}
      <p className="tt-tabular text-[15px] leading-none font-extrabold text-[#151313]">
        {theme.formatCount(block.count)}
      </p>
      <p className="mt-1 text-[10px] leading-[1.18] font-medium text-[#272423]">
        {theme.titleLine1}
        <br />
        {theme.titleLine2}
      </p>
    </div>
  );
}

function ReadinessDonut({ readiness }: { readiness: DigitalIdReadinessSummary }) {
  const isReady =
    (readiness.status === "scored" || readiness.status === "ready") &&
    readiness.score !== null;
  const score = isReady ? Math.max(0, Math.min(100, readiness.score ?? 0)) : 0;
  const r = 34;
  const circumference = 2 * Math.PI * r;
  const filledLen = (score / 100) * circumference;

  return (
    <div className="flex flex-col items-center text-center">
      <div className="relative flex h-[86px] w-[86px] items-center justify-center">
        <svg viewBox="0 0 84 84" className="h-full w-full -rotate-90">
          <defs>
            <linearGradient id="ttReadinessArc" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#FF5734" />
              <stop offset="52%" stopColor="#FCCC42" />
              <stop offset="100%" stopColor="#BE94F5" />
            </linearGradient>
          </defs>
          <circle
            cx="42"
            cy="42"
            r={r}
            fill="none"
            stroke="#ECE7DD"
            strokeWidth="8.5"
          />
          {isReady ? (
            <circle
              cx="42"
              cy="42"
              r={r}
              fill="none"
              stroke="url(#ttReadinessArc)"
              strokeWidth="8.5"
              strokeLinecap="round"
              strokeDasharray={`${filledLen} ${circumference}`}
            />
          ) : null}
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          {isReady ? (
            <>
              <span className="tt-tabular text-[25px] leading-none font-extrabold text-[#151313]">
                {score}
              </span>
              <span className="mt-0.5 text-[11px] leading-none font-bold text-[#4a4746]">
                /100
              </span>
            </>
          ) : (
            <span className="px-2 text-[10px] leading-tight font-bold text-[#6e6a68]">
              Pending
            </span>
          )}
        </div>
      </div>

      <p className="mt-2 text-[13px] leading-[1.1] font-extrabold tracking-tight uppercase text-[#151313]">
        PLACEMENT
        <br />
        READINESS
      </p>

      <div className="mt-1.5 rounded-full bg-[#DFC9FC] px-2.5 py-0.5 text-[9px] font-bold tracking-[0.04em] uppercase text-[#3C1B75]">
        {isReady ? readiness.career_label : "ASSESSMENT PENDING"}
      </div>

      <p className="mt-1.5 max-w-[175px] text-[9.5px] leading-[1.35] font-medium text-[#4a4746]">
        {isReady
          ? "Skills • Projects • Assessments • Achievements"
          : "Complete an assessment to compute readiness score"}
      </p>
    </div>
  );
}

/**
 * Pixel-accurate reproduction of the vertical TalentTrace Verified Student Identity Card
 * at a locked 620px design canvas (scaled cleanly when embedded in narrow viewports).
 */
export function StudentIdCard({ data, cardRef, showLanyard = true }: StudentIdCardProps) {
  const nameLines = splitNameLines(data.student_name);
  const socialEntries = useMemo(() => {
    const out: Array<{ key: "github" | "linkedin" | "portfolio"; label: string; href: string }> = [];
    if (data.social_links?.github) {
      out.push({ key: "github", label: "GitHub", href: data.social_links.github });
    }
    if (data.social_links?.linkedin) {
      out.push({ key: "linkedin", label: "LinkedIn", href: data.social_links.linkedin });
    }
    if (data.social_links?.portfolio) {
      out.push({ key: "portfolio", label: "Portfolio", href: data.social_links.portfolio });
    }
    return out;
  }, [data.social_links]);

  const isRevoked = data.credential_status === "revoked";
  const isExpired = data.credential_status === "expired";

  return (
    <div
      ref={cardRef}
      className="flex w-[620px] flex-col items-center bg-transparent text-[#151313]"
      style={{ fontFamily: "'Kodchasan', sans-serif" }}
    >
      {showLanyard ? <IdCardRibbon /> : null}

      {/* Main Physical Credential Card */}
      <div
        className="relative w-[620px] overflow-hidden rounded-[28px] border border-[#E7E2D8] bg-[#FAF8F4]"
        style={{
          boxShadow:
            "0 22px 48px -12px rgba(21, 19, 19, 0.22), 0 6px 18px -4px rgba(21, 19, 19, 0.10), inset 0 1px 0 rgba(255,255,255,0.95)",
        }}
      >
        {/* Top-Left Lavender & Top-Right Coral/Yellow Decorative Waves */}
        <svg
          viewBox="0 0 620 155"
          className="pointer-events-none absolute top-0 left-0 z-0 w-full"
          fill="none"
          preserveAspectRatio="none"
        >
          {/* Top-left lavender curve waves */}
          <path
            d="M0 0 H218 C176 48 112 72 0 120 Z"
            fill="#EDE0FE"
            fillOpacity="0.92"
          />
          <path
            d="M0 0 H155 C120 38 72 62 0 88 Z"
            fill="#D4B5FA"
            fillOpacity="0.58"
          />
          {/* Top-right coral & sunshine-yellow wave */}
          <path
            d="M415 0 H620 V126 C552 84 494 42 415 0 Z"
            fill="#FCCC42"
            fillOpacity="0.94"
          />
          <path
            d="M452 0 H620 V106 C562 72 512 36 452 0 Z"
            fill="#FF5734"
          />
        </svg>

        {/* Top center punched slot recessed hole */}
        <div className="relative z-10 flex justify-center pt-[16px]">
          <div
            className="h-[13px] w-[54px] rounded-full border border-[#D4CEC2] bg-[#ECE8DF]"
            style={{ boxShadow: "inset 0 2px 4px rgba(21, 19, 19, 0.18)" }}
          />
        </div>

        {/* Brand Header */}
        <div className="relative z-10 mt-2.5 flex flex-col items-center text-center">
          <div className="flex items-center gap-2.5">
            {/* Inline Vector TalentTrace T-Mark for crisp crossOrigin-safe export */}
            <svg viewBox="0 0 64 56" className="h-[34px] w-[40px]" fill="none">
              <defs>
                <linearGradient id="ttCardLogoCoral" x1="6" y1="6" x2="54" y2="28" gradientUnits="userSpaceOnUse">
                  <stop offset="0%" stopColor="#FF4F2B" />
                  <stop offset="65%" stopColor="#FF7E2B" />
                  <stop offset="100%" stopColor="#FCCC42" />
                </linearGradient>
                <linearGradient id="ttCardLogoPurple" x1="22" y1="20" x2="40" y2="54" gradientUnits="userSpaceOnUse">
                  <stop offset="0%" stopColor="#BE94F5" />
                  <stop offset="100%" stopColor="#773FE0" />
                </linearGradient>
              </defs>
              {/* Swoosh arc */}
              <path
                d="M11 36 C24 41 44 33 52 15"
                stroke="#BE94F5"
                strokeWidth="3.2"
                strokeLinecap="round"
                fill="none"
              />
              {/* Bottom purple pillar */}
              <path
                d="M23 23 H37 V43 C37 47.5 34 51 30 51 C26 51 23 47.5 23 43 V23 Z"
                fill="url(#ttCardLogoPurple)"
              />
              {/* Top coral/yellow canopy */}
              <path
                d="M7 18 C7 11.5 12 8 18.5 8 H51 C53.5 8 55 10.2 53.6 12.6 C49.5 19.5 41 24 30 24 H18 C11.5 24 7 22 7 18 Z"
                fill="url(#ttCardLogoCoral)"
              />
              {/* Sparkle star */}
              <path
                d="M52 2 L53.6 6.2 L57.8 7.8 L53.6 9.4 L52 13.6 L50.4 9.4 L46.2 7.8 L50.4 6.2 Z"
                fill="#FCCC42"
              />
            </svg>

            <span className="text-[28px] leading-none font-bold tracking-tight">
              <span className="text-[#151313]">Talent</span>
              <span className="text-[#FF5734]">Trace</span>
            </span>
          </div>

          <div className="mt-1 flex items-center gap-2 text-[10.5px] font-bold tracking-[0.16em] uppercase text-[#262322]">
            <span className="h-[1.5px] w-4 rounded bg-[#9E6DF2]" />
            <span>VERIFIED STUDENT IDENTITY</span>
            <span className="h-[1.5px] w-4 rounded bg-[#9E6DF2]" />
          </div>
        </div>

        {/* Revoked / Expired Safety Banner (when credential inactive) */}
        {(isRevoked || isExpired) ? (
          <div className="relative z-10 mx-7 mt-3 flex items-center justify-center gap-2 rounded-xl border border-[#F29B92] bg-[#FEE4E2] px-3 py-1.5 text-[11px] font-bold text-[#9A1B13]">
            <ShieldAlert className="h-3.5 w-3.5" />
            <span>
              {isRevoked
                ? "CREDENTIAL REVOKED BY INSTITUTION — NOT VALID FOR VERIFICATION"
                : "CREDENTIAL EXPIRED — RENEWAL REQUIRED"}
            </span>
          </div>
        ) : null}

        {/* Student Identity Section (Photo + Details) */}
        <div className="relative z-10 mx-7 mt-5 grid grid-cols-[158px_1fr] items-start gap-6">
          {/* Portrait with Lavender Frame Accent & Verification Shield */}
          <div className="relative">
            {/* Soft decorative lavender crescent & corner backdrop behind portrait */}
            <div
              className="pointer-events-none absolute -top-2 -left-2.5 h-[88px] w-[108px] rounded-[24px]"
              style={{ background: "linear-gradient(135deg, #D2B0FC 0%, #EFE5FE 100%)" }}
            />
            <div
              className="pointer-events-none absolute -bottom-2 -left-2.5 h-[96px] w-[124px] rounded-[26px]"
              style={{ background: "linear-gradient(135deg, #BE94F5 0%, #DEC6FD 100%)" }}
            />

            <div className="relative h-[182px] w-[158px] overflow-hidden rounded-[20px] border-[3px] border-white bg-[#DFD8CF] shadow-[0_6px_18px_rgba(21,19,19,0.12)]">
              {data.photo_url ? (
                // eslint-disable-next-line @next/next/no-img-element
                <img
                  src={data.photo_url}
                  alt={data.student_name}
                  className="h-full w-full object-cover"
                />
              ) : (
                <div className="flex h-full w-full flex-col items-center justify-center bg-gradient-to-br from-[#F2EAFE] via-[#FAF8F4] to-[#FEF1D6] text-center">
                  <span className="text-[40px] font-extrabold tracking-tight text-[#5a3494]">
                    {getInitials(data.student_name)}
                  </span>
                  <span className="mt-1 rounded-full bg-white/85 px-2.5 py-0.5 text-[9.5px] font-bold uppercase text-[#4a4746]">
                    No Photo Uploaded
                  </span>
                </div>
              )}
            </div>

            {/* Bottom-right Verification Shield Badge */}
            <div
              title={
                data.identity_verified
                  ? "Student identity verified by institution"
                  : "Institutional identity verification pending"
              }
              className="absolute -right-2 -bottom-2 flex h-[40px] w-[36px] items-center justify-center drop-shadow-[0_3px_6px_rgba(21,19,19,0.22)]"
            >
              <svg viewBox="0 0 36 40" className="h-full w-full" fill="none">
                <path
                  d="M18 1.5 L33 7.2 V18.5 C33 28.4 26.6 35.4 18 38.5 C9.4 35.4 3 28.4 3 18.5 V7.2 L18 1.5 Z"
                  fill={data.identity_verified ? "#FCCC42" : "#E6E2D8"}
                  stroke="#FFFFFF"
                  strokeWidth="2.4"
                />
              </svg>
              {data.identity_verified ? (
                <Check className="absolute h-4 w-4 stroke-[3.2] text-white" />
              ) : (
                <ShieldQuestion className="absolute h-4 w-4 stroke-[2.4] text-[#6e6a68]" />
              )}
            </div>
          </div>

          {/* Right Identity Text Column */}
          <div className="min-w-0 pt-0.5">
            <h2 className="text-[28px] leading-[1.06] font-extrabold tracking-tight uppercase text-[#151313]">
              {nameLines.map((line, idx) => (
                <span key={idx} className="block truncate">
                  {line}
                </span>
              ))}
            </h2>

            <div className="mt-2 inline-flex max-w-full items-center rounded-full bg-[#DFC9FC] px-3.5 py-1 text-[10.5px] font-bold tracking-[0.04em] uppercase text-[#36166A]">
              <span className="truncate">{data.designation}</span>
            </div>

            <dl className="mt-3 space-y-1.5 text-[12.5px] font-medium text-[#221F1E]">
              <div className="flex items-center gap-2.5">
                <Building2 className="h-[15px] w-[15px] shrink-0 text-[#8651E4]" />
                <dd className="truncate font-semibold">{data.institution_name}</dd>
              </div>
              <div className="flex items-center gap-2.5">
                <GraduationCap className="h-[15px] w-[15px] shrink-0 text-[#8651E4]" />
                <dd className="truncate">{data.course}</dd>
              </div>
              <div className="flex items-center gap-2.5">
                <Calendar className="h-[15px] w-[15px] shrink-0 text-[#8651E4]" />
                <dd className="truncate">Batch: {data.batch}</dd>
              </div>
              <div className="flex items-center gap-2.5">
                <IdCard className="h-[15px] w-[15px] shrink-0 text-[#8651E4]" />
                <dd className="tt-tabular truncate font-mono text-[12px] font-semibold">
                  Student ID: {data.student_id}
                </dd>
              </div>
            </dl>
          </div>
        </div>

        {/* Middle Row: Verified Competencies (Left) | Placement Readiness Ring (Right) */}
        <div className="relative z-10 mx-7 mt-5 grid grid-cols-[1.32fr_1px_0.86fr] items-start gap-4 border-t border-[#EFECE4] pt-4">
          {/* Verified Competencies List */}
          <div className="pr-1">
            <div className="mb-2.5 flex items-center gap-2">
              <span className="inline-flex h-5 w-5 items-center justify-center rounded-full bg-[#FFE6DF] text-[#FF5734]">
                <Award className="h-3.5 w-3.5" />
              </span>
              <h3 className="text-[12.5px] font-extrabold tracking-wide uppercase text-[#151313]">
                VERIFIED COMPETENCIES
              </h3>
            </div>

            {data.verified_competencies.length > 0 ? (
              <div className="space-y-2">
                {data.verified_competencies.slice(0, 5).map((comp) => (
                  <CompetencyBar key={comp.id} item={comp} />
                ))}
              </div>
            ) : (
              <div className="rounded-xl border border-dashed border-[#DFDAD0] bg-white/70 px-3 py-4 text-center text-[11px] font-medium text-[#6e6a68]">
                No human-verified competencies yet. Verify skills with assessments &amp; T&amp;P review.
              </div>
            )}
          </div>

          {/* Subtle Vertical Divider */}
          <div className="h-full w-px bg-[#E5E0D6]" />

          {/* Placement Readiness Ring */}
          <div className="flex flex-col items-center justify-center pl-1">
            <ReadinessDonut readiness={data.readiness} />
          </div>
        </div>

        {/* Achievements & Recognition Box */}
        <div className="relative z-10 mx-7 mt-4 rounded-[18px] border border-[#EAE5DC] bg-[#FCFBFA] p-3">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Trophy className="h-4 w-4 text-[#FF643B]" />
              <h3 className="text-[12.5px] font-extrabold tracking-wide uppercase text-[#151313]">
                ACHIEVEMENTS &amp; RECOGNITION
              </h3>
            </div>
            <div className="flex items-center gap-2 text-[10px] font-bold">
              {data.identity_verified ? (
                <span className="inline-flex items-center gap-1 text-[#146c43]">
                  <ShieldCheck className="h-3 w-3" /> Identity Verified
                </span>
              ) : (
                <span className="text-[#7c4d00]">Identity Pending</span>
              )}
              <span className="text-[#d4cfc4]">•</span>
              {data.institution_verified ? (
                <span className="inline-flex items-center gap-1 text-[#5a3494]">
                  <BadgeCheck className="h-3 w-3" /> Institution Verified
                </span>
              ) : null}
            </div>
          </div>

          <div className="mt-2.5 grid grid-cols-4 gap-2.5">
            {data.achievements.slice(0, 4).map((block) => (
              <AchievementTile key={block.key} block={block} />
            ))}
          </div>
        </div>

        {/* Bottom QR Code + Social Verification Links */}
        <div className="relative z-10 mx-7 mt-4 mb-3.5 flex items-center justify-between gap-4">
          <QrVerificationSection
            verificationUrl={data.verification_url}
            credentialCode={data.credential_code}
            credentialStatus={data.credential_status}
          />

          <div className="flex items-center">
            {socialEntries.length > 0 ? (
              socialEntries.map((entry, idx) => (
                <a
                  key={entry.key}
                  href={entry.href}
                  target="_blank"
                  rel="noopener noreferrer"
                  className={`flex flex-col items-center gap-1 px-3.5 py-1 text-center transition-transform hover:-translate-y-0.5 ${
                    idx > 0 ? "border-l border-[#E6E1D7]" : ""
                  }`}
                >
                  <span
                    className="flex h-9 w-9 items-center justify-center rounded-full text-white shadow-[0_3px_10px_rgba(122,68,213,0.28)]"
                    style={{
                      background: "linear-gradient(135deg, #8A53EC 0%, #5F2CB8 100%)",
                    }}
                  >
                    {entry.key === "github" ? (
                      <svg viewBox="0 0 24 24" className="h-4.5 w-4.5 fill-current">
                        <path d="M12 2C6.477 2 2 6.484 2 12.017c0 4.425 2.865 8.18 6.839 9.504.5.092.682-.217.682-.483 0-.237-.008-.868-.013-1.703-2.782.605-3.369-1.343-3.369-1.343-.454-1.158-1.11-1.466-1.11-1.466-.908-.62.069-.608.069-.608 1.003.07 1.53 1.032 1.53 1.032.892 1.53 2.341 1.088 2.91.832.092-.647.35-1.088.636-1.338-2.22-.253-4.555-1.113-4.555-4.951 0-1.093.39-1.988 1.029-2.688-.103-.253-.446-1.272.098-2.65 0 0 .84-.27 2.75 1.026A9.564 9.564 0 0 1 12 6.844a9.59 9.59 0 0 1 2.504.337c1.909-1.296 2.747-1.027 2.747-1.027.546 1.379.202 2.398.1 2.651.64.7 1.028 1.595 1.028 2.688 0 3.848-2.339 4.695-4.566 4.943.359.309.678.92.678 1.855 0 1.338-.012 2.419-.012 2.747 0 .268.18.58.688.482A10.02 10.02 0 0 0 22 12.017C22 6.484 17.522 2 12 2Z" />
                      </svg>
                    ) : entry.key === "linkedin" ? (
                      <span className="text-[15px] leading-none font-extrabold tracking-tight">in</span>
                    ) : (
                      <Globe className="h-4.5 w-4.5" />
                    )}
                  </span>
                  <span className="text-[10.5px] font-semibold text-[#2a2726]">
                    {entry.label}
                  </span>
                </a>
              ))
            ) : (
              <div className="rounded-xl border border-dashed border-[#DFDAD0] px-3 py-2 text-[10px] font-medium text-[#6e6a68]">
                Social links hidden
              </div>
            )}
          </div>
        </div>

        {/* Bottom Curved Gradient Banner */}
        <div className="relative z-10 mt-1 w-full overflow-hidden">
          <svg viewBox="0 0 620 56" className="block h-[56px] w-full" fill="none" preserveAspectRatio="none">
            <defs>
              <linearGradient id="ttCardBottomWave" x1="0" y1="28" x2="620" y2="28" gradientUnits="userSpaceOnUse">
                <stop offset="0%" stopColor="#B88CF3" />
                <stop offset="48%" stopColor="#B96CB7" />
                <stop offset="100%" stopColor="#FF5734" />
              </linearGradient>
            </defs>
            {/* Golden yellow upper-left swoosh accent */}
            <path
              d="M0 10 C64 4 134 14 210 28 C140 24 72 28 0 42 Z"
              fill="#FCCC42"
            />
            {/* Main gradient curved wave */}
            <path
              d="M0 24 C108 4 216 28 338 30 C446 32 548 16 620 4 V56 H0 Z"
              fill="url(#ttCardBottomWave)"
            />
          </svg>
          <div className="pointer-events-none absolute inset-x-0 bottom-[10px] flex items-center justify-center px-4 text-center">
            <p className="text-[9.5px] font-bold tracking-[0.06em] uppercase text-white drop-shadow-[0_1px_2px_rgba(21,19,19,0.22)]">
              TALENTTRACE — AGENTIC PLACEMENT INTELLIGENCE &amp; VERIFIED COMPETENCY PLATFORM
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
