import Link from "next/link";

const NAV_ITEMS = [
  { href: "#purpose", label: "Purpose" },
  { href: "#users", label: "User Groups" },
  { href: "#workflow", label: "Workflow" },
  { href: "#architecture", label: "Architecture" },
] as const;

export function SiteHeader() {
  return (
    <header className="sticky top-0 z-30 border-b border-slate-800 bg-[#0D1117]/95 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
        <Link
          href="/"
          className="flex items-center gap-3 text-slate-50 focus:outline-none focus-visible:ring-2 focus-visible:ring-orange-500 rounded-md"
        >
          <span
            aria-hidden="true"
            className="flex h-9 w-9 items-center justify-center rounded-lg border border-violet-500/60 bg-[#131B29] text-sm font-bold text-orange-400"
          >
            TT
          </span>
          <span className="flex flex-col">
            <span className="text-base font-semibold tracking-tight text-slate-50">
              TalentTrace
            </span>
            <span className="text-xs text-slate-400">
              Quasar 5.0 · PS03 · Team Chaos
            </span>
          </span>
        </Link>

        <nav aria-label="Primary navigation" className="hidden md:flex items-center gap-6">
          {NAV_ITEMS.map((item) => (
            <a
              key={item.href}
              href={item.href}
              className="text-sm font-medium text-slate-300 transition-colors hover:text-orange-400 focus:outline-none focus-visible:ring-2 focus-visible:ring-orange-500 rounded"
            >
              {item.label}
            </a>
          ))}
        </nav>

        <span className="inline-flex items-center rounded-md border border-slate-700 bg-[#131B29] px-3 py-1.5 text-xs font-medium text-slate-300">
          Repository Initialized
        </span>
      </div>
    </header>
  );
}
