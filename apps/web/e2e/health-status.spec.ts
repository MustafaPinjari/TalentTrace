import { expect, test } from "@playwright/test";

const PASSWORD = "DemoPassword!2026";

test.describe("Canonical Core API Health & Auth Error Classification", () => {
  test("uses canonical /api/v1/health/ without 404s and stays ONLINE even when /accounts/me/ returns 403", async ({
    page,
  }) => {
    const failedHealth404s: string[] = [];
    const seenHealthRequests: string[] = [];
    let meStatus: number | null = null;

    page.on("response", (resp) => {
      const url = resp.url();
      if (url.includes("/health")) {
        seenHealthRequests.push(`${resp.status()} ${url}`);
        if (resp.status() === 404) {
          failedHealth404s.push(url);
        }
      }
      if (url.includes("/api/v1/accounts/me/")) {
        meStatus = resp.status();
      }
    });

    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/");

    // Unauthenticated /accounts/me/ returns 403, yet Core API health must resolve ONLINE via /api/v1/health/
    await expect(page.getByTestId("health-badge-core")).toContainText("CORE API · ONLINE", {
      timeout: 10_000,
    });
    await expect(page.locator("footer")).toContainText("CORE API · ONLINE");

    expect(failedHealth404s).toEqual([]);
    expect(seenHealthRequests.some((entry) => entry.includes("200") && entry.includes("/api/v1/health/"))).toBe(true);
    expect([401, 403]).toContain(meStatus);

    // /login displays NOT AUTHENTICATED independently from ONLINE services
    await page.goto("/login");
    await expect(page.getByTestId("auth-state-badge")).toContainText("NOT AUTHENTICATED");
    await expect(page.getByTestId("health-badge-core")).toContainText("CORE API · ONLINE");
    await expect(page.getByTestId("health-badge-agent")).toContainText("AGENT API · ONLINE");
    await expect(page.getByTestId("health-badge-runner")).toContainText("RUNNER · ONLINE");
  });

  test("classifies invalid credentials (401), access denied (403), expired session (401), and timeout (DEGRADED) without false OFFLINE", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/login");
    await expect(page.getByTestId("health-badge-core")).toContainText("CORE API · ONLINE");

    // 1. Invalid credentials -> AUTHENTICATION FAILED, Core API still ONLINE
    await page.getByLabel("Institutional email", { exact: true }).fill("student@quasar.edu");
    await page.getByLabel("Password", { exact: true }).fill("InvalidPass!999");
    await page.getByRole("button", { name: /^Sign in$/i }).click();
    await expect(page.getByTestId("auth-state-badge")).toContainText("AUTHENTICATION FAILED");
    await expect(page.getByText(/AUTHENTICATION FAILED ·/i)).toBeVisible();
    await expect(page.getByTestId("health-badge-core")).toContainText("CORE API · ONLINE");

    // 2. Intercept /accounts/me/ with 401 -> Core API remains ONLINE!
    await page.route("**/api/v1/accounts/me/", (route) =>
      route.fulfill({
        status: 401,
        contentType: "application/json",
        body: JSON.stringify({ detail: "Session expired." }),
      }),
    );
    await page.goto("/login");
    await expect(page.getByTestId("health-badge-core")).toContainText("CORE API · ONLINE");
    await page.unroute("**/api/v1/accounts/me/");

    // 3. Valid login -> 403 Access Denied on protected call -> Core API remains ONLINE!
    await page.getByLabel("Institutional email", { exact: true }).fill("student@quasar.edu");
    await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
    await page.getByRole("button", { name: /^Sign in$/i }).click();
    await expect(page.getByText(/STUDENT WORKSPACE/i)).toBeVisible({ timeout: 15_000 });

    await page.route("**/api/v1/tenants/institutions/**/competencies/skill-gap/", (route) =>
      route.fulfill({
        status: 403,
        contentType: "application/json",
        body: JSON.stringify({ detail: "Forbidden by policy" }),
      }),
    );
    await page.getByRole("button", { name: "Skill Gap & Learning" }).click();
    await page.getByRole("button", { name: "Analyze Gaps" }).click();
    await expect(page.getByText(/Forbidden by policy/i)).toBeVisible({ timeout: 8_000 });
    await page.unroute("**/api/v1/tenants/institutions/**/competencies/skill-gap/");

    // 4. Logout cleanly -> /login?reason=session_expired -> shows SESSION EXPIRED while Core API stays ONLINE
    await page.getByRole("button", { name: "Sign out" }).click();
    await expect(page.getByTestId("health-badge-core")).toContainText("CORE API · ONLINE", {
      timeout: 10_000,
    });
    await page.goto("/login?reason=session_expired");
    await expect(page.getByTestId("auth-state-badge")).toContainText("SESSION EXPIRED");
    await expect(page.getByText(/SESSION EXPIRED/i).first()).toBeVisible();
    await expect(page.getByTestId("health-badge-core")).toContainText("CORE API · ONLINE");

    // 5. Simulate health endpoint timeout (>4000ms) -> status transitions to DEGRADED (not false static ONLINE)
    await page.route("**/api/v1/health/", async (route) => {
      await new Promise((resolve) => setTimeout(resolve, 4_600));
      await route.abort("timedout");
    });
    await page.goto("/login");
    await expect(page.getByTestId("health-badge-core")).toContainText("CORE API · DEGRADED", {
      timeout: 10_000,
    });
    await page.unroute("**/api/v1/health/");
  });

  test("complete 4-role login/logout flow preserves CORE API · ONLINE across Student, TPO, Recruiter, and Admin", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    for (const roleCase of [
      { email: "student@quasar.edu", heading: /STUDENT WORKSPACE/i },
      { email: "officer@quasar.edu", heading: /TRAINING & PLACEMENT OFFICER WORKSPACE/i },
      { email: "recruiter@quasar.edu", heading: /CONSENT-SCOPED RECRUITER WORKSPACE/i },
      { email: "admin@quasar.edu", heading: /UNIVERSITY GOVERNANCE & RBAC/i },
    ]) {
      await page.goto("/login");
      await expect(page.getByTestId("health-badge-core")).toContainText("CORE API · ONLINE");
      await page.getByLabel("Institutional email", { exact: true }).fill(roleCase.email);
      await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
      await page.getByRole("button", { name: /^Sign in$/i }).click();
      await expect(page.getByText(roleCase.heading)).toBeVisible({ timeout: 15_000 });
      await page.getByRole("button", { name: "Sign out" }).click();
      await expect(page.getByTestId("health-badge-core")).toContainText("CORE API · ONLINE", {
        timeout: 10_000,
      });
    }
  });
});
