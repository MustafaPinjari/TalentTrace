"use client";

import { useEffect, useState } from "react";
import {
  CheckCircle2,
  Edit3,
  Eye,
  EyeOff,
  GraduationCap,
  Lock,
  Plus,
  Trash2,
} from "lucide-react";

import { Panel, StatusBadge } from "@/components/shared/DashboardWidgets";
import {
  Badge,
  Button,
  ConfirmDialog,
  EmptyState,
  Input,
  Select,
  Textarea,
} from "@/components/ui/Primitives";
import { tenantService } from "@/services/talenttrace";
import type { Department, EducationRecord, StudentProfile } from "@/types/domain";

interface StudentOnboardingAndProfilePanelProps {
  instId: string;
  profile: StudentProfile | null;
  education: EducationRecord[];
  onProfileUpdated: (profile: StudentProfile) => void;
  onRefresh: () => Promise<void>;
  onNotify: (message: string) => void;
  onFail: (error: unknown) => void;
}

export function StudentOnboardingAndProfilePanel({
  instId,
  profile,
  education,
  onProfileUpdated,
  onRefresh,
  onNotify,
  onFail,
}: StudentOnboardingAndProfilePanelProps) {
  const [departments, setDepartments] = useState<Department[]>([]);

  // Self-onboarding state (used when student has no dossier yet)
  const [onbEnrollment, setOnbEnrollment] = useState("");
  const [onbDeptRef, setOnbDeptRef] = useState("");
  const [onbDeptFallback, setOnbDeptFallback] = useState("");
  const [onbGradYear, setOnbGradYear] = useState("2026");

  // Profile self-service edit state
  const [trackedProfileKey, setTrackedProfileKey] = useState<string>("");
  const [github, setGithub] = useState(profile?.github_username ?? "");
  const [linkedin, setLinkedin] = useState(profile?.linkedin_url ?? "");
  const [portfolio, setPortfolio] = useState(profile?.portfolio_url ?? "");
  const [bio, setBio] = useState(profile?.bio ?? "");
  const [interestsText, setInterestsText] = useState((profile?.career_interests ?? []).join(", "));
  const [softSkillsText, setSoftSkillsText] = useState((profile?.soft_skills ?? []).join(", "));

  // Education create / edit state
  const [showEduForm, setShowEduForm] = useState(false);
  const [editingEduId, setEditingEduId] = useState<string | null>(null);
  const [eduDegree, setEduDegree] = useState("");
  const [eduInst, setEduInst] = useState("");
  const [eduField, setEduField] = useState("");
  const [eduStartYear, setEduStartYear] = useState("2022");
  const [eduEndYear, setEduEndYear] = useState("2026");
  const [eduGrade, setEduGrade] = useState("");
  const [confirmDeleteEdu, setConfirmDeleteEdu] = useState<EducationRecord | null>(null);
  const [deletingEdu, setDeletingEdu] = useState(false);

  const currentProfileKey = profile ? `${profile.id}:${profile.updated_at}` : "";
  if (currentProfileKey && currentProfileKey !== trackedProfileKey) {
    setTrackedProfileKey(currentProfileKey);
    setGithub(profile?.github_username ?? "");
    setLinkedin(profile?.linkedin_url ?? "");
    setPortfolio(profile?.portfolio_url ?? "");
    setBio(profile?.bio ?? "");
    setInterestsText((profile?.career_interests ?? []).join(", "));
    setSoftSkillsText((profile?.soft_skills ?? []).join(", "));
  }

  useEffect(() => {
    let active = true;
    tenantService
      .listDepartments(instId, true)
      .then((rows) => {
        if (!active) return;
        setDepartments(rows);
        if (rows.length && !onbDeptRef) {
          setOnbDeptRef(rows[0].id);
        }
      })
      .catch(() => {
        /* optional department prefill */
      });
    return () => {
      active = false;
    };
  }, [instId, onbDeptRef]);

  const splitCsv = (raw: string) =>
    raw
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);

  if (!profile) {
    return (
      <Panel
        title="Complete Student Institutional Onboarding"
        subtitle="Initialize your academic dossier within this institution before submitting evidence or applying to drives."
        highlight="lavender"
      >
        <form
          className="grid gap-4 sm:grid-cols-2"
          onSubmit={async (e) => {
            e.preventDefault();
            try {
              const created = await tenantService.onboardStudent(instId, {
                enrollment_number: onbEnrollment,
                department_ref: onbDeptRef || null,
                department: onbDeptRef ? "" : onbDeptFallback,
                graduation_year: Number(onbGradYear) || 2026,
                github_username: github,
                linkedin_url: linkedin,
                portfolio_url: portfolio,
                bio,
                career_interests: splitCsv(interestsText),
                soft_skills: splitCsv(softSkillsText),
              });
              onProfileUpdated(created);
              await onRefresh();
              onNotify("Completed institutional student onboarding.");
            } catch (err) {
              onFail(err);
            }
          }}
        >
          <div>
            <label className="mb-1.5 block text-xs font-semibold text-[#151313]">
              Enrollment Number
            </label>
            <Input
              required
              value={onbEnrollment}
              onChange={(e) => setOnbEnrollment(e.target.value)}
              placeholder="e.g. QIT2026CS099"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold text-[#151313]">
              Academic Department
            </label>
            {departments.length ? (
              <Select value={onbDeptRef} onChange={(e) => setOnbDeptRef(e.target.value)}>
                {departments.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.code} — {d.name}
                  </option>
                ))}
              </Select>
            ) : (
              <Input
                required
                value={onbDeptFallback}
                onChange={(e) => setOnbDeptFallback(e.target.value)}
                placeholder="Department name"
              />
            )}
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold text-[#151313]">
              Graduation Year
            </label>
            <Input
              type="number"
              min={2000}
              max={2100}
              value={onbGradYear}
              onChange={(e) => setOnbGradYear(e.target.value)}
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold text-[#151313]">
              GitHub Username
            </label>
            <Input
              value={github}
              onChange={(e) => setGithub(e.target.value)}
              placeholder="github-handle"
            />
          </div>

          <div className="sm:col-span-2">
            <label className="mb-1.5 block text-xs font-semibold text-[#151313]">
              Portfolio URL
            </label>
            <Input
              value={portfolio}
              onChange={(e) => setPortfolio(e.target.value)}
              placeholder="https://portfolio.example.dev"
            />
          </div>

          <div className="sm:col-span-2">
            <label className="mb-1.5 block text-xs font-semibold text-[#151313]">
              Engineering Focus &amp; Bio
            </label>
            <Textarea
              rows={3}
              value={bio}
              onChange={(e) => setBio(e.target.value)}
              placeholder="Summarize your technical areas and build highlights"
            />
          </div>

          <div className="sm:col-span-2">
            <Button type="submit" variant="primary">
              Complete Onboarding
            </Button>
          </div>
        </form>
      </Panel>
    );
  }

  return (
    <div className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-2">
        <Panel
          title="Academic & Institutional Identity"
          subtitle="Enrollment, department, academic standing, and CGPA are institution-verified read-only fields."
          action={
            <Badge tone="neutral">
              <Lock className="h-3 w-3" />
              Verified Read-Only
            </Badge>
          }
        >
          <dl className="grid gap-4 rounded-xl border border-[#e2dfd7] bg-[#f7f7f5] p-4 text-sm sm:grid-cols-2">
            <div>
              <dt className="text-xs font-medium text-[#6e6a68]">Enrollment Number</dt>
              <dd className="tt-tabular mt-1 font-mono font-semibold text-[#151313]">
                {profile.enrollment_number}
              </dd>
            </div>
            <div>
              <dt className="text-xs font-medium text-[#6e6a68]">Department</dt>
              <dd className="mt-1 font-medium text-[#151313]">
                {profile.department_code ? `${profile.department_code} · ` : ""}
                {profile.department}
              </dd>
            </div>
            <div>
              <dt className="text-xs font-medium text-[#6e6a68]">Graduation Year</dt>
              <dd className="tt-tabular mt-1 font-mono font-medium text-[#151313]">
                {profile.graduation_year}
              </dd>
            </div>
            <div>
              <dt className="text-xs font-medium text-[#6e6a68]">Verified CGPA &amp; Standing</dt>
              <dd className="mt-1 flex items-center gap-2 font-mono font-bold text-[#ff5734]">
                <span className="tt-tabular text-base">{profile.cgpa}</span>
                <StatusBadge tone={profile.status === "active" ? "success" : "neutral"}>
                  {profile.status}
                </StatusBadge>
              </dd>
            </div>
          </dl>

          {/* Education History CRUD */}
          <div className="mt-6 border-t border-[#ece9e2] pt-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <GraduationCap className="h-4 w-4 text-[#5a3494]" />
                <p className="text-sm font-semibold text-[#151313]">Education History</p>
              </div>
              <Button
                size="sm"
                variant="lavender"
                onClick={() => {
                  setEditingEduId(null);
                  setEduDegree("");
                  setEduInst("");
                  setEduField("");
                  setEduStartYear("2022");
                  setEduEndYear("2026");
                  setEduGrade("");
                  setShowEduForm((prev) => !prev);
                }}
              >
                <Plus className="h-3.5 w-3.5" />
                {showEduForm ? "Close Form" : "Add Education"}
              </Button>
            </div>

            {showEduForm ? (
              <form
                className="mt-4 grid gap-3 rounded-xl border border-[#151313] bg-[#f7f7f5] p-4 sm:grid-cols-2"
                onSubmit={async (e) => {
                  e.preventDefault();
                  try {
                    const payload = {
                      degree: eduDegree,
                      institution_name: eduInst,
                      field_of_study: eduField,
                      start_year: Number(eduStartYear) || 2022,
                      end_year: eduEndYear ? Number(eduEndYear) : null,
                      grade: eduGrade,
                    };
                    if (editingEduId) {
                      await tenantService.updateEducation(instId, editingEduId, payload);
                      onNotify("Updated self-reported education record.");
                    } else {
                      await tenantService.addEducation(instId, payload);
                      onNotify("Added education record.");
                    }
                    setShowEduForm(false);
                    setEditingEduId(null);
                    await onRefresh();
                  } catch (err) {
                    onFail(err);
                  }
                }}
              >
                <Input
                  required
                  value={eduDegree}
                  onChange={(e) => setEduDegree(e.target.value)}
                  placeholder="Degree (e.g. B.Tech CSE)"
                />
                <Input
                  required
                  value={eduInst}
                  onChange={(e) => setEduInst(e.target.value)}
                  placeholder="School / College name"
                />
                <Input
                  value={eduField}
                  onChange={(e) => setEduField(e.target.value)}
                  placeholder="Field of study"
                />
                <Input
                  value={eduGrade}
                  onChange={(e) => setEduGrade(e.target.value)}
                  placeholder="Grade / CGPA"
                />
                <Input
                  required
                  type="number"
                  value={eduStartYear}
                  onChange={(e) => setEduStartYear(e.target.value)}
                  placeholder="Start year"
                />
                <Input
                  type="number"
                  value={eduEndYear}
                  onChange={(e) => setEduEndYear(e.target.value)}
                  placeholder="End year (optional)"
                />
                <div className="sm:col-span-2 flex gap-2">
                  <Button type="submit" variant="primary" size="sm">
                    {editingEduId ? "Save Changes" : "Save Record"}
                  </Button>
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={() => {
                      setShowEduForm(false);
                      setEditingEduId(null);
                    }}
                  >
                    Cancel
                  </Button>
                </div>
              </form>
            ) : null}

            <div className="mt-4 space-y-2.5">
              {education.map((ed) => (
                <div
                  key={ed.id}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#e2dfd7] bg-white px-4 py-3 text-xs"
                >
                  <div>
                    <p className="font-semibold text-[#151313]">
                      {ed.degree}
                      {ed.field_of_study ? ` · ${ed.field_of_study}` : ""}
                    </p>
                    <p className="mt-0.5 text-[#6e6a68]">
                      {ed.institution_name} · {ed.start_year}–{ed.end_year ?? "Present"}
                      {ed.grade ? ` · ${ed.grade}` : ""}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <StatusBadge tone={ed.is_verified_by_institution ? "success" : "neutral"}>
                      {ed.is_verified_by_institution ? "Verified (Locked)" : "Self-Reported"}
                    </StatusBadge>
                    {!ed.is_verified_by_institution ? (
                      <>
                        <Button
                          size="sm"
                          variant="secondary"
                          onClick={() => {
                            setEditingEduId(ed.id);
                            setEduDegree(ed.degree);
                            setEduInst(ed.institution_name);
                            setEduField(ed.field_of_study);
                            setEduStartYear(String(ed.start_year));
                            setEduEndYear(ed.end_year ? String(ed.end_year) : "");
                            setEduGrade(ed.grade);
                            setShowEduForm(true);
                          }}
                        >
                          <Edit3 className="h-3 w-3" />
                          Edit
                        </Button>
                        <Button
                          size="sm"
                          variant="danger"
                          onClick={() => setConfirmDeleteEdu(ed)}
                        >
                          <Trash2 className="h-3 w-3" />
                          Remove
                        </Button>
                      </>
                    ) : null}
                  </div>
                </div>
              ))}
              {!education.length ? (
                <EmptyState
                  title="No supplementary education records"
                  description="Add prior diplomas, high-school credentials, or specializations for your institutional dossier."
                />
              ) : null}
            </div>
          </div>
        </Panel>

        <Panel
          title="Portfolio & Recruiter Consent"
          subtitle="Manage your engineering identity and choose whether consented institutional recruiters can inspect your verified dossier."
        >
          {/* Consent highlight box */}
          <div
            className={`mb-5 flex flex-wrap items-center justify-between gap-3 rounded-xl border-2 border-[#151313] p-4 ${
              profile.is_recruiter_visible ? "bg-[#fef5d4]" : "bg-[#efeee9]"
            }`}
          >
            <div className="flex items-start gap-3">
              {profile.is_recruiter_visible ? (
                <Eye className="mt-0.5 h-5 w-5 text-[#146c43]" />
              ) : (
                <EyeOff className="mt-0.5 h-5 w-5 text-[#4a4746]" />
              )}
              <div>
                <p className="text-sm font-bold text-[#151313]">
                  Recruiter Visibility:{" "}
                  {profile.is_recruiter_visible ? "Consent Active" : "Private Dossier"}
                </p>
                <p className="mt-0.5 text-xs text-[#4a4746]">
                  {profile.is_recruiter_visible
                    ? "Recruiters in this tenant can inspect verified skills and approved evidence."
                    : "Hidden from external recruiter discovery until you opt in."}
                </p>
              </div>
            </div>
            <Button
              size="sm"
              variant={profile.is_recruiter_visible ? "ink" : "primary"}
              onClick={async () => {
                try {
                  const updated = await tenantService.updateMyStudentProfile(instId, {
                    is_recruiter_visible: !profile.is_recruiter_visible,
                  });
                  onProfileUpdated(updated);
                  onNotify(
                    updated.is_recruiter_visible
                      ? "Recruiter consent enabled."
                      : "Dossier set to private.",
                  );
                } catch (err) {
                  onFail(err);
                }
              }}
            >
              Consent: {profile.is_recruiter_visible ? "Visible to Recruiters" : "Private"} (Toggle)
            </Button>
          </div>

          <div className="space-y-3.5">
            <div>
              <label className="mb-1 block text-xs font-semibold text-[#151313]">
                GitHub Username
              </label>
              <Input
                value={github}
                onChange={(e) => setGithub(e.target.value)}
                placeholder="GitHub username"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-[#151313]">
                LinkedIn Profile URL
              </label>
              <Input
                value={linkedin}
                onChange={(e) => setLinkedin(e.target.value)}
                placeholder="https://linkedin.com/in/your-handle"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-[#151313]">
                Portfolio URL
              </label>
              <Input
                value={portfolio}
                onChange={(e) => setPortfolio(e.target.value)}
                placeholder="https://..."
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-[#151313]">
                Career Interests
              </label>
              <Input
                value={interestsText}
                onChange={(e) => setInterestsText(e.target.value)}
                placeholder="Distributed Systems, Backend Engineering"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-[#151313]">
                Soft Skills
              </label>
              <Input
                value={softSkillsText}
                onChange={(e) => setSoftSkillsText(e.target.value)}
                placeholder="Technical Writing, Code Review"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-[#151313]">
                Engineering Bio
              </label>
              <Textarea
                rows={3}
                value={bio}
                onChange={(e) => setBio(e.target.value)}
                placeholder="Engineering bio"
              />
            </div>
            <Button
              variant="primary"
              onClick={async () => {
                try {
                  const updated = await tenantService.updateMyStudentProfile(instId, {
                    github_username: github,
                    linkedin_url: linkedin,
                    portfolio_url: portfolio,
                    bio,
                    career_interests: splitCsv(interestsText),
                    soft_skills: splitCsv(softSkillsText),
                  });
                  onProfileUpdated(updated);
                  onNotify("Updated student portfolio links and preferences.");
                } catch (err) {
                  onFail(err);
                }
              }}
            >
              <CheckCircle2 className="h-4 w-4" />
              Save Portfolio
            </Button>
          </div>
        </Panel>
      </div>

      <ConfirmDialog
        open={confirmDeleteEdu !== null}
        title="Remove education record?"
        description={`This removes self-reported education entry "${confirmDeleteEdu?.degree ?? ""}" from your profile.`}
        confirmLabel="Remove Record"
        busy={deletingEdu}
        onCancel={() => setConfirmDeleteEdu(null)}
        onConfirm={async () => {
          if (!confirmDeleteEdu) return;
          setDeletingEdu(true);
          try {
            await tenantService.deleteEducation(instId, confirmDeleteEdu.id);
            setConfirmDeleteEdu(null);
            await onRefresh();
            onNotify("Deleted self-reported education record.");
          } catch (err) {
            onFail(err);
          } finally {
            setDeletingEdu(false);
          }
        }}
      />
    </div>
  );
}
