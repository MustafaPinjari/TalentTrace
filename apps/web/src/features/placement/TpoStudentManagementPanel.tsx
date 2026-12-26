"use client";

import { useCallback, useEffect, useState } from "react";
import {
  ArrowUpDown,
  Building2,
  CheckCircle2,
  FileSpreadsheet,
  GraduationCap,
  UserPlus,
  Users,
} from "lucide-react";

import { HorizontalBarChart, type ChartDatum } from "@/components/charts/BrandCharts";
import { Panel, StatCard, StatusBadge } from "@/components/shared/DashboardWidgets";
import {
  Badge,
  Button,
  EmptyState,
  FileUploadDropzone,
  Input,
  PaginationFooter,
  SearchField,
  Select,
} from "@/components/ui/Primitives";
import { tenantService } from "@/services/talenttrace";
import type {
  Department,
  EducationRecord,
  SkillCompetency,
  StudentAnalytics,
  StudentImportBatch,
  StudentImportResponse,
  StudentProfile,
  StudentStatus,
} from "@/types/domain";

interface TpoStudentManagementPanelProps {
  instId: string;
  competencies: SkillCompetency[];
  onParentRefresh: () => Promise<void>;
  onNotify: (message: string) => void;
  onFail: (error: unknown) => void;
}

export function TpoStudentManagementPanel({
  instId,
  competencies,
  onParentRefresh,
  onNotify,
  onFail,
}: TpoStudentManagementPanelProps) {
  const [departments, setDepartments] = useState<Department[]>([]);
  const [analytics, setAnalytics] = useState<StudentAnalytics | null>(null);
  const [studentsPage, setStudentsPage] = useState<StudentProfile[]>([]);
  const [totalCount, setTotalCount] = useState(0);
  const [selectedStudentId, setSelectedStudentId] = useState<string>("");
  const [selectedEducation, setSelectedEducation] = useState<EducationRecord[]>([]);
  const [importBatches, setImportBatches] = useState<StudentImportBatch[]>([]);

  // Directory filters & sorting
  const [searchQ, setSearchQ] = useState("");
  const [filterDeptId, setFilterDeptId] = useState("");
  const [filterStatus, setFilterStatus] = useState<StudentStatus | "">("");
  const [ordering, setOrdering] = useState<"enrollment_number" | "-cgpa">("enrollment_number");
  const [page, setPage] = useState(1);

  // Department creation
  const [deptCode, setDeptCode] = useState("");
  const [deptName, setDeptName] = useState("");

  // Staff onboarding
  const [showOnboard, setShowOnboard] = useState(false);
  const [onbEmail, setOnbEmail] = useState("");
  const [onbName, setOnbName] = useState("");
  const [onbEnroll, setOnbEnroll] = useState("");
  const [onbDeptRef, setOnbDeptRef] = useState("");
  const [onbGradYear, setOnbGradYear] = useState("2026");
  const [onbCgpa, setOnbCgpa] = useState("8.00");

  // CSV bulk import
  const [showImport, setShowImport] = useState(false);
  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [importPreview, setImportPreview] = useState<StudentImportResponse | null>(null);

  // Academic standing edit
  const [trackedStudentKey, setTrackedStudentKey] = useState("");
  const [editCgpa, setEditCgpa] = useState("");
  const [editGradYear, setEditGradYear] = useState("");
  const [editStatus, setEditStatus] = useState<StudentStatus>("active");
  const [editDeptRef, setEditDeptRef] = useState("");

  const loadDirectoryAndMeta = useCallback(async () => {
    try {
      const [depts, stats, pageRes, batches] = await Promise.all([
        tenantService.listDepartments(instId),
        tenantService.getStudentAnalytics(instId, filterDeptId || undefined),
        tenantService.listStudentsPage(instId, {
          q: searchQ || undefined,
          department_id: filterDeptId || undefined,
          status: filterStatus || undefined,
          ordering,
          page,
          page_size: 10,
        }),
        tenantService.listStudentImportBatches(instId),
      ]);
      setDepartments(depts);
      if (depts.length && !onbDeptRef) {
        setOnbDeptRef(depts[0].id);
      }
      setAnalytics(stats);
      setStudentsPage(pageRes.results);
      setTotalCount(pageRes.count);
      setImportBatches(batches);
      if (pageRes.results.length && !selectedStudentId) {
        setSelectedStudentId(pageRes.results[0].id);
      }
    } catch (err) {
      onFail(err);
    }
  }, [
    instId,
    filterDeptId,
    searchQ,
    filterStatus,
    ordering,
    page,
    onbDeptRef,
    selectedStudentId,
    onFail,
  ]);

  useEffect(() => {
    let active = true;
    Promise.resolve().then(() => {
      if (active) {
        void loadDirectoryAndMeta();
      }
    });
    return () => {
      active = false;
    };
  }, [loadDirectoryAndMeta]);

  const selectedStudent =
    studentsPage.find((s) => s.id === selectedStudentId) ?? studentsPage[0] ?? null;

  const currentStudentKey = selectedStudent
    ? `${selectedStudent.id}:${selectedStudent.updated_at}`
    : "";
  if (currentStudentKey !== trackedStudentKey) {
    setTrackedStudentKey(currentStudentKey);
    if (selectedStudent) {
      setEditCgpa(selectedStudent.cgpa);
      setEditGradYear(String(selectedStudent.graduation_year));
      setEditStatus(selectedStudent.status);
      setEditDeptRef(selectedStudent.department_ref ?? "");
    } else {
      setSelectedEducation([]);
    }
  }

  useEffect(() => {
    if (!selectedStudent) return;
    let active = true;
    tenantService
      .listEducation(instId, selectedStudent.id)
      .then((rows) => {
        if (active) setSelectedEducation(rows);
      })
      .catch(() => {
        if (active) setSelectedEducation([]);
      });
    return () => {
      active = false;
    };
  }, [instId, selectedStudent]);

  const totalPages = Math.max(1, Math.ceil(totalCount / 10));

  const departmentChartData: ChartDatum[] = (analytics?.department_breakdown ?? []).map((row) => ({
    label: row.department || "Unassigned",
    value: row.total,
    hint: `${row.consented} consented`,
    color: "lavender",
  }));

  const evidenceStatusChart: ChartDatum[] = analytics
    ? Object.entries(analytics.evidence_status_breakdown).map(([statusKey, count]) => ({
        label: statusKey,
        value: Number(count),
        color:
          statusKey === "verified"
            ? "green"
            : statusKey === "flagged" || statusKey === "rejected"
              ? "coral"
              : "yellow",
      }))
    : [];

  return (
    <div className="space-y-6">
      {analytics ? (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard
              label="Total Cohort"
              value={analytics.total_students}
              hint={`${analytics.active_students} active`}
              icon={<Users className="h-4 w-4 text-[#ff5734]" />}
            />
            <StatCard
              label="Recruiter Consented"
              value={analytics.consented_students}
              tone="yellow"
            />
            <StatCard
              label="Mean Cohort CGPA"
              value={analytics.average_cgpa}
              tone="lavender"
            />
            <StatCard
              label="Verified Evidence"
              value={analytics.evidence_status_breakdown.verified ?? 0}
              hint={`${analytics.evidence_status_breakdown.submitted ?? 0} awaiting review`}
            />
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <Panel
              title="Department Distribution"
              subtitle="Live enrollment distribution across verified academic units."
            >
              <HorizontalBarChart
                data={departmentChartData}
                emptyLabel="No departmental cohorts populated yet."
              />
            </Panel>
            <Panel
              title="Cohort Evidence Verification"
              subtitle="Institutional evidence pipeline statuses."
            >
              <HorizontalBarChart
                data={evidenceStatusChart}
                emptyLabel="No evidence submissions in selected scope yet."
              />
            </Panel>
          </div>
        </>
      ) : null}

      <div className="grid gap-6 lg:grid-cols-3">
        <Panel
          title="Student Directory"
          subtitle={`${totalCount} student(s) in verified tenant roster.`}
          action={
            <div className="flex flex-wrap gap-2">
              <Button
                size="sm"
                variant="lavender"
                onClick={() => {
                  setShowOnboard((v) => !v);
                  setShowImport(false);
                }}
              >
                <UserPlus className="h-3.5 w-3.5" />
                Onboard
              </Button>
              <Button
                size="sm"
                variant="secondary"
                onClick={() => {
                  setShowImport((v) => !v);
                  setShowOnboard(false);
                }}
              >
                <FileSpreadsheet className="h-3.5 w-3.5" />
                CSV Import
              </Button>
            </div>
          }
        >
          <div className="mb-3 space-y-2.5">
            <SearchField
              value={searchQ}
              onChange={(val) => {
                setSearchQ(val);
                setPage(1);
              }}
              placeholder="Search name, email, enrollment..."
            />
            <div className="grid grid-cols-2 gap-2">
              <Select
                value={filterDeptId}
                onChange={(e) => {
                  setFilterDeptId(e.target.value);
                  setPage(1);
                }}
                className="h-9 text-xs"
              >
                <option value="">All departments</option>
                {departments.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.code} — {d.name}
                  </option>
                ))}
              </Select>
              <Select
                value={filterStatus}
                onChange={(e) => {
                  setFilterStatus(e.target.value as StudentStatus | "");
                  setPage(1);
                }}
                className="h-9 text-xs"
              >
                <option value="">All statuses</option>
                <option value="active">Active</option>
                <option value="placed">Placed</option>
                <option value="graduated">Graduated</option>
                <option value="inactive">Inactive</option>
              </Select>
            </div>
            <Button
              size="sm"
              variant="secondary"
              className="w-full"
              onClick={() =>
                setOrdering((curr) => (curr === "enrollment_number" ? "-cgpa" : "enrollment_number"))
              }
            >
              <ArrowUpDown className="h-3.5 w-3.5" />
              Sort: {ordering === "enrollment_number" ? "Enrollment (A–Z)" : "Highest CGPA"}
            </Button>
          </div>

          <div className="space-y-2">
            {studentsPage.map((s) => {
              const isSelected = selectedStudent?.id === s.id;
              return (
                <button
                  key={s.id}
                  type="button"
                  onClick={() => setSelectedStudentId(s.id)}
                  className={`w-full rounded-xl border px-3.5 py-3 text-left text-xs transition-all cursor-pointer ${
                    isSelected
                      ? "border-[#151313] bg-[#f2eafe] shadow-[0_2px_0_#151313]"
                      : "border-[#e2dfd7] bg-[#f7f7f5] hover:border-[#151313]"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-sm font-semibold text-[#151313]">{s.full_name}</p>
                    <StatusBadge tone={s.status === "active" ? "success" : "neutral"}>
                      {s.status}
                    </StatusBadge>
                  </div>
                  <p className="tt-tabular mt-1 font-mono text-[#4a4746]">
                    {s.enrollment_number} · {s.department_code || s.department} · CGPA {s.cgpa}
                  </p>
                </button>
              );
            })}
            {!studentsPage.length ? (
              <EmptyState
                title="No matching students"
                description="Try clearing search keywords or selecting all departments."
              />
            ) : null}
          </div>

          <PaginationFooter
            page={page}
            totalPages={totalPages}
            totalCount={totalCount}
            onPageChange={setPage}
          />
        </Panel>

        <div className="space-y-6 lg:col-span-2">
          {showOnboard ? (
            <Panel
              title="Onboard Student Account"
              subtitle="Provisions user membership if needed and records institution-verified academic standing."
              highlight="ink"
            >
              <form
                className="grid gap-3 text-xs sm:grid-cols-2"
                onSubmit={async (e) => {
                  e.preventDefault();
                  try {
                    const created = await tenantService.createStudent(instId, {
                      email: onbEmail,
                      full_name: onbName,
                      enrollment_number: onbEnroll,
                      department_ref: onbDeptRef || null,
                      graduation_year: Number(onbGradYear) || 2026,
                      cgpa: onbCgpa,
                    });
                    setOnbEmail("");
                    setOnbName("");
                    setOnbEnroll("");
                    setSelectedStudentId(created.id);
                    setShowOnboard(false);
                    await Promise.all([loadDirectoryAndMeta(), onParentRefresh()]);
                    onNotify(`Onboarded student ${created.enrollment_number}.`);
                  } catch (err) {
                    onFail(err);
                  }
                }}
              >
                <Input
                  required
                  type="email"
                  value={onbEmail}
                  onChange={(e) => setOnbEmail(e.target.value)}
                  placeholder="Student email"
                />
                <Input
                  value={onbName}
                  onChange={(e) => setOnbName(e.target.value)}
                  placeholder="Full name"
                />
                <Input
                  required
                  value={onbEnroll}
                  onChange={(e) => setOnbEnroll(e.target.value)}
                  placeholder="Enrollment number"
                />
                <Select
                  value={onbDeptRef}
                  onChange={(e) => setOnbDeptRef(e.target.value)}
                >
                  {departments.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.code} — {d.name}
                    </option>
                  ))}
                </Select>
                <Input
                  type="number"
                  value={onbGradYear}
                  onChange={(e) => setOnbGradYear(e.target.value)}
                  placeholder="Graduation year"
                />
                <Input
                  value={onbCgpa}
                  onChange={(e) => setOnbCgpa(e.target.value)}
                  placeholder="CGPA (0.00 - 10.00)"
                />
                <div className="sm:col-span-2 flex gap-2">
                  <Button type="submit" variant="primary" size="sm">
                    Create Student Dossier
                  </Button>
                  <Button variant="secondary" size="sm" onClick={() => setShowOnboard(false)}>
                    Cancel
                  </Button>
                </div>
              </form>
            </Panel>
          ) : null}

          {showImport ? (
            <Panel
              title="Bulk Student CSV Import"
              subtitle="Columns: email, full_name, enrollment_number, department_code, graduation_year, cgpa, status. Run a dry-run preview first."
              highlight="ink"
            >
              <div className="space-y-3 text-xs">
                <FileUploadDropzone
                  file={csvFile}
                  accept=".csv,text/csv"
                  hint="CSV up to 2 MB / 1,000 rows · formula injection neutralized server-side"
                  onFileSelect={(f) => {
                    setCsvFile(f);
                    setImportPreview(null);
                  }}
                />
                <div className="flex flex-wrap gap-2">
                  <Button
                    size="sm"
                    variant="secondary"
                    disabled={!csvFile}
                    onClick={async () => {
                      if (!csvFile) return;
                      try {
                        const res = await tenantService.importStudentsCsv(instId, csvFile, true);
                        setImportPreview(res);
                        await loadDirectoryAndMeta();
                        onNotify(`Dry-run validated ${res.batch.total_rows} row(s).`);
                      } catch (err) {
                        onFail(err);
                      }
                    }}
                  >
                    Validate Dry Run
                  </Button>
                  <Button
                    size="sm"
                    variant="primary"
                    disabled={!csvFile}
                    onClick={async () => {
                      if (!csvFile) return;
                      try {
                        const res = await tenantService.importStudentsCsv(instId, csvFile, false);
                        setImportPreview(res);
                        await Promise.all([loadDirectoryAndMeta(), onParentRefresh()]);
                        onNotify(
                          `Imported CSV: ${res.batch.created_count} created, ${res.batch.updated_count} updated.`,
                        );
                      } catch (err) {
                        onFail(err);
                      }
                    }}
                  >
                    Commit Import
                  </Button>
                </div>

                {importPreview ? (
                  <div className="rounded-xl border border-[#e2dfd7] bg-[#f7f7f5] p-3.5">
                    <p className="font-semibold text-[#151313]">
                      {importPreview.dry_run ? "Dry-Run Summary" : "Committed Batch"}:{" "}
                      {importPreview.batch.created_count} create ·{" "}
                      {importPreview.batch.updated_count} update ·{" "}
                      {importPreview.batch.error_count} error(s)
                    </p>
                    {importPreview.batch.errors_summary.length ? (
                      <ul className="mt-2 list-disc pl-4 text-[#a61d14]">
                        {importPreview.batch.errors_summary.map((er, idx) => (
                          <li key={idx}>
                            Row {er.row}: {er.error}
                          </li>
                        ))}
                      </ul>
                    ) : null}
                  </div>
                ) : null}

                {importBatches.length ? (
                  <div className="space-y-1.5 border-t border-[#ece9e2] pt-3">
                    <p className="font-mono text-[11px] font-semibold text-[#6e6a68]">
                      Recent Import Batches
                    </p>
                    {importBatches.slice(0, 5).map((b) => (
                      <div
                        key={b.id}
                        className="flex items-center justify-between rounded-lg border border-[#e2dfd7] bg-[#f7f7f5] px-3 py-2"
                      >
                        <span className="font-medium text-[#151313]">{b.filename}</span>
                        <span className="tt-tabular font-mono text-[#4a4746]">
                          {b.status} · +{b.created_count} / ~{b.updated_count} / !{b.error_count}
                        </span>
                      </div>
                    ))}
                  </div>
                ) : null}
              </div>
            </Panel>
          ) : null}

          <Panel title="Student Competency Dossier & Academic Standing">
            {selectedStudent ? (
              <div className="space-y-5">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <p className="text-lg font-bold text-[#151313]">
                      {selectedStudent.full_name}
                    </p>
                    <p className="tt-tabular font-mono text-xs text-[#6e6a68]">
                      {selectedStudent.enrollment_number} · {selectedStudent.department} ·{" "}
                      {selectedStudent.user_email}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <StatusBadge tone={selectedStudent.is_recruiter_visible ? "success" : "neutral"}>
                      {selectedStudent.is_recruiter_visible ? "Consented" : "Private"}
                    </StatusBadge>
                    <StatusBadge tone={selectedStudent.status === "active" ? "success" : "neutral"}>
                      {selectedStudent.status}
                    </StatusBadge>
                  </div>
                </div>

                <p className="text-sm text-[#4a4746]">
                  {selectedStudent.bio || "No engineering bio provided."}
                </p>

                <form
                  className="grid gap-3 rounded-xl border border-[#e2dfd7] bg-[#f7f7f5] p-4 text-xs sm:grid-cols-4"
                  onSubmit={async (e) => {
                    e.preventDefault();
                    try {
                      await tenantService.updateStudentAcademic(instId, selectedStudent.id, {
                        cgpa: editCgpa,
                        graduation_year: Number(editGradYear) || selectedStudent.graduation_year,
                        status: editStatus,
                        department_ref: editDeptRef || null,
                      });
                      await Promise.all([loadDirectoryAndMeta(), onParentRefresh()]);
                      onNotify(`Updated verified standing for ${selectedStudent.full_name}.`);
                    } catch (err) {
                      onFail(err);
                    }
                  }}
                >
                  <label className="space-y-1">
                    <span className="font-semibold text-[#151313]">Verified CGPA</span>
                    <Input
                      value={editCgpa}
                      onChange={(e) => setEditCgpa(e.target.value)}
                      className="h-9"
                    />
                  </label>
                  <label className="space-y-1">
                    <span className="font-semibold text-[#151313]">Grad Year</span>
                    <Input
                      type="number"
                      value={editGradYear}
                      onChange={(e) => setEditGradYear(e.target.value)}
                      className="h-9"
                    />
                  </label>
                  <label className="space-y-1">
                    <span className="font-semibold text-[#151313]">Status</span>
                    <Select
                      value={editStatus}
                      onChange={(e) => setEditStatus(e.target.value as StudentStatus)}
                      className="h-9"
                    >
                      <option value="active">Active</option>
                      <option value="placed">Placed</option>
                      <option value="graduated">Graduated</option>
                      <option value="inactive">Inactive</option>
                    </Select>
                  </label>
                  <label className="space-y-1">
                    <span className="font-semibold text-[#151313]">Department</span>
                    <Select
                      value={editDeptRef}
                      onChange={(e) => setEditDeptRef(e.target.value)}
                      className="h-9"
                    >
                      <option value="">Unlinked</option>
                      {departments.map((d) => (
                        <option key={d.id} value={d.id}>
                          {d.code}
                        </option>
                      ))}
                    </Select>
                  </label>
                  <div className="sm:col-span-4">
                    <Button type="submit" variant="primary" size="sm">
                      Save Verified Standing
                    </Button>
                  </div>
                </form>

                <div>
                  <p className="text-xs font-semibold text-[#151313]">Competencies</p>
                  <div className="mt-2 flex flex-wrap gap-2">
                    {competencies
                      .filter((c) => c.enrollment_number === selectedStudent.enrollment_number)
                      .map((c) => (
                        <StatusBadge
                          key={c.id}
                          tone={c.verification_state === "verified" ? "success" : "neutral"}
                        >
                          {c.skill_name} ({c.confidence_score}%)
                        </StatusBadge>
                      ))}
                  </div>
                </div>

                <div>
                  <p className="flex items-center gap-1.5 text-xs font-semibold text-[#151313]">
                    <GraduationCap className="h-4 w-4 text-[#5a3494]" />
                    Education Records Verification
                  </p>
                  {selectedEducation.length ? (
                    <div className="mt-2.5 space-y-2">
                      {selectedEducation.map((ed) => (
                        <div
                          key={ed.id}
                          className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#e2dfd7] bg-[#f7f7f5] px-3.5 py-2.5 text-xs"
                        >
                          <div>
                            <p className="font-semibold text-[#151313]">
                              {ed.degree} — {ed.institution_name}
                            </p>
                            <p className="text-[#6e6a68]">
                              {ed.start_year}–{ed.end_year ?? "Present"}
                              {ed.grade ? ` · ${ed.grade}` : ""}
                            </p>
                          </div>
                          <Button
                            size="sm"
                            variant={ed.is_verified_by_institution ? "lavender" : "primary"}
                            onClick={async () => {
                              try {
                                const updated = await tenantService.updateEducation(
                                  instId,
                                  ed.id,
                                  {
                                    is_verified_by_institution: !ed.is_verified_by_institution,
                                  },
                                );
                                setSelectedEducation((prev) =>
                                  prev.map((row) => (row.id === updated.id ? updated : row)),
                                );
                                onNotify(
                                  updated.is_verified_by_institution
                                    ? `Verified ${updated.degree}.`
                                    : `Unlocked ${updated.degree}.`,
                                );
                              } catch (err) {
                                onFail(err);
                              }
                            }}
                          >
                            <CheckCircle2 className="h-3.5 w-3.5" />
                            {ed.is_verified_by_institution ? "Verified (Unlock)" : "Verify Record"}
                          </Button>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="mt-1.5 text-xs text-[#6e6a68]">
                      No supplementary education records for this student.
                    </p>
                  )}
                </div>
              </div>
            ) : (
              <EmptyState
                title="No student selected"
                description="Pick a student from the institutional roster on the left to inspect academic standing."
              />
            )}
          </Panel>

          <Panel
            title="Institutional Departments Catalog"
            subtitle="Create or toggle academic departments scoped strictly to this institution."
            action={<Building2 className="h-4 w-4 text-[#5a3494]" />}
          >
            <form
              className="mb-4 flex flex-wrap gap-2.5 text-xs"
              onSubmit={async (e) => {
                e.preventDefault();
                try {
                  await tenantService.createDepartment(instId, {
                    code: deptCode,
                    name: deptName,
                    is_active: true,
                  });
                  setDeptCode("");
                  setDeptName("");
                  await loadDirectoryAndMeta();
                  onNotify("Created department.");
                } catch (err) {
                  onFail(err);
                }
              }}
            >
              <Input
                required
                value={deptCode}
                onChange={(e) => setDeptCode(e.target.value)}
                placeholder="Code (e.g. AIDS)"
                className="h-9 w-32"
              />
              <Input
                required
                value={deptName}
                onChange={(e) => setDeptName(e.target.value)}
                placeholder="Department Name"
                className="h-9 flex-1 min-w-[200px]"
              />
              <Button type="submit" variant="primary" size="sm">
                Add Department
              </Button>
            </form>
            <div className="flex flex-wrap gap-2">
              {departments.map((d) => (
                <button
                  key={d.id}
                  type="button"
                  onClick={async () => {
                    try {
                      await tenantService.updateDepartment(instId, d.id, {
                        is_active: !d.is_active,
                      });
                      await loadDirectoryAndMeta();
                    } catch (err) {
                      onFail(err);
                    }
                  }}
                  className="flex cursor-pointer items-center gap-2 rounded-xl border border-[#d6d3cb] bg-[#f7f7f5] px-3 py-1.5 text-xs transition-colors hover:border-[#151313]"
                >
                  <Badge tone="lavender">{d.code}</Badge>
                  <span className="font-medium text-[#151313]">{d.name}</span>
                  <StatusBadge tone={d.is_active ? "success" : "neutral"}>
                    {d.is_active ? "Active" : "Paused"}
                  </StatusBadge>
                </button>
              ))}
            </div>
          </Panel>
        </div>
      </div>
    </div>
  );
}
