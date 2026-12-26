import Link from "next/link";

const NAV_ITEMS = [
  { href: "#purpose", label: "Purpose" },
  { href: "#users", label: "Stakeholders" },
  { href: "#workflow", label: "Workflow" },
  { href: "#architecture", label: "Architecture" },
] as const;

export function SiteHeader() {
  return (
    <header className="sticky top-0 z-30 border-b border-[rgba(238,240,245,0.08)] bg-[#0b0d14]/95 backdrop-blur-sm">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-6 sm:px-8">
        <Link
          href="/"
          className="flex items-center gap-2.5 rounded-md text-[#eef0f5] transition-colors duration-150 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#f97316]"
        >
          <span
            aria-hidden="true"
            className="flex h-7 w-7 items-center justify-center rounded-md border border-[rgba(238,240,245,0.12)] bg-[#11141c]"
          >
            <span className="h-2 w-2 rounded-full bg-[#f97316]" />
          </span>
          <span className="text-[17px] font-semibold leading-none tracking-[-0.01em] text-[#eef0f5]">
            TalentTrace
          </span>
        </Link>

        <nav
          aria-label="Primary navigation"
          className="hidden items-center gap-6 md:flex"
        >
          {NAV_ITEMS.map((item) => (
            <a
              key={item.href}
              href={item.href}
              className="rounded text-[14px] font-normal text-[#a3a9b8] transition-colors duration-150 hover:text-[#eef0f5] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#f97316]"
            >
              {item.label}
            </a>
          ))}
        </nav>

        <a
          href="#workflow"
          className="inline-flex h-9 items-center justify-center rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#1a1e28] px-4 text-[13px] font-medium text-[#eef0f5] transition-colors duration-150 hover:bg-[#222734] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#f97316]"
        >
          View workflow
        </a>
      </div>
    </header>
  );
}
