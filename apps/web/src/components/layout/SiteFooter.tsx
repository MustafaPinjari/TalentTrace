export function SiteFooter() {
  return (
    <footer className="border-t border-slate-800 bg-[#0D1117] py-10">
      <div className="mx-auto flex max-w-6xl flex-col gap-4 px-6 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="text-sm font-semibold text-slate-100">
            TalentTrace — From Claimed Skills to Demonstrated Capabilities.
          </p>
          <p className="mt-1 text-xs text-slate-400">
            Built by Team Chaos for Quasar 5.0 (Problem Statement PS03).
          </p>
        </div>
        <p className="text-xs text-slate-400">
          Human-approved placement governance · Multi-tenant institutional isolation
        </p>
      </div>
    </footer>
  );
}
