"use client";

import { useState } from "react";

import { StatProgressBar } from "@/components/charts/BrandCharts";
import { Panel } from "@/components/shared/DashboardWidgets";
import {
  Badge,
  Button,
  Drawer,
  EmptyState,
  InlineAlert,
  Input,
  Select,
} from "@/components/ui/Primitives";
import { CORE_BADGE_GROUPS, RARITY_TONES } from "@/config/badges";
import { tenantService } from "@/services/talenttrace";
import type {
  BadgeCollectionResponse,
  BadgeDefinitionRecord,
  LockedBadgeProgressRecord,
  MembershipRole,
  StudentBadgeAwardRecord,
  StudentProfile,
} from "@/types/domain";

type SelectedBadgeModal =
  | { kind: "earned"; award: StudentBadgeAwardRecord }
  | { kind: "locked"; item: LockedBadgeProgressRecord }
  | null;

type BadgeDisplaySize = "featured" | "standard" | "compact";

const SIZE_CLASSES: Record<BadgeDisplaySize, string> = {
  featured: "h-[150px] w-[150px]",
  standard: "h-[120px] w-[120px]",
  compact: "h-[80px] w-[80px]",
};

/** Renders official transparent PNG badge artwork strictly with object-fit: contain and transparent background. */
export function BadgeArtwork({
  src,
  alt,
  size = "standard",
  locked = false,
}: {
  src: string;
  alt: string;
  size?: BadgeDisplaySize;
  locked?: boolean;
}) {
  return (
    <div
      className={`mx-auto flex items-center justify-center bg-transparent transition-transform duration-200 ${SIZE_CLASSES[size]} ${
        locked
          ? "opacity-40 group-hover:opacity-65"
          : "group-hover:-translate-y-1 group-hover:scale-[1.03] drop-shadow-[0_6px_14px_rgba(21,19,19,0.16)]"
      }`}
    >
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        src={src}
        alt={alt}
        loading="lazy"
        style={{
          width: "100%",
          height: "100%",
          objectFit: "contain",
          background: "transparent",
        }}
      />
    </div>
  );
}

export function AchievementBadgesGallery({
  instId,
  role,
  collection,
  definitions,
  students,
  selectedStudentId,
  onSelectStudent,
  scope,
  onScopeChange,
  onRefresh,
  onNotify,
  onFail,
  compactDossierOnly = false,
}: {
  instId: string;
  role: MembershipRole;
  collection: BadgeCollectionResponse | null;
  definitions?: BadgeDefinitionRecord[];
  students?: StudentProfile[];
  selectedStudentId?: string;
  onSelectStudent?: (id: string) => void;
  scope?: "core" | "all";
  onScopeChange?: (next: "core" | "all") => void;
  onRefresh: () => Promise<void>;
  onNotify: (msg: string) => void;
  onFail: (err: unknown) => void;
  compactDossierOnly?: boolean;
}) {
  const [selected, setSelected] = useState<SelectedBadgeModal>(null);
  const [verifyMessage, setVerifyMessage] = useState<string | null>(null);
  const [viewMode, setViewMode] = useState<"collection" | "earned">("collection");
  const [categoryFilter, setCategoryFilter] = useState<string>("all");
  const [revokeReasonById, setRevokeReasonById] = useState<Record<string, string>>({});
  const [evaluating, setEvaluating] = useState(false);

  const earned = collection?.earned ?? [];
  const locked = collection?.locked ?? [];
  const recent = collection?.recent_earned ?? [];
  const revoked = collection?.revoked ?? [];

  if (compactDossierOnly) {
    // Recruiter consented dossier compact verified badge strip
    return (
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <p className="text-xs font-semibold text-[#151313]">
            Verified Achievement Badges ({earned.length})
          </p>
          <Badge tone="lavender">Human-Verified Only</Badge>
        </div>
        {earned.length === 0 ? (
          <p className="text-xs text-[#6e6a68]">
            No verified achievement badges earned yet.
          </p>
        ) : (
          <div className="grid grid-cols-3 gap-3 sm:grid-cols-4">
            {earned.map((aw) => (
              <button
                key={aw.id}
                type="button"
                onClick={() => {
                  setVerifyMessage(null);
                  setSelected({ kind: "earned", award: aw });
                }}
                className="group flex flex-col items-center gap-1.5 rounded-xl p-2 text-center transition hover:bg-[#f2eafe]/60"
              >
                <BadgeArtwork src={aw.image_path} alt={aw.badge_name} size="compact" />
                <span className="text-[11px] font-semibold leading-tight text-[#151313]">
                  {aw.badge_name}
                </span>
              </button>
            ))}
          </div>
        )}
        <BadgeDetailDrawer
          instId={instId}
          selected={selected}
          verifyMessage={verifyMessage}
          setVerifyMessage={setVerifyMessage}
          onClose={() => setSelected(null)}
        />
      </div>
    );
  }

  const earnedCore = earned.filter((e) => e.is_core_22);
  const lockedCore = locked.filter((l) => l.definition.is_core_22);
  const earnedExpanded = earned.filter((e) => !e.is_core_22);
  const lockedExpanded = locked.filter((l) => !l.definition.is_core_22);

  const expandedCategories = Array.from(
    new Set([
      ...earnedExpanded.map((e) => e.category),
      ...lockedExpanded.map((l) => l.definition.category),
    ]),
  ).sort();

  const totalCoreEarned = earnedCore.length;
  const totalCoreAvailable = earnedCore.length + lockedCore.length || 22;

  return (
    <div className="space-y-6">
      <Panel
        title="Achievement Badges Collection"
        subtitle="Authentic verified credentials awarded strictly from approved assessments, human-verified competencies, and trusted evidence."
        action={
          <div className="flex flex-wrap items-center gap-2">
            <Badge tone="yellow">
              {totalCoreEarned} / {totalCoreAvailable} Core Earned
            </Badge>
            <Button
              size="sm"
              variant={viewMode === "earned" ? "primary" : "secondary"}
              onClick={() => setViewMode("earned")}
            >
              Earned Badges ({earned.length})
            </Button>
            <Button
              size="sm"
              variant={viewMode === "collection" ? "ink" : "secondary"}
              onClick={() => setViewMode("collection")}
            >
              Badge Collection ({earned.length + locked.length})
            </Button>
            {onScopeChange ? (
              <Button
                size="sm"
                variant={scope === "all" ? "lavender" : "secondary"}
                onClick={() => onScopeChange(scope === "all" ? "core" : "all")}
              >
                {scope === "all"
                  ? "Show 22 Core Badges"
                  : "Browse +91 Skill Library"}
              </Button>
            ) : null}
            {role === "tp_officer" ? (
              <Button
                size="sm"
                variant="primary"
                disabled={evaluating}
                onClick={async () => {
                  setEvaluating(true);
                  try {
                    const res = await tenantService.evaluateBadges(instId, selectedStudentId);
                    await onRefresh();
                    onNotify(
                      `Evaluated ${res.evaluated_students} profile(s); issued ${res.newly_awarded} newly verified badge(s).`,
                    );
                  } catch (err) {
                    onFail(err);
                  } finally {
                    setEvaluating(false);
                  }
                }}
              >
                {evaluating ? "Evaluating..." : "Evaluate Verified Badges"}
              </Button>
            ) : null}
          </div>
        }
      >
        {(role === "tp_officer" || role === "university_admin") &&
        students &&
        students.length > 0 &&
        onSelectStudent ? (
          <div className="mb-5 flex flex-wrap items-center gap-3 rounded-xl border border-[#d8d4ca] bg-[#f7f7f5] p-3">
            <span className="text-xs font-semibold text-[#151313]">
              Inspecting Student Achievements:
            </span>
            <Select
              value={selectedStudentId ?? ""}
              onChange={(e) => onSelectStudent(e.target.value)}
              className="w-auto min-w-[260px]"
            >
              {students.map((st) => (
                <option key={st.id} value={st.id}>
                  {st.full_name} ({st.enrollment_number})
                </option>
              ))}
            </Select>
          </div>
        ) : null}

        {/* Recently Earned Featured Row */}
        {recent.length > 0 ? (
          <div className="mb-7 rounded-2xl border border-[#151313] bg-[#f2eafe]/45 p-5">
            <div className="mb-4 flex items-center justify-between gap-2">
              <div>
                <h3 className="text-base font-bold text-[#151313]">
                  Recently Earned Spotlight
                </h3>
                <p className="text-xs text-[#4a4746]">
                  Click any badge to inspect cryptographic verification proof and earned criteria.
                </p>
              </div>
              <Badge tone="success">{recent.length} Recent</Badge>
            </div>
            <div className="grid gap-5 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4">
              {recent.slice(0, 4).map((aw) => (
                <button
                  key={aw.id}
                  type="button"
                  onClick={() => {
                    setVerifyMessage(null);
                    setSelected({ kind: "earned", award: aw });
                  }}
                  className="group flex flex-col items-center gap-2 rounded-xl p-3 text-center transition hover:bg-white/70"
                >
                  <BadgeArtwork src={aw.image_path} alt={aw.badge_name} size="featured" />
                  <p className="text-sm font-bold text-[#151313]">{aw.badge_name}</p>
                  <div className="flex flex-wrap items-center justify-center gap-1.5">
                    <Badge tone={RARITY_TONES[aw.rarity]}>{aw.rarity}</Badge>
                    <span className="text-[11px] text-[#4a4746]">
                      {new Date(aw.earned_at).toLocaleDateString()}
                    </span>
                  </div>
                </button>
              ))}
            </div>
          </div>
        ) : null}

        {viewMode === "earned" ? (
          <div className="space-y-4">
            <div className="flex items-center justify-between border-b border-[#e2dfd7] pb-2">
              <div>
                <h3 className="text-base font-bold text-[#151313]">
                  Verified Earned Badges Only
                </h3>
                <p className="text-xs text-[#4a4746]">
                  Displaying only badges officially awarded from verified competencies, evidence, and assessments.
                </p>
              </div>
              <Badge tone="success">{earned.length} Earned</Badge>
            </div>
            {earned.length === 0 ? (
              <EmptyState
                title="No earned badges yet"
                description="Pass verified assessments and complete T&P officer evidence reviews to unlock badges."
              />
            ) : (
              <div className="grid gap-5 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4">
                {earned.map((aw) => (
                  <button
                    key={aw.id}
                    type="button"
                    onClick={() => {
                      setVerifyMessage(null);
                      setSelected({ kind: "earned", award: aw });
                    }}
                    className="group flex flex-col items-center gap-2 rounded-2xl border border-[#151313] bg-white p-4 text-center shadow-[0_3px_0_#151313] transition hover:-translate-y-0.5"
                  >
                    <BadgeArtwork src={aw.image_path} alt={aw.badge_name} size="standard" />
                    <p className="text-sm font-bold text-[#151313]">{aw.badge_name}</p>
                    <p className="text-[11px] font-medium text-[#4a4746]">{aw.category}</p>
                    <div className="flex flex-wrap items-center justify-center gap-1.5">
                      <Badge tone="success">Verified</Badge>
                      <Badge tone={RARITY_TONES[aw.rarity]}>{aw.rarity}</Badge>
                    </div>
                    <p className="text-[11px] text-[#6e6a68]">
                      Awarded {new Date(aw.earned_at).toLocaleDateString()}
                    </p>
                  </button>
                ))}
              </div>
            )}
          </div>
        ) : (
          <>
            {/* Three Official Core 22 Groups */}
            <div className="space-y-8">
              {CORE_BADGE_GROUPS.map((grp) => {
                const grpEarned = earnedCore.filter((e) => e.badge_group === grp.key);
                const grpLocked = lockedCore.filter((l) => l.definition.badge_group === grp.key);

                return (
                  <section key={grp.key} className="space-y-4">
                    <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#e2dfd7] pb-2">
                      <div>
                        <h3 className="text-base font-bold text-[#151313]">
                          {grp.code}. {grp.title}
                        </h3>
                        <p className="text-xs text-[#4a4746]">{grp.subtitle}</p>
                      </div>
                      <Badge tone="neutral">
                        {grpEarned.length} / {grpEarned.length + grpLocked.length} Unlocked
                      </Badge>
                    </div>

                    {grpEarned.length + grpLocked.length === 0 ? (
                      <EmptyState
                        title={`No ${grp.title.toLowerCase()} in current scope`}
                        description="Verify competencies and practical assessments to populate achievement records."
                      />
                    ) : (
                      <div className="grid gap-5 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4">
                        {grpEarned.map((aw) => (
                          <button
                            key={aw.id}
                            type="button"
                            onClick={() => {
                              setVerifyMessage(null);
                              setSelected({ kind: "earned", award: aw });
                            }}
                            className="group flex flex-col items-center gap-2 rounded-2xl border border-[#e2dfd7] bg-[#f7f7f5] p-4 text-center transition hover:border-[#151313] hover:bg-white"
                          >
                            <BadgeArtwork src={aw.image_path} alt={aw.badge_name} size="standard" />
                            <p className="text-sm font-bold text-[#151313]">{aw.badge_name}</p>
                            <div className="flex flex-wrap items-center justify-center gap-1.5">
                              <Badge tone="success">Earned</Badge>
                              <Badge tone={RARITY_TONES[aw.rarity]}>{aw.rarity}</Badge>
                            </div>
                            <p className="text-[11px] text-[#6e6a68]">
                              {new Date(aw.earned_at).toLocaleDateString()}
                            </p>
                          </button>
                        ))}

                        {grpLocked.map((item) => (
                          <button
                            key={item.definition.id}
                            type="button"
                            onClick={() => {
                              setVerifyMessage(null);
                              setSelected({ kind: "locked", item });
                            }}
                            className="group flex flex-col items-center gap-2 rounded-2xl border border-dashed border-[#d6d3cb] bg-[#f7f7f5]/60 p-4 text-center transition hover:border-[#151313]"
                          >
                            <BadgeArtwork
                              src={item.definition.image_path}
                              alt={item.definition.name}
                              size="standard"
                              locked
                            />
                            <p className="text-sm font-semibold text-[#4a4746]">
                              {item.definition.name}
                            </p>
                            <div className="w-full space-y-1">
                              <StatProgressBar
                                value={item.progress_percent}
                                tone={item.eligible ? "yellow" : "lavender"}
                              />
                              <p className="text-[11px] text-[#6e6a68]">
                                {item.eligible
                                  ? "Eligible · Ready for review"
                                  : `Locked · ${item.progress_percent}%`}
                              </p>
                            </div>
                          </button>
                        ))}
                      </div>
                    )}
                  </section>
                );
              })}
            </div>

            {/* Expanded 91-Skill Library View when toggled */}
            {scope === "all" && (earnedExpanded.length > 0 || lockedExpanded.length > 0) ? (
              <section className="mt-10 space-y-4 border-t-2 border-[#151313] pt-6">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <h3 className="text-lg font-bold text-[#151313]">
                      Expanded Skill Badge Library (91 Verified Tracks)
                    </h3>
                    <p className="text-xs text-[#4a4746]">
                      Full multi-domain skill badge catalog synchronized with TalentTrace competency verification.
                    </p>
                  </div>
                  <Select
                    value={categoryFilter}
                    onChange={(e) => setCategoryFilter(e.target.value)}
                    className="w-auto min-w-[200px]"
                  >
                    <option value="all">All Categories ({earnedExpanded.length + lockedExpanded.length})</option>
                    {expandedCategories.map((cat) => (
                      <option key={cat} value={cat}>
                        {cat}
                      </option>
                    ))}
                  </Select>
                </div>

                <div className="grid gap-4 grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6">
                  {earnedExpanded
                    .filter((e) => categoryFilter === "all" || e.category === categoryFilter)
                    .map((aw) => (
                      <button
                        key={aw.id}
                        type="button"
                        onClick={() => {
                          setVerifyMessage(null);
                          setSelected({ kind: "earned", award: aw });
                        }}
                        className="group flex flex-col items-center gap-1.5 rounded-xl border border-[#151313] bg-white p-3 text-center transition hover:bg-[#fef5d4]/50"
                      >
                        <BadgeArtwork src={aw.image_path} alt={aw.badge_name} size="compact" />
                        <span className="text-xs font-bold text-[#151313]">{aw.badge_name}</span>
                        <Badge tone="success">Earned</Badge>
                      </button>
                    ))}

                  {lockedExpanded
                    .filter((l) => categoryFilter === "all" || l.definition.category === categoryFilter)
                    .map((item) => (
                      <button
                        key={item.definition.id}
                        type="button"
                        onClick={() => {
                          setVerifyMessage(null);
                          setSelected({ kind: "locked", item });
                        }}
                        className="group flex flex-col items-center gap-1.5 rounded-xl border border-dashed border-[#d6d3cb] bg-[#f7f7f5]/60 p-3 text-center transition hover:border-[#151313]"
                      >
                        <BadgeArtwork
                          src={item.definition.image_path}
                          alt={item.definition.name}
                          size="compact"
                          locked
                        />
                        <span className="text-xs font-semibold text-[#4a4746]">
                          {item.definition.name}
                        </span>
                        <span className="text-[10px] text-[#6e6a68]">
                          {item.eligible ? "Eligible" : `${item.definition.category} · ${item.progress_percent}%`}
                        </span>
                      </button>
                    ))}
                </div>
              </section>
            ) : null}
          </>
        )}
      </Panel>

      {/* University Admin Governance & Revocation Controls */}
      {role === "university_admin" ? (
        <Panel
          title="Institutional Badge Governance & Revocations"
          subtitle="Manage badge definitions, verify institutional award history, and revoke improperly granted awards."
          action={<Badge tone="yellow">Admin Only</Badge>}
        >
          <div className="space-y-4">
            {earned.length > 0 ? (
              <div className="space-y-2.5">
                <h4 className="text-sm font-bold text-[#151313]">
                  Issued Awards ({earned.length})
                </h4>
                {earned.slice(0, 12).map((aw) => (
                  <div
                    key={aw.id}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#e2dfd7] bg-[#f7f7f5] p-3"
                  >
                    <div className="flex items-center gap-3">
                      <div className="h-[48px] w-[48px] shrink-0">
                        {/* eslint-disable-next-line @next/next/no-img-element */}
                        <img
                          src={aw.image_path}
                          alt={aw.badge_name}
                          style={{ width: "100%", height: "100%", objectFit: "contain", background: "transparent" }}
                        />
                      </div>
                      <div>
                        <p className="text-sm font-bold text-[#151313]">
                          {aw.badge_name} — {aw.student_name} ({aw.enrollment_number})
                        </p>
                        <p className="text-xs text-[#4a4746]">{aw.award_reason}</p>
                      </div>
                    </div>
                    <div className="flex flex-wrap items-center gap-2">
                      <Input
                        value={revokeReasonById[aw.id] ?? ""}
                        onChange={(e) =>
                          setRevokeReasonById((prev) => ({ ...prev, [aw.id]: e.target.value }))
                        }
                        placeholder="Revocation reason"
                        className="w-48"
                      />
                      <Button
                        size="sm"
                        variant="danger"
                        onClick={async () => {
                          try {
                            await tenantService.revokeBadgeAward(
                              instId,
                              aw.id,
                              revokeReasonById[aw.id]?.trim() || "Revoked by University Administrator audit",
                            );
                            await onRefresh();
                            onNotify(`Revoked ${aw.badge_name} cleanly.`);
                          } catch (err) {
                            onFail(err);
                          }
                        }}
                      >
                        Revoke
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            ) : null}

            {definitions && definitions.length > 0 ? (
              <div className="space-y-2 pt-2">
                <h4 className="text-sm font-bold text-[#151313]">
                  Core Badge Definitions ({definitions.filter((d) => d.is_core_22).length})
                </h4>
                <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                  {definitions
                    .filter((d) => d.is_core_22)
                    .map((defn) => (
                      <div
                        key={defn.id}
                        className="flex items-center justify-between gap-2 rounded-xl border border-[#e2dfd7] bg-white px-3 py-2 text-xs"
                      >
                        <div>
                          <p className="font-bold text-[#151313]">{defn.name}</p>
                          <p className="text-[#6e6a68]">
                            {defn.rarity} · {defn.is_active ? "Active" : "Disabled"}
                          </p>
                        </div>
                        <Button
                          size="sm"
                          variant="secondary"
                          onClick={async () => {
                            try {
                              await tenantService.updateBadgeDefinition(instId, defn.id, {
                                is_active: !defn.is_active,
                              });
                              await onRefresh();
                              onNotify(`Toggled ${defn.name} active state.`);
                            } catch (err) {
                              onFail(err);
                            }
                          }}
                        >
                          {defn.is_active ? "Disable" : "Enable"}
                        </Button>
                      </div>
                    ))}
                </div>
              </div>
            ) : null}

            {revoked.length > 0 ? (
              <div className="pt-2 text-xs text-[#a6290e]">
                Revoked awards logged in audit trail: {revoked.length}
              </div>
            ) : null}
          </div>
        </Panel>
      ) : null}

      <BadgeDetailDrawer
        instId={instId}
        selected={selected}
        verifyMessage={verifyMessage}
        setVerifyMessage={setVerifyMessage}
        onClose={() => setSelected(null)}
      />
    </div>
  );
}

function BadgeDetailDrawer({
  instId,
  selected,
  verifyMessage,
  setVerifyMessage,
  onClose,
}: {
  instId: string;
  selected: SelectedBadgeModal;
  verifyMessage: string | null;
  setVerifyMessage: (msg: string | null) => void;
  onClose: () => void;
}) {
  const name =
    selected?.kind === "earned"
      ? selected.award.badge_name
      : selected?.kind === "locked"
        ? selected.item.definition.name
        : "";
  const subtitle =
    selected?.kind === "earned"
      ? `${selected.award.category} · ${selected.award.rarity}`
      : selected?.kind === "locked"
        ? `${selected.item.definition.category} · ${selected.item.definition.rarity}`
        : undefined;

  return (
    <Drawer open={selected !== null} title={name} subtitle={subtitle} onClose={onClose}>
      {selected ? (
        <div className="space-y-5 text-sm">
          <div className="flex justify-center py-2">
            <BadgeArtwork
              src={
                selected.kind === "earned"
                  ? selected.award.image_path
                  : selected.item.definition.image_path
              }
              alt={name}
              size="featured"
              locked={selected.kind === "locked"}
            />
          </div>

          <div className="rounded-xl border border-[#e2dfd7] bg-white p-4 space-y-2">
            <p className="text-xs font-semibold text-[#151313]">Description</p>
            <p className="text-sm text-[#4a4746]">
              {selected.kind === "earned"
                ? selected.award.description
                : selected.item.definition.description}
            </p>
          </div>

          <div className="rounded-xl border border-[#e2dfd7] bg-white p-4 space-y-2">
            <p className="text-xs font-semibold text-[#151313]">
              Unlock &amp; Verification Requirements
            </p>
            <p className="text-sm text-[#4a4746]">
              {selected.kind === "earned"
                ? selected.award.unlock_criteria
                : selected.item.definition.unlock_criteria}
            </p>
            <Badge tone="lavender">
              {selected.kind === "earned"
                ? selected.award.verification_requirement
                : selected.item.definition.verification_requirement}
            </Badge>
          </div>

          {selected.kind === "earned" ? (
            <div className="rounded-xl border border-[#8dd9b0] bg-[#dcf7e8]/60 p-4 space-y-3">
              <div className="flex items-center justify-between">
                <span className="font-bold text-[#146c43]">Verified Award</span>
                <span className="text-xs text-[#146c43]">
                  Earned {new Date(selected.award.earned_at).toLocaleString()}
                </span>
              </div>
              {selected.award.award_reason ? (
                <p className="text-xs text-[#146c43]">{selected.award.award_reason}</p>
              ) : null}
              <p className="font-mono text-[11px] text-[#151313] break-all">
                Verification Code: {selected.award.verification_code}
              </p>
              <Button
                size="sm"
                variant="secondary"
                onClick={async () => {
                  try {
                    const check = await tenantService.verifyBadgeCode(
                      instId,
                      selected.award.verification_code,
                    );
                    setVerifyMessage(
                      `Verified live: ${check.badge_name} (${check.institution_name}) earned ${new Date(check.earned_at).toLocaleDateString()}.`,
                    );
                  } catch {
                    setVerifyMessage("Verification check failed.");
                  }
                }}
              >
                Verify Credential Proof Live
              </Button>
              {verifyMessage ? <InlineAlert tone="success" message={verifyMessage} /> : null}
            </div>
          ) : (
            <div className="rounded-xl border border-[#d6d3cb] bg-[#f7f7f5] p-4 space-y-2">
              <div className="flex items-center justify-between text-xs font-semibold">
                <span>Unlock Progress</span>
                <span>{selected.item.progress_percent}%</span>
              </div>
              <StatProgressBar value={selected.item.progress_percent} tone="lavender" />
              <p className="text-xs text-[#4a4746]">{selected.item.progress_detail}</p>
            </div>
          )}
        </div>
      ) : null}
    </Drawer>
  );
}
