export function SiteFooter() {
  return (
    <footer className="border-t border-[rgba(238,240,245,0.08)] bg-[#0b0d14] py-10">
      <div className="mx-auto flex max-w-6xl flex-col gap-3 px-6 sm:flex-row sm:items-center sm:justify-between sm:px-8">
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-sm">
          <span className="font-medium text-[#eef0f5]">TalentTrace</span>
          <span aria-hidden="true" className="text-[#7a8296]">
            ·
          </span>
          <span className="text-[#a3a9b8]">
            From claimed skills to demonstrated capabilities
          </span>
        </div>
        <p className="font-mono text-xs text-[#7a8296]">
          Team Chaos · Quasar 5.0 · PS03
        </p>
      </div>
    </footer>
  );
}
