"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import {
  Award,
  BarChart3,
  Bell,
  Briefcase,
  Building2,
  CalendarClock,
  CheckSquare,
  ClipboardCheck,
  Compass,
  FileSearch,
  FolderKanban,
  IdCard,
  KeyRound,
  LayoutDashboard,
  LogOut,
  Menu,
  PanelLeftClose,
  PanelLeftOpen,
  Scale,
  Settings,
  ShieldAlert,
  UserCheck,
  Users,
  X,
} from "lucide-react";

import { BrandMark } from "@/components/ui/BrandMark";
import { Badge, Button, Drawer, InlineAlert, Input, Select } from "@/components/ui/Primitives";
import {
  getDashboardPath,
  ROLE_LABELS,
  ROLE_SIDEBAR_ITEMS,
  ROUTE_TO_ROLE,
  type DashboardRouteSlug,
} from "@/config/navigation";
import { ApiClientError, setActiveSessionHint } from "@/lib/api-client";
import { authService } from "@/services/talenttrace";
import type { MembershipSummary, UserProfile } from "@/types/domain";

const STORAGE_KEY = "talenttrace.activeInstitutionId";

const NAV_ICONS: Record<string, React.ComponentType<{ className?: string }>> = {
  overview: LayoutDashboard,
  profile: UserCheck,
  digital_id: IdCard,
  evidence: FolderKanban,
  competencies: Award,
  learning: Compass,
  assessments: ClipboardCheck,
  opportunities: Briefcase,
  notifications: Bell,
  settings: Settings,
  students: Users,
  evidence_review: CheckSquare,
  competency_review: BarChart3,
  drives: Briefcase,
  shortlisting: CheckSquare,
  interviews: CalendarClock,
  reports: BarChart3,
  jobs: Briefcase,
  candidates: Users,
  shortlist: CheckSquare,
  offers: Award,
  institution: Building2,
  memberships: Users,
  rbac: KeyRound,
  governance: Scale,
  audit: FileSearch,
  compliance: ShieldAlert,
};

const STUDENT_BOTTOM_LABELS: Record<string, string> = {
  overview: "Overview",
  digital_id: "ID Card",
  evidence: "Evidence",
  competencies: "Skills",
  opportunities: "Drives",
};

const STUDENT_BOTTOM_KEYS = Object.keys(STUDENT_BOTTOM_LABELS);

export interface DashboardRenderContext {
  user: UserProfile;
  membership: MembershipSummary;
  activeTab: string;
  setActiveTab: (key: string) => void;
}

export function DashboardShell({
  expectedRoute,
  initialTab = "overview",
  renderContent,
}: {
  expectedRoute: DashboardRouteSlug;
  initialTab?: string;
  renderContent: (ctx: DashboardRenderContext) => React.ReactNode;
}) {
  const router = useRouter();
  const searchParams = useSearchParams();
  const requestedInst = searchParams.get("institution");
  const requestedTab = searchParams.get("tab");

  const [user, setUser] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState(requestedTab || initialTab);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [inviteOpen, setInviteOpen] = useState(false);
  const [inviteTokenInput, setInviteTokenInput] = useState("");
  const [inviteMsg, setInviteMsg] = useState<string | null>(null);
  const [inviteErr, setInviteErr] = useState<string | null>(null);
  const [acceptingInvite, setAcceptingInvite] = useState(false);

  const loadSession = useCallback(async () => {
    setLoading(true);
    try {
      const profile = await authService.me();
      setUser(profile);
    } catch (err) {
      setActiveSessionHint(false);
      if (err instanceof ApiClientError && err.category === "session_expired") {
        router.replace("/login?reason=session_expired");
      } else {
        router.replace("/login");
      }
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
      <div className="flex min-h-screen flex-col items-center justify-center gap-3 bg-[#f7f7f5] text-sm text-[#4a4746]">
        <BrandMark size={36} />
        <p className="font-medium">Verifying session and tenant membership...</p>
      </div>
    );
  }

  if (!user) {
    return null;
  }

  const storedInst =
    typeof window !== "undefined" ? window.sessionStorage.getItem(STORAGE_KEY) : null;
  const expectedRole = ROUTE_TO_ROLE[expectedRoute];

  const activeMembership =
    user.memberships.find((m) => m.institution_id === requestedInst) ??
    user.memberships.find((m) => m.institution_id === storedInst) ??
    user.memberships.find((m) => m.role === expectedRole) ??
    user.memberships[0] ??
    null;

  if (!activeMembership) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#f7f7f5] p-6 text-[#151313]">
        <div className="max-w-md rounded-2xl border-2 border-[#151313] bg-white p-6 shadow-[0_4px_0_#151313]">
          <h1 className="text-lg font-bold">No active institution membership</h1>
          <p className="mt-2 text-sm text-[#4a4746]">
            Signed in as {user.email}, but your account holds no active institution
            membership. Contact your university administrator or redeem an invite token below.
          </p>
          <form
            className="mt-4 space-y-2.5"
            onSubmit={async (e) => {
              e.preventDefault();
              if (!inviteTokenInput.trim() || acceptingInvite) return;
              setAcceptingInvite(true);
              setInviteErr(null);
              try {
                await authService.acceptInvitation(inviteTokenInput.trim());
                setInviteTokenInput("");
                await loadSession();
              } catch (err) {
                setInviteErr(err instanceof ApiClientError ? err.message : "Failed to accept invitation.");
              } finally {
                setAcceptingInvite(false);
              }
            }}
          >
            <Input
              value={inviteTokenInput}
              onChange={(e) => setInviteTokenInput(e.target.value)}
              placeholder="Paste institutional invite token..."
              aria-label="Invitation token"
            />
            {inviteErr ? <InlineAlert tone="error" message={inviteErr} /> : null}
            <div className="flex flex-wrap gap-2">
              <Button type="submit" variant="primary" disabled={acceptingInvite}>
                {acceptingInvite ? "Activating..." : "Redeem Invite Token"}
              </Button>
              <Button
                variant="secondary"
                onClick={async () => {
                  setActiveSessionHint(false);
                  await authService.logout();
                  router.replace("/");
                }}
              >
                Sign out
              </Button>
            </div>
          </form>
        </div>
      </div>
    );
  }

  if (activeMembership.role !== expectedRole) {
    const targetPath = getDashboardPath(activeMembership.role, activeMembership.institution_id);
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#f7f7f5] p-6 text-[#151313]">
        <div className="max-w-lg rounded-2xl border-2 border-[#151313] bg-white p-6 shadow-[0_4px_0_#151313]">
          <Badge tone="danger">403 · WORKSPACE ROLE MISMATCH</Badge>
          <h1 className="mt-3 text-xl font-bold text-[#151313]">
            This workspace belongs to {ROLE_LABELS[expectedRole]} accounts
          </h1>
          <p className="mt-2 text-sm leading-relaxed text-[#4a4746]">
            Your verified active membership at{" "}
            <strong className="text-[#151313]">{activeMembership.institution_name}</strong>{" "}
            holds the <strong className="text-[#ff5734]">{ROLE_LABELS[activeMembership.role]}</strong>{" "}
            role. Access is also enforced server-side across every API endpoint.
          </p>
          <div className="mt-5 flex flex-wrap gap-3">
            <Button variant="primary" onClick={() => router.replace(targetPath)}>
              Open {ROLE_LABELS[activeMembership.role]} Workspace
            </Button>
            <Button
              variant="secondary"
              onClick={async () => {
                await authService.logout();
                router.replace("/");
              }}
            >
              Sign out
            </Button>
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

  const studentBottomItems =
    activeMembership.role === "student"
      ? navItems.filter((i) => STUDENT_BOTTOM_KEYS.includes(i.key))
      : [];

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
    setActiveSessionHint(false);
    await authService.logout();
    router.replace("/");
  }

  const activeNavMeta = navItems.find((n) => n.key === activeTab) ?? navItems[0];

  const renderSidebarContent = (collapsed: boolean) => (
    <div className="flex h-full flex-col">
      <div className="flex h-16 items-center justify-between border-b border-[#e2dfd7] px-4">
        <div className="flex min-w-0 items-center gap-2.5">
          {collapsed ? (
            <BrandMark size={32} />
          ) : (
            <BrandMark size={38} showWordmark />
          )}
        </div>
        <button
          type="button"
          onClick={() => setSidebarCollapsed((c) => !c)}
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          className="hidden h-7 w-7 items-center justify-center rounded-lg border border-[#e2dfd7] text-[#4a4746] hover:border-[#151313] hover:text-[#151313] md:inline-flex cursor-pointer"
        >
          {collapsed ? <PanelLeftOpen className="h-3.5 w-3.5" /> : <PanelLeftClose className="h-3.5 w-3.5" />}
        </button>
      </div>

      {!collapsed ? (
        <div className="border-b border-[#e2dfd7] bg-[#f7f7f5] px-4 py-3.5">
          <p className="text-[11px] font-medium text-[#6e6a68]">Active Institution</p>
          {user.memberships.length > 1 ? (
            <Select
              aria-label="Select active institution"
              value={activeMembership.institution_id}
              onChange={(e) => handleInstitutionChange(e.target.value)}
              className="mt-1.5 h-9 text-xs"
            >
              {user.memberships.map((m) => (
                <option key={m.id} value={m.institution_id}>
                  {m.institution_name} ({ROLE_LABELS[m.role]})
                </option>
              ))}
            </Select>
          ) : (
            <p className="mt-1 truncate text-sm font-semibold text-[#151313]">
              {activeMembership.institution_name}
            </p>
          )}
          <div className="mt-2">
            <Badge tone="lavender">{ROLE_LABELS[activeMembership.role]}</Badge>
          </div>
        </div>
      ) : null}

      <nav
        aria-label={`${ROLE_LABELS[activeMembership.role]} navigation`}
        className="flex-1 space-y-1 overflow-y-auto p-3"
      >
        {navItems.map((item) => {
          const Icon = NAV_ICONS[item.key] ?? LayoutDashboard;
          const isActive = activeTab === item.key;
          return (
            <button
              key={item.key}
              type="button"
              title={collapsed ? item.label : undefined}
              onClick={() => {
                setActiveTab(item.key);
                setMobileMenuOpen(false);
              }}
              className={`flex h-11 w-full items-center justify-between rounded-xl px-3.5 text-left text-[15px] transition-all cursor-pointer ${
                isActive
                  ? "border-[1.5px] border-[#151313] bg-[#f2eafe] font-bold text-[#151313] shadow-[0_3px_0_#151313]"
                  : "border border-transparent font-medium text-[#4a4746] hover:bg-[#efeee9] hover:text-[#151313]"
              }`}
            >
              <span className="flex min-w-0 items-center gap-2.5">
                <Icon
                  className={`h-4 w-4 shrink-0 ${
                    isActive ? "text-[#ff5734]" : "text-[#6e6a68]"
                  }`}
                />
                {!collapsed ? <span className="truncate">{item.label}</span> : null}
              </span>
              {!collapsed && item.status !== "LIVE" ? (
                <span className="ml-2 shrink-0 rounded border border-[#d6d3cb] bg-white px-1.5 py-0.5 font-mono text-[9px] text-[#6e6a68]">
                  {item.status === "DOCUMENTED_NOT_IMPLEMENTED" ? "SPEC" : "PLAN"}
                </span>
              ) : null}
            </button>
          );
        })}
      </nav>

      <div className="border-t border-[#e2dfd7] bg-[#f7f7f5] p-3.5">
        {!collapsed ? (
          <div className="mb-3">
            <p className="truncate text-xs font-semibold text-[#151313]">
              {user.full_name || user.email}
            </p>
            <p className="truncate font-mono text-[11px] text-[#6e6a68]">{user.email}</p>
          </div>
        ) : null}
        {!collapsed ? (
          <Button
            variant="ghost"
            size="sm"
            onClick={() => {
              setInviteMsg(null);
              setInviteErr(null);
              setInviteOpen(true);
            }}
            className="mb-2 w-full justify-start text-xs"
          >
            Redeem Invite Token
          </Button>
        ) : null}
        <Button
          variant="secondary"
          size="sm"
          onClick={() => void handleSignOut()}
          className="w-full"
          aria-label="Sign out"
        >
          <LogOut className="h-3.5 w-3.5" />
          {!collapsed ? <span>Sign out</span> : null}
        </Button>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-[#f7f7f5] text-[#151313]">
      <aside
        className={`hidden shrink-0 border-r border-[#d8d4ca] bg-white shadow-[4px_0_20px_rgba(21,19,19,0.04)] transition-all duration-200 md:block ${
          sidebarCollapsed ? "w-20" : "w-72"
        }`}
      >
        {renderSidebarContent(sidebarCollapsed)}
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        {/* Desktop & Tablet context header bar */}
        <header className="sticky top-0 z-20 flex h-18 items-center justify-between gap-4 border-b border-[#d8d4ca] bg-[#f7f7f5]/95 px-5 backdrop-blur-sm sm:px-10">
          <div className="flex min-w-0 items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileMenuOpen((v) => !v)}
              aria-label={mobileMenuOpen ? "Close menu" : "Menu"}
              className="inline-flex h-9 items-center gap-1.5 rounded-xl border border-[#d6d3cb] bg-white px-3 text-xs font-medium text-[#151313] md:hidden"
            >
              {mobileMenuOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
              <span>{mobileMenuOpen ? "Close" : "Menu"}</span>
            </button>
            <div className="min-w-0">
              <div className="flex items-center gap-2 text-xs text-[#6e6a68]">
                <span className="truncate font-medium text-[#4a4746]">
                  {ROLE_LABELS[activeMembership.role]}
                </span>
                <span aria-hidden="true">/</span>
                <span className="truncate font-semibold text-[#151313]">
                  {activeNavMeta?.label ?? "Workspace"}
                </span>
              </div>
              <p className="truncate text-xs text-[#6e6a68] sm:hidden">
                {activeMembership.institution_name}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            {user.memberships.length > 1 ? (
              <Select
                aria-label="Switch institution context"
                value={activeMembership.institution_id}
                onChange={(e) => handleInstitutionChange(e.target.value)}
                className="hidden h-9 max-w-[240px] text-xs sm:block"
              >
                {user.memberships.map((m) => (
                  <option key={m.id} value={m.institution_id}>
                    {m.institution_name} · {ROLE_LABELS[m.role]}
                  </option>
                ))}
              </Select>
            ) : (
              <Badge tone="neutral" className="hidden sm:inline-flex">
                {activeMembership.institution_code}
              </Badge>
            )}
              <Badge tone="yellow" className="hidden md:inline-flex">
              {user.full_name || user.email}
            </Badge>
          </div>
        </header>

        {mobileMenuOpen ? (
          <div className="border-b border-[#e2dfd7] bg-white md:hidden">
            {renderSidebarContent(false)}
          </div>
        ) : null}

        <main className={`min-w-0 flex-1 p-5 sm:p-8 lg:p-10 ${studentBottomItems.length ? "pb-24 md:pb-10" : ""}`}>
          <div className="mx-auto max-w-7xl">
            {renderContent({
              user,
              membership: activeMembership,
              activeTab,
              setActiveTab,
            })}
          </div>
        </main>

        {/* Mobile bottom navigation for high-frequency Student workflows */}
        {studentBottomItems.length ? (
          <nav
            aria-label="Mobile quick navigation"
            className="fixed inset-x-0 bottom-0 z-30 flex items-center justify-around border-t border-[#151313] bg-white px-2 py-1.5 md:hidden"
          >
            {studentBottomItems.map((item) => {
              const Icon = NAV_ICONS[item.key] ?? LayoutDashboard;
              const isActive = activeTab === item.key;
              return (
                <button
                  key={item.key}
                  type="button"
                  onClick={() => setActiveTab(item.key)}
                  className={`flex min-w-0 flex-1 flex-col items-center gap-0.5 rounded-lg py-1 text-[10px] font-medium ${
                    isActive ? "bg-[#f2eafe] text-[#151313]" : "text-[#6e6a68]"
                  }`}
                >
                  <Icon className={`h-4 w-4 ${isActive ? "text-[#ff5734]" : "text-[#6e6a68]"}`} />
                  <span className="truncate">{STUDENT_BOTTOM_LABELS[item.key] ?? item.label}</span>
                </button>
              );
            })}
          </nav>
        ) : null}
      </div>
      <Drawer
        open={inviteOpen}
        title="Redeem Institutional Invitation"
        subtitle={`Signed in as ${user.email}`}
        onClose={() => setInviteOpen(false)}
      >
        <form
          className="space-y-4"
          onSubmit={async (e) => {
            e.preventDefault();
            if (!inviteTokenInput.trim() || acceptingInvite) return;
            setAcceptingInvite(true);
            setInviteErr(null);
            setInviteMsg(null);
            try {
              await authService.acceptInvitation(inviteTokenInput.trim());
              setInviteTokenInput("");
              setInviteMsg("Invitation accepted! Reloading active memberships...");
              await loadSession();
            } catch (err) {
              setInviteErr(err instanceof ApiClientError ? err.message : "Could not accept invitation.");
            } finally {
              setAcceptingInvite(false);
            }
          }}
        >
          <p className="text-sm text-[#4a4746]">
            Paste the single-use invitation token issued to <strong>{user.email}</strong> to activate an institutional membership.
          </p>
          <Input
            required
            value={inviteTokenInput}
            onChange={(e) => setInviteTokenInput(e.target.value)}
            placeholder="Paste invitation token..."
            aria-label="Invitation token"
          />
          {inviteErr ? <InlineAlert tone="error" message={inviteErr} /> : null}
          {inviteMsg ? <InlineAlert tone="success" message={inviteMsg} /> : null}
          <Button type="submit" variant="primary" disabled={acceptingInvite}>
            {acceptingInvite ? "Accepting..." : "Accept Invitation"}
          </Button>
        </form>
      </Drawer>
    </div>
  );
}
