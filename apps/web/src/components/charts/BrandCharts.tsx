"use client";

export interface ChartDatum {
  label: string;
  value: number;
  hint?: string;
  color?: "ink" | "coral" | "lavender" | "yellow" | "green";
}

const BAR_COLORS: Record<NonNullable<ChartDatum["color"]>, string> = {
  ink: "#151313",
  coral: "#ff5734",
  lavender: "#be94f5",
  yellow: "#fccc42",
  green: "#22a866",
};

export function ReadinessGauge({
  score,
  label,
  sublabel,
}: {
  score: number;
  label: string;
  sublabel?: string;
}) {
  const clamped = Math.max(0, Math.min(100, Math.round(score)));
  const radius = 42;
  const circumference = 2 * Math.PI * radius;
  const dashOffset = circumference * (1 - clamped / 100);
  const strokeColor = clamped >= 70 ? "#ff5734" : clamped >= 40 ? "#be94f5" : "#fccc42";

  return (
    <div className="flex items-center gap-4">
      <div className="relative flex h-24 w-24 shrink-0 items-center justify-center">
        <svg viewBox="0 0 100 100" className="h-24 w-24 -rotate-90" aria-hidden="true">
          <circle
            cx="50"
            cy="50"
            r={radius}
            fill="none"
            stroke="#ece9e2"
            strokeWidth="10"
          />
          <circle
            cx="50"
            cy="50"
            r={radius}
            fill="none"
            stroke={strokeColor}
            strokeWidth="10"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={dashOffset}
          />
        </svg>
        <span className="tt-tabular absolute text-lg font-bold text-[#151313]">
          {clamped}%
        </span>
      </div>
      <div className="min-w-0">
        <p className="text-sm font-semibold text-[#151313]">{label}</p>
        {sublabel ? <p className="mt-1 text-xs text-[#6e6a68]">{sublabel}</p> : null}
      </div>
    </div>
  );
}

export function HorizontalBarChart({
  data,
  emptyLabel = "No live metrics available yet.",
  maxOverride,
  unit = "",
}: {
  data: ChartDatum[];
  emptyLabel?: string;
  maxOverride?: number;
  unit?: string;
}) {
  if (!data.length) {
    return (
      <div className="rounded-lg border border-dashed border-[#e2dfd7] bg-[#f7f7f5] px-4 py-6 text-center text-xs text-[#6e6a68]">
        {emptyLabel}
      </div>
    );
  }

  const maxValue = maxOverride ?? Math.max(1, ...data.map((d) => d.value));

  return (
    <div className="space-y-3">
      {data.map((item) => {
        const pct = Math.max(4, Math.min(100, Math.round((item.value / maxValue) * 100)));
        const fill = BAR_COLORS[item.color ?? "coral"];
        return (
          <div key={item.label} className="space-y-1">
            <div className="flex items-center justify-between gap-2 text-xs">
              <span className="truncate font-medium text-[#151313]">{item.label}</span>
              <span className="tt-tabular shrink-0 font-mono text-[#4a4746]">
                {item.value}
                {unit}
                {item.hint ? ` · ${item.hint}` : ""}
              </span>
            </div>
            <div className="h-2.5 w-full overflow-hidden rounded-full bg-[#efeee9] border border-[#e2dfd7]">
              <div
                className="h-full rounded-full transition-all duration-300"
                style={{ width: `${pct}%`, backgroundColor: fill }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}

export function StatProgressBar({
  value,
  max = 100,
  tone = "coral",
}: {
  value: number;
  max?: number;
  tone?: "coral" | "lavender" | "yellow" | "green";
}) {
  const safeMax = max <= 0 ? 100 : max;
  const pct = Math.max(0, Math.min(100, Math.round((value / safeMax) * 100)));
  const fill = BAR_COLORS[tone];
  return (
    <div className="h-2 w-full overflow-hidden rounded-full bg-[#efeee9]">
      <div
        className="h-full rounded-full transition-all duration-300"
        style={{ width: `${pct}%`, backgroundColor: fill }}
      />
    </div>
  );
}
