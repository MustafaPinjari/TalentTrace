"use client";

import { useCallback, useEffect, useState } from "react";
import {
  Archive,
  Download,
  Edit3,
  FileText,
  History,
  RefreshCw,
  Sparkles,
} from "lucide-react";

import { Panel, StatusBadge } from "@/components/shared/DashboardWidgets";
import {
  Badge,
  Button,
  ConfirmDialog,
  EmptyState,
  FileUploadDropzone,
  Input,
  PaginationFooter,
  SearchField,
  Select,
  Skeleton,
  Textarea,
} from "@/components/ui/Primitives";
import { tenantService } from "@/services/talenttrace";
import type { EvidenceArtifact, EvidenceRevision } from "@/types/domain";

function formatFileSize(bytes?: number): string {
  if (!bytes) return "";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function EvidenceRevisionsPanel({
  instId,
  evidenceId,
  onFail,
}: {
  instId: string;
  evidenceId: string;
  onFail: (error: unknown) => void;
}) {
  const [revisions, setRevisions] = useState<EvidenceRevision[] | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    tenantService
      .listEvidenceRevisions(instId, evidenceId)
      .then((rows) => {
        if (active) setRevisions(rows);
      })
      .catch((err) => {
        if (active) onFail(err);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [instId, evidenceId, onFail]);

  if (loading) {
    return (
      <div className="mt-3 space-y-2 border-t border-[#ece9e2] pt-3">
        <Skeleton className="h-10 w-full" />
      </div>
    );
  }

  if (!revisions?.length) {
    return (
      <p className="mt-3 border-t border-[#ece9e2] pt-3 text-xs text-[#6e6a68]">
        No prior immutable revisions archived for this artifact yet.
      </p>
    );
  }

  return (
    <div className="mt-4 space-y-2 border-t border-[#ece9e2] pt-3">
      <p className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-[#5a3494]">
        <History className="h-3.5 w-3.5" />
        Append-Only Version History
      </p>
      {revisions.map((rev) => (
        <div
          key={rev.id}
          className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#e2dfd7] bg-[#f7f7f5] px-3.5 py-2.5 text-xs"
        >
          <div>
            <p className="font-semibold text-[#151313]">
              v{rev.version_number} · {rev.title}
            </p>
            <p className="mt-0.5 font-mono text-[11px] text-[#6e6a68]">
              status:{rev.verification_status}
              {rev.file_sha256 ? ` · file:${rev.file_sha256.slice(0, 12)}` : ""}
              {rev.original_filename ? ` · ${rev.original_filename}` : ""}
            </p>
          </div>
          {rev.has_attachment ? (
            <Button
              size="sm"
              variant="secondary"
              onClick={async () => {
                try {
                  await tenantService.downloadEvidenceAttachment(
                    instId,
                    evidenceId,
                    rev.version_number,
                    rev.original_filename || `evidence_v${rev.version_number}`,
                  );
                } catch (err) {
                  onFail(err);
                }
              }}
            >
              <Download className="h-3.5 w-3.5" />
              Download v{rev.version_number}
            </Button>
          ) : null}
        </div>
      ))}
    </div>
  );
}

interface EvidenceVaultWorkspaceProps {
  instId: string;
  onParentRefresh: () => Promise<void>;
  onNotify: (message: string) => void;
  onFail: (error: unknown) => void;
}

export function EvidenceVaultWorkspace({
  instId,
  onParentRefresh,
  onNotify,
  onFail,
}: EvidenceVaultWorkspaceProps) {
  const [evKind, setEvKind] = useState<EvidenceArtifact["kind"]>("repository");
  const [evTitle, setEvTitle] = useState("");
  const [evUrl, setEvUrl] = useState("");
  const [evSummary, setEvSummary] = useState("");
  const [evSkills, setEvSkills] = useState("Python, Django");
  const [evTags, setEvTags] = useState("");
  const [evTerm, setEvTerm] = useState("");
  const [evCourse, setEvCourse] = useState("");
  const [evRole, setEvRole] = useState("");
  const [evFile, setEvFile] = useState<File | null>(null);

  const [items, setItems] = useState<EvidenceArtifact[]>([]);
  const [totalCount, setTotalCount] = useState<number>(0);
  const [loadingList, setLoadingList] = useState(true);
  const [searchQ, setSearchQ] = useState("");
  const [filterKind, setFilterKind] = useState<EvidenceArtifact["kind"] | "">("");
  const [filterStatus, setFilterStatus] = useState<
    EvidenceArtifact["verification_status"] | ""
  >("");
  const [filterTag, setFilterTag] = useState("");
  const [includeArchived, setIncludeArchived] = useState(false);
  const [page, setPage] = useState(1);

  const [openRevisionsId, setOpenRevisionsId] = useState<string | null>(null);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [resubmitId, setResubmitId] = useState<string | null>(null);
  const [editTitle, setEditTitle] = useState("");
  const [editUrl, setEditUrl] = useState("");
  const [editSummary, setEditSummary] = useState("");
  const [editSkills, setEditSkills] = useState("");
  const [editTags, setEditTags] = useState("");
  const [editFile, setEditFile] = useState<File | null>(null);

  const [confirmArchiveTarget, setConfirmArchiveTarget] = useState<EvidenceArtifact | null>(null);
  const [archiving, setArchiving] = useState(false);

  const splitCsv = (raw: string) =>
    raw
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);

  const loadEvidence = useCallback(async () => {
    setLoadingList(true);
    try {
      const res = await tenantService.listEvidencePage(instId, {
        q: searchQ || undefined,
        kind: filterKind || undefined,
        verification_status: filterStatus || undefined,
        tag: filterTag || undefined,
        include_archived: includeArchived || undefined,
        ordering: "-created_at",
        page,
        page_size: 8,
      });
      setItems(res.results);
      setTotalCount(res.count);
    } catch (err) {
      onFail(err);
    } finally {
      setLoadingList(false);
    }
  }, [instId, searchQ, filterKind, filterStatus, filterTag, includeArchived, page, onFail]);

  useEffect(() => {
    let active = true;
    Promise.resolve().then(() => {
      if (active) {
        void loadEvidence();
      }
    });
    return () => {
      active = false;
    };
  }, [loadEvidence]);

  const startActionForm = (ev: EvidenceArtifact, mode: "edit" | "resubmit") => {
    setEditTitle(ev.title);
    setEditUrl(ev.source_url);
    setEditSummary(ev.summary);
    setEditSkills((ev.claimed_skills ?? []).join(", "));
    setEditTags((ev.tags ?? []).join(", "));
    setEditFile(null);
    if (mode === "edit") {
      setEditingId(ev.id);
      setResubmitId(null);
    } else {
      setResubmitId(ev.id);
      setEditingId(null);
    }
  };

  const totalPages = Math.max(1, Math.ceil(totalCount / 8));

  return (
    <div className="space-y-6">
      <Panel
        title="Submit Evidence Artifact"
        subtitle="Upload verified PDF, image, or ZIP proof bundles with metadata. Every upload is magic-byte checked and SHA-256 hashed."
        highlight="ink"
      >
        <form
          className="grid gap-3.5 sm:grid-cols-2"
          onSubmit={async (e) => {
            e.preventDefault();
            try {
              await tenantService.submitEvidence(instId, {
                kind: evKind,
                title: evTitle,
                source_url: evUrl,
                summary: evSummary,
                claimed_skills: splitCsv(evSkills),
                tags: splitCsv(evTags),
                academic_term: evTerm,
                course_or_project_code: evCourse,
                team_role: evRole,
                attachment: evFile,
              });
              setEvTitle("");
              setEvUrl("");
              setEvSummary("");
              setEvTags("");
              setEvTerm("");
              setEvCourse("");
              setEvRole("");
              setEvFile(null);
              await Promise.all([loadEvidence(), onParentRefresh()]);
              onNotify("Submitted evidence artifact.");
            } catch (err) {
              onFail(err);
            }
          }}
        >
          <Select
            value={evKind}
            onChange={(e) => setEvKind(e.target.value as EvidenceArtifact["kind"])}
          >
            <option value="repository">Code Repository</option>
            <option value="project">Academic / Capstone Project</option>
            <option value="certificate">Verified Certificate</option>
            <option value="internship">Internship Record</option>
            <option value="demonstration">Technical Demonstration</option>
            <option value="portfolio">Portfolio Link</option>
          </Select>
          <Input
            required
            value={evTitle}
            onChange={(e) => setEvTitle(e.target.value)}
            placeholder="Artifact title"
          />
          <Input
            value={evUrl}
            onChange={(e) => setEvUrl(e.target.value)}
            placeholder="Source URL (https://github.com/...)"
          />
          <Input
            value={evSkills}
            onChange={(e) => setEvSkills(e.target.value)}
            placeholder="Claimed skills (comma-separated)"
          />
          <Input
            value={evTags}
            onChange={(e) => setEvTags(e.target.value)}
            placeholder="Tags (comma-separated, e.g. security, django)"
          />
          <div className="grid grid-cols-3 gap-2">
            <Input
              value={evTerm}
              onChange={(e) => setEvTerm(e.target.value)}
              placeholder="Term"
            />
            <Input
              value={evCourse}
              onChange={(e) => setEvCourse(e.target.value)}
              placeholder="Course"
            />
            <Input
              value={evRole}
              onChange={(e) => setEvRole(e.target.value)}
              placeholder="Role"
            />
          </div>
          <div className="sm:col-span-2">
            <FileUploadDropzone file={evFile} onFileSelect={setEvFile} />
          </div>
          <div className="sm:col-span-2">
            <Textarea
              required
              rows={2}
              value={evSummary}
              onChange={(e) => setEvSummary(e.target.value)}
              placeholder="Technical implementation summary and verification notes"
            />
          </div>
          <div>
            <Button type="submit" variant="primary">
              Submit Evidence
            </Button>
          </div>
        </form>
      </Panel>

      <Panel
        title="My Evidence Vault"
        subtitle={`${totalCount} matching artifact(s) with tamper-evident SHA-256 revision history.`}
      >
        <div className="mb-5 grid gap-2.5 sm:grid-cols-5">
          <SearchField
            value={searchQ}
            onChange={(val) => {
              setSearchQ(val);
              setPage(1);
            }}
            placeholder="Search title or summary..."
            className="sm:col-span-2"
          />
          <Select
            value={filterKind}
            onChange={(e) => {
              setFilterKind(e.target.value as EvidenceArtifact["kind"] | "");
              setPage(1);
            }}
          >
            <option value="">All kinds</option>
            <option value="repository">Repository</option>
            <option value="project">Project</option>
            <option value="certificate">Certificate</option>
            <option value="internship">Internship</option>
          </Select>
          <Select
            value={filterStatus}
            onChange={(e) => {
              setFilterStatus(e.target.value as EvidenceArtifact["verification_status"] | "");
              setPage(1);
            }}
          >
            <option value="">All statuses</option>
            <option value="submitted">Submitted</option>
            <option value="analyzed">Analyzed</option>
            <option value="verified">Verified</option>
            <option value="flagged">Flagged</option>
            <option value="rejected">Rejected</option>
          </Select>
          <div className="flex items-center gap-2">
            <Input
              value={filterTag}
              onChange={(e) => {
                setFilterTag(e.target.value);
                setPage(1);
              }}
              placeholder="Tag filter"
            />
            <label className="flex shrink-0 cursor-pointer items-center gap-1.5 text-xs font-medium text-[#4a4746]">
              <input
                type="checkbox"
                checked={includeArchived}
                onChange={(e) => {
                  setIncludeArchived(e.target.checked);
                  setPage(1);
                }}
                className="accent-[#ff5734]"
              />
              Archived
            </label>
          </div>
        </div>

        {loadingList ? (
          <div className="space-y-3">
            <Skeleton className="h-24 w-full" />
            <Skeleton className="h-24 w-full" />
          </div>
        ) : (
          <div className="space-y-4">
            {items.map((ev) => {
              const isEditableDraft =
                !ev.is_archived &&
                ev.verification_status !== "verified" &&
                ev.verification_status !== "rejected";
              const showForm = editingId === ev.id || resubmitId === ev.id;

              return (
                <div
                  key={ev.id}
                  data-testid="evidence-artifact-card"
                  className="rounded-2xl border border-[#e2dfd7] bg-[#f7f7f5] p-4 sm:p-5"
                >
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <FileText className="h-4 w-4 text-[#ff5734]" />
                        <p className="text-base font-semibold text-[#151313]">{ev.title}</p>
                        <Badge tone="lavender">v{ev.version}</Badge>
                        {ev.is_archived ? <StatusBadge tone="warning">Archived</StatusBadge> : null}
                      </div>
                      <p className="mt-1 font-mono text-xs text-[#6e6a68]">
                        {ev.kind} · sha256:{ev.sha256_fingerprint.slice(0, 14)}...
                        {ev.academic_term ? ` · ${ev.academic_term}` : ""}
                        {ev.course_or_project_code ? ` · ${ev.course_or_project_code}` : ""}
                      </p>
                      {ev.tags?.length ? (
                        <div className="mt-2 flex flex-wrap gap-1.5">
                          {ev.tags.map((t) => (
                            <span
                              key={t}
                              className="rounded-md border border-[#d6d3cb] bg-white px-2 py-0.5 font-mono text-[11px] text-[#4a4746]"
                            >
                              #{t}
                            </span>
                          ))}
                        </div>
                      ) : null}
                    </div>

                    <div className="flex flex-wrap items-center gap-2">
                      <StatusBadge
                        tone={
                          ev.verification_status === "verified"
                            ? "success"
                            : ev.verification_status === "flagged" ||
                                ev.verification_status === "rejected"
                              ? "danger"
                              : ev.verification_status === "analyzed"
                                ? "info"
                                : "warning"
                        }
                      >
                        {ev.verification_status}
                      </StatusBadge>

                      {ev.has_attachment ? (
                        <Button
                          size="sm"
                          variant="secondary"
                          onClick={async () => {
                            try {
                              await tenantService.downloadEvidenceAttachment(
                                instId,
                                ev.id,
                                undefined,
                                ev.original_filename || "evidence_attachment",
                              );
                            } catch (err) {
                              onFail(err);
                            }
                          }}
                        >
                          <Download className="h-3.5 w-3.5" />
                          Download ({ev.original_filename || "file"})
                        </Button>
                      ) : null}

                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() =>
                          setOpenRevisionsId((curr) => (curr === ev.id ? null : ev.id))
                        }
                      >
                        <History className="h-3.5 w-3.5" />
                        {openRevisionsId === ev.id ? "Hide History" : "Revisions"}
                      </Button>

                      {!ev.is_archived ? (
                        <Button
                          size="sm"
                          variant="lavender"
                          onClick={async () => {
                            try {
                              await tenantService.analyzeEvidence(instId, ev.id);
                              await Promise.all([loadEvidence(), onParentRefresh()]);
                              onNotify("Advisory AI analysis completed.");
                            } catch (err) {
                              onFail(err);
                            }
                          }}
                        >
                          <Sparkles className="h-3.5 w-3.5" />
                          Run Advisory Scan
                        </Button>
                      ) : null}

                      {isEditableDraft ? (
                        <>
                          <Button
                            size="sm"
                            variant="secondary"
                            onClick={() => startActionForm(ev, "edit")}
                          >
                            <Edit3 className="h-3.5 w-3.5" />
                            Edit Draft
                          </Button>
                          <Button
                            size="sm"
                            variant="primary"
                            onClick={() => startActionForm(ev, "resubmit")}
                          >
                            <RefreshCw className="h-3.5 w-3.5" />
                            Resubmit v{ev.version + 1}
                          </Button>
                          <Button
                            size="sm"
                            variant="danger"
                            onClick={() => setConfirmArchiveTarget(ev)}
                          >
                            <Archive className="h-3.5 w-3.5" />
                            Archive
                          </Button>
                        </>
                      ) : null}
                    </div>
                  </div>

                  <p className="mt-3 text-sm text-[#4a4746]">{ev.summary}</p>

                  {ev.file_sha256 ? (
                    <p className="mt-1.5 font-mono text-[11px] text-[#6e6a68]">
                      file_sha256:{ev.file_sha256.slice(0, 18)}... ·{" "}
                      {formatFileSize(ev.file_size_bytes)}
                    </p>
                  ) : null}

                  {ev.rejection_reason ? (
                    <div className="mt-3 rounded-xl border border-[#f7a6a0] bg-[#fee4e2] px-3.5 py-2 text-xs font-medium text-[#a61d14]">
                      Officer Note / Rejection Reason: {ev.rejection_reason}
                    </div>
                  ) : null}

                  {showForm ? (
                    <form
                      className="mt-4 grid gap-3 rounded-xl border-2 border-[#151313] bg-white p-4 text-xs sm:grid-cols-2"
                      onSubmit={async (e) => {
                        e.preventDefault();
                        try {
                          const payload = {
                            title: editTitle,
                            source_url: editUrl,
                            summary: editSummary,
                            claimed_skills: splitCsv(editSkills),
                            tags: splitCsv(editTags),
                            attachment: editFile,
                          };
                          if (resubmitId === ev.id) {
                            await tenantService.resubmitEvidence(instId, ev.id, payload);
                            onNotify(`Resubmitted '${editTitle}' as v${ev.version + 1}.`);
                          } else {
                            await tenantService.updateEvidence(instId, ev.id, payload);
                            onNotify(`Updated draft '${editTitle}'.`);
                          }
                          setEditingId(null);
                          setResubmitId(null);
                          setEditFile(null);
                          await Promise.all([loadEvidence(), onParentRefresh()]);
                        } catch (err) {
                          onFail(err);
                        }
                      }}
                    >
                      <p className="sm:col-span-2 text-sm font-bold text-[#151313]">
                        {resubmitId === ev.id
                          ? `Resubmit as v${ev.version + 1} (archives v${ev.version} into immutable history)`
                          : `Edit Draft (v${ev.version})`}
                      </p>
                      <Input
                        required
                        value={editTitle}
                        onChange={(e) => setEditTitle(e.target.value)}
                        placeholder="Title"
                      />
                      <Input
                        value={editUrl}
                        onChange={(e) => setEditUrl(e.target.value)}
                        placeholder="Source URL"
                      />
                      <Input
                        value={editSkills}
                        onChange={(e) => setEditSkills(e.target.value)}
                        placeholder="Claimed skills"
                      />
                      <Input
                        value={editTags}
                        onChange={(e) => setEditTags(e.target.value)}
                        placeholder="Tags"
                      />
                      <div className="sm:col-span-2">
                        <FileUploadDropzone
                          file={editFile}
                          onFileSelect={setEditFile}
                          hint="Optional replacement attachment for this version"
                        />
                      </div>
                      <div className="sm:col-span-2">
                        <Textarea
                          required
                          rows={2}
                          value={editSummary}
                          onChange={(e) => setEditSummary(e.target.value)}
                        />
                      </div>
                      <div className="sm:col-span-2 flex gap-2">
                        <Button type="submit" variant="primary" size="sm">
                          {resubmitId === ev.id ? `Submit v${ev.version + 1}` : "Save Draft"}
                        </Button>
                        <Button
                          variant="secondary"
                          size="sm"
                          onClick={() => {
                            setEditingId(null);
                            setResubmitId(null);
                          }}
                        >
                          Cancel
                        </Button>
                      </div>
                    </form>
                  ) : null}

                  {openRevisionsId === ev.id ? (
                    <EvidenceRevisionsPanel instId={instId} evidenceId={ev.id} onFail={onFail} />
                  ) : null}
                </div>
              );
            })}

            {!items.length ? (
              <EmptyState
                title="No matching evidence artifacts"
                description="Submit a project repository, certificate, or technical proof bundle above to begin verification."
              />
            ) : null}
          </div>
        )}

        <PaginationFooter
          page={page}
          totalPages={totalPages}
          totalCount={totalCount}
          onPageChange={setPage}
        />
      </Panel>

      <ConfirmDialog
        open={confirmArchiveTarget !== null}
        title="Archive this evidence draft?"
        description={`"${confirmArchiveTarget?.title ?? ""}" will be soft-archived and hidden from your default Evidence Vault view.`}
        confirmLabel="Archive Artifact"
        busy={archiving}
        onCancel={() => setConfirmArchiveTarget(null)}
        onConfirm={async () => {
          if (!confirmArchiveTarget) return;
          setArchiving(true);
          try {
            await tenantService.archiveEvidence(instId, confirmArchiveTarget.id);
            setConfirmArchiveTarget(null);
            await Promise.all([loadEvidence(), onParentRefresh()]);
            onNotify("Archived evidence draft.");
          } catch (err) {
            onFail(err);
          } finally {
            setArchiving(false);
          }
        }}
      />
    </div>
  );
}
