import {
  CheckIcon,
  GitBranchIcon,
  ShieldCheckIcon,
  TerminalIcon,
} from "@/components/ui/Icons";

const TRACE_ARTIFACTS = [
  {
    id: "EV-104",
    label: "Repository · multi-tenant-api",
    detail: "Commit history & schema tests inspected",
    status: "Verified",
    icon: "repo",
  },
  {
    id: "AS-019",
    label: "Practical check · Query isolation",
    detail: "4 / 4 tenant boundary assertions passed",
    status: "Passed",
    icon: "terminal",
  },
  {
    id: "CR-082",
    label: "Internship record · Backend systems",
    detail: "SHA-256 fingerprint recorded",
    status: "Verified",
    icon: "check",
  },
] as const;

export function CompetencyTracePreview() {
  return (
    <div
      aria-label="Illustrative student competency trace dossier"
      className="rounded-2xl border border-[rgba(238,240,245,0.08)] bg-[#07080d] p-2 shadow-[inset_0_1px_0_rgba(255,255,255,0.05)]"
    >
      <div className="rounded-xl border border-[rgba(238,240,245,0.08)] bg-[#11141c] p-5">
        {/* Dossier header */}
        <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[rgba(238,240,245,0.08)] pb-4">
          <div>
            <div className="flex items-center gap-2">
              <span
                aria-hidden="true"
                className="h-2 w-2 rounded-full bg-[#f97316]"
              />
              <span className="font-mono text-xs tabular-nums text-[#a3a9b8]">
                TT-TRACE-2048
              </span>
            </div>
            <p className="mt-2 text-base font-medium text-[#eef0f5]">
              Rohan Kulkarni
            </p>
            <p className="text-xs text-[#7a8296]">
              B.Tech Computer Science · Batch 2026
            </p>
          </div>

          <div className="text-right">
            <span className="inline-flex items-center gap-1.5 rounded-md border border-[rgba(238,240,245,0.08)] bg-[#1a1e28] px-2.5 py-1 font-mono text-xs tabular-nums text-[#eef0f5]">
              3 / 3 checks linked
            </span>
            <p className="mt-1.5 text-xs text-[#7a8296]">
              Illustrative dossier
            </p>
          </div>
        </div>

        {/* Linked evidence rows */}
        <div className="mt-4 divide-y divide-[rgba(238,240,245,0.06)]">
          {TRACE_ARTIFACTS.map((item) => (
            <div
              key={item.id}
              className="flex items-center justify-between gap-4 py-3 first:pt-1 last:pb-1"
            >
              <div className="flex min-w-0 items-start gap-3">
                <span className="mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center text-[#7a8296]">
                  {item.icon === "repo" && <GitBranchIcon />}
                  {item.icon === "terminal" && <TerminalIcon />}
                  {item.icon === "check" && <CheckIcon />}
                </span>
                <div className="min-w-0">
                  <p className="truncate text-sm font-medium text-[#eef0f5]">
                    {item.label}
                  </p>
                  <p className="truncate text-xs text-[#7a8296]">
                    {item.detail}
                  </p>
                </div>
              </div>

              <div className="shrink-0 text-right">
                <span className="font-mono text-xs tabular-nums text-[#4cc38a]">
                  {item.status}
                </span>
                <p className="font-mono text-[11px] tabular-nums text-[#7a8296]">
                  {item.id}
                </p>
              </div>
            </div>
          ))}
        </div>

        {/* Human approval gate */}
        <div className="mt-4 flex items-center justify-between gap-4 rounded-lg border border-[rgba(249,115,22,0.28)] bg-[#1a1e28] px-4 py-3">
          <div className="flex items-center gap-3">
            <span className="flex h-4 w-4 shrink-0 items-center justify-center text-[#fb923c]">
              <ShieldCheckIcon />
            </span>
            <div>
              <p className="text-sm font-medium text-[#eef0f5]">
                Placement officer sign-off
              </p>
              <p className="text-xs text-[#a3a9b8]">
                Advisory match ready; human approval required
              </p>
            </div>
          </div>
          <span className="shrink-0 font-mono text-xs tabular-nums text-[#fb923c]">
            Pending review
          </span>
        </div>
      </div>
    </div>
  );
}
