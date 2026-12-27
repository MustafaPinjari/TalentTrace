"use client";

import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { BrandMark } from "@/components/ui/BrandMark";
import type { ServiceHealthStatus } from "@/types/api";

type FooterLink = {
  label: string;
  href: string;
};

type FooterColumn = {
  heading: string;
  accentColor: string;
  links: FooterLink[];
};

const FOOTER_COLUMNS: FooterColumn[] = [
  {
    heading: "PRODUCT",
    accentColor: "bg-[#ff5734]",
    links: [
      { label: "Platform Overview", href: "/#top" },
      { label: "Verification Flow", href: "/#workflow" },
      { label: "Evidence Management", href: "/#architecture" },
      { label: "Placement Intelligence", href: "/#signin" },
    ],
  },
  {
    heading: "STAKEHOLDERS",
    accentColor: "bg-[#be94f5]",
    links: [
      { label: "Students", href: "/#stakeholders" },
      { label: "TPO / Institutions", href: "/#stakeholders" },
      { label: "Recruiters", href: "/#stakeholders" },
      { label: "Administrators", href: "/#stakeholders" },
    ],
  },
  {
    heading: "TRUST & SECURITY",
    accentColor: "bg-[#fccc42]",
    links: [
      { label: "Multi-Tenant Architecture", href: "/#architecture" },
      { label: "Evidence Verification", href: "/#workflow" },
      { label: "Data Privacy", href: "/#architecture" },
      { label: "Security", href: "/#signin" },
    ],
  },
  {
    heading: "RESOURCES",
    accentColor: "bg-[#151313]",
    links: [
      { label: "Documentation", href: "/#architecture" },
      { label: "Help & Support", href: "/login" },
      { label: "Contact", href: "/#signin" },
    ],
  },
];

export function BrandFooter({
  systemStatus = "checking",
}: {
  systemStatus?: ServiceHealthStatus;
}) {
  const statusDot =
    systemStatus === "online"
      ? "bg-[#127a4d]"
      : systemStatus === "degraded"
        ? "bg-[#fccc42]"
        : systemStatus === "offline"
          ? "bg-[#ff5734]"
          : "bg-[#6e6a68]";

  const statusText =
    systemStatus === "online"
      ? "CORE API · ONLINE"
      : systemStatus === "degraded"
        ? "CORE API · DEGRADED"
        : systemStatus === "offline"
          ? "CORE API · OFFLINE"
          : "CORE API · CHECKING";

  return (
    <footer
      aria-label="TalentTrace editorial site footer"
      className="w-full overflow-x-clip border-t border-[#d8d4ca] bg-[#f7f7f5] text-[#151313]"
    >
      <div className="mx-auto max-w-7xl px-5 pt-14 pb-8 sm:px-8 sm:pt-16 sm:pb-10">
        {/* SECTION A — CONTACT CTA */}
        <section
          aria-labelledby="footer-cta-heading"
          className="flex flex-col gap-7 border-b border-[#d8d4ca] pb-12 sm:pb-14 lg:flex-row lg:items-end lg:justify-between"
        >
          <div className="max-w-2xl">
            <p className="inline-flex items-center gap-2 text-xs font-bold tracking-[0.2em] text-[#5a3494] uppercase">
              <span className="inline-block h-2 w-2 rounded-full bg-[#be94f5]" aria-hidden="true" />
              LET&apos;S BUILD TRUST IN TALENT
            </p>
            <h2
              id="footer-cta-heading"
              className="mt-3 text-3xl font-bold tracking-[-0.03em] text-[#151313] sm:text-4xl lg:text-[2.75rem] lg:leading-[1.1]"
            >
              Talent deserves to be{" "}
              <span className="text-[#ff5734]">verified.</span>
            </h2>
            <p className="mt-3 max-w-xl text-base leading-relaxed text-[#4a4746] sm:text-[17px]">
              Connect with TalentTrace to transform skills, evidence, and placement workflows.
            </p>
          </div>

          <div className="shrink-0">
            <Link
              href="/login"
              className="group inline-flex h-12 items-center justify-center gap-2 rounded-full border-[1.5px] border-[#151313] bg-[#ff5734] px-7 text-[15px] font-bold text-white shadow-[0_4px_0_#151313] transition-all duration-150 hover:-translate-y-0.5 hover:bg-[#e84826] hover:shadow-[0_5px_0_#151313] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#ff5734] focus-visible:ring-offset-2 focus-visible:ring-offset-[#f7f7f5] active:translate-y-[2px] active:shadow-[0_2px_0_#151313]"
            >
              <span>Enter Workspace</span>
              <ArrowUpRight
                className="h-4 w-4 transition-transform duration-150 group-hover:translate-x-0.5 group-hover:-translate-y-0.5"
                aria-hidden="true"
              />
            </Link>
          </div>
        </section>

        {/* SECTION B — MAIN FOOTER CONTENT */}
        <section
          aria-label="Footer brand and navigation"
          className="grid grid-cols-1 gap-x-8 gap-y-10 py-12 sm:grid-cols-2 sm:py-14 lg:grid-cols-[1.35fr_repeat(4,minmax(0,1fr))] lg:gap-x-6 xl:gap-x-9"
        >
          {/* COLUMN 1 — BRAND */}
          <div className="sm:col-span-2 lg:col-span-1">
            <Link
              href="/#top"
              aria-label="TalentTrace Home"
              className="inline-flex items-center rounded-xl focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#ff5734] focus-visible:ring-offset-2 focus-visible:ring-offset-[#f7f7f5]"
            >
              <BrandMark size={64} showWordmark />
            </Link>
            <p className="mt-4 text-xs font-bold tracking-[0.18em] text-[#5a3494] uppercase">
              SKILLS • EVIDENCE • OPPORTUNITIES
            </p>
            <p className="mt-3 max-w-sm text-[15px] leading-relaxed text-[#4a4746]">
              An evidence-backed platform connecting verified student capabilities with meaningful opportunities.
            </p>
          </div>

          {/* COLUMNS 2-5 — NAVIGATION */}
          {FOOTER_COLUMNS.map((col) => (
            <nav key={col.heading} aria-label={col.heading} className="min-w-0">
              <h3 className="flex items-center gap-2 whitespace-nowrap text-xs font-bold tracking-[0.16em] text-[#151313] uppercase">
                <span className={`inline-block h-1.5 w-1.5 rounded-full ${col.accentColor}`} aria-hidden="true" />
                <span>{col.heading}</span>
              </h3>
              <ul className="mt-4 space-y-2.5">
                {col.links.map((item) => (
                  <li key={item.label}>
                    <Link
                      href={item.href}
                      className="inline-flex items-center text-[14.5px] xl:text-[15px] xl:whitespace-nowrap font-medium text-[#4a4746] transition-colors duration-150 hover:text-[#ff5734] focus-visible:outline-none focus-visible:underline focus-visible:decoration-[#ff5734] focus-visible:decoration-2"
                    >
                      {item.label}
                    </Link>
                  </li>
                ))}
              </ul>
            </nav>
          ))}
        </section>

        {/* SECTION C — LEGAL BAR */}
        <section
          aria-label="Legal and system information"
          className="flex flex-col gap-4 border-t border-[#d8d4ca] py-6 text-sm text-[#4a4746] sm:flex-row sm:items-center sm:justify-between"
        >
          <p className="font-medium text-[#4a4746]">
            © 2026 TalentTrace. All rights reserved.
          </p>

          <div className="flex flex-wrap items-center gap-x-6 gap-y-2">
            <Link
              href="/#architecture"
              className="font-medium text-[#4a4746] transition-colors hover:text-[#151313] focus-visible:outline-none focus-visible:underline"
            >
              Privacy Policy
            </Link>
            <Link
              href="/#architecture"
              className="font-medium text-[#4a4746] transition-colors hover:text-[#151313] focus-visible:outline-none focus-visible:underline"
            >
              Terms of Service
            </Link>
            <span className="inline-flex items-center gap-2 font-medium text-[#151313]">
              <span className={`inline-block h-2 w-2 rounded-full ${statusDot}`} aria-hidden="true" />
              <span>System Status: {statusText}</span>
            </span>
          </div>
        </section>

        {/* SECTION D — OVERSIZED BRAND WORDMARK */}
        <section aria-hidden="true" className="pt-6 pb-2 sm:pt-8 sm:pb-4">
          <div className="mb-6 flex h-[3px] w-full overflow-hidden rounded-full bg-[#e4e0d5] sm:mb-8">
            <span className="h-full w-[42%] bg-[#be94f5]" />
            <span className="h-full w-[38%] bg-[#ff5734]" />
            <span className="h-full w-[20%] bg-[#fccc42]" />
          </div>

          <div className="w-full overflow-hidden pb-3 sm:pb-4">
            <p className="select-none text-center font-bold leading-[0.9] tracking-[-0.045em] text-[clamp(2.85rem,12.8vw,10.25rem)]">
              <span className="text-[#151313]">Talent</span>
              <span className="relative inline-block text-[#ff5734]">
                Trace
                <span className="absolute right-0 -bottom-2.5 left-0 h-[4px] rounded-full bg-[#be94f5] sm:-bottom-3 sm:h-[6px]" />
              </span>
            </p>
          </div>
        </section>
      </div>
    </footer>
  );
}
