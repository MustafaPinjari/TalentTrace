import { NextRequest, NextResponse } from "next/server";

const DEMO_EMAILS: Record<string, string> = {
  student: "student@quasar.edu",
  tp_officer: "officer@quasar.edu",
  recruiter: "recruiter@quasar.edu",
  university_admin: "admin@quasar.edu",
};

function parseCookieValue(setCookieHeader: string, key: string): string | null {
  const regex = new RegExp(`${key}=([^;]+)`);
  const match = regex.exec(setCookieHeader);
  return match ? match[1] : null;
}

export async function POST(request: NextRequest) {
  if (process.env.TALENTTRACE_DISABLE_DEMO_LOGIN === "true") {
    return NextResponse.json(
      { detail: "Demo login is disabled in this environment." },
      { status: 403 },
    );
  }

  let role = "student";
  try {
    const body = (await request.json()) as { role?: string };
    if (body?.role && body.role in DEMO_EMAILS) {
      role = body.role;
    }
  } catch {
    role = "student";
  }

  const email = DEMO_EMAILS[role] ?? DEMO_EMAILS.student;
  const password = process.env.DEMO_LOGIN_PASSWORD ?? "DemoPassword!2026";
  const coreBase = process.env.CORE_API_PROXY_TARGET ?? "http://127.0.0.1:8000";

  try {
    const csrfRes = await fetch(`${coreBase}/api/v1/accounts/csrf/`, {
      method: "GET",
      cache: "no-store",
    });
    const csrfCookies = csrfRes.headers.getSetCookie?.() ?? [];
    const csrfCookieHeader = csrfCookies.map((c) => c.split(";")[0]).join("; ");
    const csrfToken =
      csrfCookies.map((c) => parseCookieValue(c, "csrftoken")).find(Boolean) ?? "";

    const loginRes = await fetch(`${coreBase}/api/v1/accounts/login/`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(csrfToken ? { "X-CSRFToken": csrfToken } : {}),
        ...(csrfCookieHeader ? { Cookie: csrfCookieHeader } : {}),
        Referer: coreBase,
      },
      body: JSON.stringify({ email, password }),
      cache: "no-store",
    });

    const data = await loginRes.json().catch(() => ({}));
    const response = NextResponse.json(data, { status: loginRes.status });
    const setCookies = loginRes.headers.getSetCookie?.() ?? [];
    for (const rawCookie of setCookies) {
      // Rewrite host-scoped Django cookies cleanly onto the active origin
      const cleanCookie = rawCookie.replace(/;\s*Domain=[^;]+/gi, "");
      response.headers.append("Set-Cookie", cleanCookie);
    }
    return response;
  } catch {
    return NextResponse.json(
      { detail: "Core API is unreachable on http://127.0.0.1:8000." },
      { status: 502 },
    );
  }
}
