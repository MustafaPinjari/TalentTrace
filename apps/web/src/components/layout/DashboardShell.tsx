"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import {
  getDashboardPath,
  ROLE_LABELS,
  ROLE_SIDEBAR_ITEMS,
  ROUTE_TO_ROLE,
  type DashboardRouteSlug,
} from "@/config/navigation";
import { authService } from "@/services/talenttrace";
import type { MembershipSummary, UserProfile } from "@/types/domain";

const STORAGE_KEY = "talenttrace.activeInstitutionId";

export interface DashboardRenderContext {
  user: UserProfile;
  membership: MembershipSummary;
  activeTab: string;
  setActiveTab: (key: string) => void;
}

export function DashboardShell({
  expectedRoute,
  renderContent,
}: {
  expectedRoute: DashboardRouteSlug;
  renderContent: (ctx: DashboardRenderContext) => React.ReactNode;
}) {
  const router = useRouter();
  const searchParams = useSearchParams();
  const requestedInst = searchParams.get("institution");

  const [user, setUser] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState("overview");
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const loadSession = useCallback(async () => {
    setLoading(true);
    try {
      const profile = await authService.me();
      setUser(profile);
    } catch {
      router.replace("/");
    } finally {
      setLoading(false);
    }
  }, [router]);

  useEffect(() => {
    let active = true;
    Promise.resolve().then(() => {
      if (active) {
        void loadSession();
      }
    });
    return () => {
      active = false;
    };
  }, [loadSession]);

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#0b0d14] text-sm text-[#7a8296]">
        Verifying session and tenant membership...
      </div>
    );
  }

  if (!user) {
    return null;
  }

  const storedInst =
    typeof window !== "undefined" ? window.sessionStorage.getItem(STORAGE_KEY) : null;
  const expectedRole = ROUTE_TO_ROLE[expectedRoute];

  // Resolve verified membership strictly from server-returned active memberships.
  const activeMembership =
    user.memberships.find((m) => m.institution_id === requestedInst) ??
    user.memberships.find((m) => m.institution_id === storedInst) ??
    user.memberships.find((m) => m.role === expectedRole) ??
    user.memberships[0] ??
    null;

  if (!activeMembership) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#0b0d14] p-6 text-[#eef0f5]">
        <div className="max-w-md rounded-xl border border-[rgba(238,240,245,0.08)] bg-[#11141c] p-6">
          <h1 className="text-lg font-medium">No active institution membership</h1>
          <p className="mt-2 text-sm text-[#a3a9b8]">
            Signed in as {user.email}, but your account holds no active institution
            membership. Contact your university administrator.
          </p>
          <button
            type="button"
            onClick={async () => {
              await authService.logout();
              router.replace("/");
            }}
            className="mt-4 h-9 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#1a1e28] px-4 text-sm text-[#eef0f5]"
          >
            Sign out
          </button>
        </div>
      </div>
    );
  }

  // Enforce role-route parity: never allow a student UI to render an admin/TPO route.
  if (activeMembership.role !== expectedRole) {
    const targetPath = getDashboardPath(activeMembership.role, activeMembership.institution_id);
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#0b0d14] p-6 text-[#eef0f5]">
        <div className="max-w-lg rounded-xl border border-[rgba(248,113,113,0.28)] bg-[#11141c] p-6">
          <p className="font-mono text-xs text-[#fca5a5]">403 · WORKSPACE ROLE MISMATCH</p>
          <h1 className="mt-2 text-lg font-medium">
            This dashboard belongs to {ROLE_LABELS[expectedRole]} accounts
          </h1>
          <p className="mt-2 text-sm text-[#a3a9b8]">
            Your verified active membership at{" "}
            <strong className="text-[#eef0f5]">{activeMembership.institution_name}</strong>{" "}
            carries the <strong className="text-[#fb923c]">{ROLE_LABELS[activeMembership.role]}</strong>{" "}
            role. Access is also enforced server-side across all API endpoints.
          </p>
          <div className="mt-5 flex flex-wrap gap-3">
            <button
              type="button"
              onClick={() => router.replace(targetPath)}
              className="h-9 rounded-lg bg-[#f97316] px-4 text-sm font-medium text-[#0b0d14]"
            >
              Open {ROLE_LABELS[activeMembership.role]} Workspace
            </button>
            <button
              type="button"
              onClick={async () => {
                await authService.logout();
                router.replace("/");
              }}
              className="h-9 rounded-lg border border-[rgba(238,240,245,0.12)] bg-[#1a1e28] px-4 text-sm text-[#eef0f5]"
            >
              Sign out
            </button>
          </div>
        </div>
      </div>
    );
  }

  const navItems = ROLE_SIDEBAR_ITEMS[activeMembership.role].filter(
    (item) =>
      !item.requiredPermission ||
      activeMembership.permissions.includes(item.requiredPermission),
  );

  function handleInstitutionChange(nextInstitutionId: string) {
    const next = user?.memberships.find((m) => m.institution_id === nextInstitutionId);
    if (!next) return;
    if (typeof window !== "undefined") {
      window.sessionStorage.setItem(STORAGE_KEY, next.institution_id);
    }
    setActiveTab("overview");
    router.push(getDashboardPath(next.role, next.institution_id));
  }

  async function handleSignOut() {
    if (typeof window !== "undefined") {
      window.sessionStorage.removeItem(STORAGE_KEY);
    }
    await authService.logout();
    router.replace("/");
  }

  const sidebarBody = (
    <>
      <div className="flex h-14 items-center gap-2.5 border-b border-[rgba(238,240,245,0.08)] px-5">
        <span className="flex h-6 w-6 items-center justify-center rounded border border-[rgba(238,240,245,0.12)] bg-[#11141c]">
          <span className="h-2 w-2 rounded-full bg-[#f97316]" />
        </span>
        <span className="text-[15px] font-semibold tracking-[-0.01em]">
          TalentTrace
        </span>
      </div>

      <div className="border-b border-[rgba(238,240,245,0.08)] px-4 py-3">
        <p className="text-xs text-[#7a8296]">Active Institution</p>
        {user.memberships.length > 1 ? (
          <select
            aria-label="Select active institution"
            value={activeMembership.institution_id}
            onChange={(e) => handleInstitutionChange(e.target.value)}
            className="mt-1.5 w-full rounded-md border border-[rgba(238,240,245,0.12)] bg-[#11141c] px-2.5 py-1.5 text-xs text-[#eef0f5]"
          >
            {user.memberships.map((m) => (
              <option key={m.id} value={m.institution_id}>
                {m.institution_name} ({ROLE_LABELS[m.role]})
              </option>
            ))}
          </select>
        ) : (
          <p className="mt-1 truncate text-sm font-medium text-[#eef0f5]">
            {activeMembership.institution_name}
          </p>
        )}
        <p className="mt-1 font-mono text-xs text-[#fb923c]">
          {ROLE_LABELS[activeMembership.role]}
        </p>
      </div>

      <nav aria-label={`${ROLE_LABELS[activeMembership.role]} navigation`} className="flex-1 space-y-1 p-3">
        {navItems.map((item) => (
          <button
            key={item.key}
            type="button"
            onClick={() => {
              setActiveTab(item.key);
              setMobileMenuOpen(false);
            }}
            className={`flex h-9 w-full items-center justify-between rounded-lg px-3 text-left text-sm transition-colors duration-150 ${
              activeTab === item.key
                ? "bg-[#1a1e28] font-medium text-[#eef0f5] shadow-[inset_0_1px_0_rgba(255,255,255,0.08)]"
                : "text-[#a3a9b8] hover:bg-[#11141c] hover:text-[#eef0f5]"
            }`}
          >
            <span className="truncate">{item.label}</span>
            {item.status !== "LIVE" ? (
              <span className="ml-2 shrink-0 rounded bg-[#0b0d14] px-1.5 py-0.5 font-mono text-[9px] text-[#7a8296]">
                {item.status === "DOCUMENTED_NOT_IMPLEMENTED" ? "SPEC" : "PLAN"}
              </span>
            ) : null}
          </button>
        ))}
      </nav>

      <div className="border-t border-[rgba(238,240,245,0.08)] p-4">
        <p className="truncate text-xs font-medium text-[#eef0f5]">
          {user.full_name || user.email}
        </p>
        <p className="truncate font-mono text-[11px] text-[#7a8296]">
          {user.email}
        </p>
        <button
          type="button"
          onClick={() => void handleSignOut()}
          className="mt-3 h-8 w-full rounded-md border border-[rgba(238,240,245,0.12)] bg-[#11141c] text-xs font-medium text-[#a3a9b8] transition-colors hover:text-[#eef0f5]"
        >
          Sign out
        </button>
      </div>
    </>
  );

  return (
    <div className="flex min-h-screen bg-[#0b0d14] text-[#eef0f5]">
      <aside className="hidden w-64 shrink-0 flex-col border-r border-[rgba(238,240,245,0.08)] bg-[#07080d] md:flex">
        {sidebarBody}
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-14 items-center justify-between border-b border-[rgba(238,240,245,0.08)] bg-[#0b0d14] px-4 md:hidden">
          <span className="text-sm font-semibold">TalentTrace · {ROLE_LABELS[activeMembership.role]}</span>
          <button
            type="button"
            onClick={() => setMobileMenuOpen((v) => !v)}
            className="h-8 rounded-md border border-[rgba(238,240,245,0.12)] bg-[#11141c] px-3 text-xs text-[#eef0f5]"
          >
            {mobileMenuOpen ? "Close" : "Menu"}
          </button>
        </header>

        {mobileMenuOpen ? (
          <div className="border-b border-[rgba(238,240,245,0.08)] bg-[#07080d] md:hidden">
            {sidebarBody}
          </div>
        ) : null}

        <main className="min-w-0 flex-1 p-5 sm:p-8">
          <div className="mx-auto max-w-6xl">
            {renderContent({
              user,
              membership: activeMembership,
              activeTab,
              setActiveTab,
            })}
          </div>
        </main>
      </div>
    </div>
  );
}
