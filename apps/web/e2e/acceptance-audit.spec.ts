import { expect, test } from "@playwright/test";

const PASSWORD = "DemoPassword!2026";

test.describe("Enterprise Acceptance Audit Flows", () => {
  test("Admin issues institutional invitation and Student redeems invite token via UI", async ({
    page,
  }) => {
    const consoleErrors: string[] = [];
    const pageErrors: string[] = [];
    const serverErrors: string[] = [];
    page.on("console", (msg) => {
      if (msg.type() === "error" && !msg.text().includes("403 (Forbidden)")) {
        consoleErrors.push(msg.text());
      }
    });
    page.on("pageerror", (err) => {
      pageErrors.push(String(err));
    });
    page.on("response", (resp) => {
      if (resp.status() >= 500) {
        serverErrors.push(`${resp.status()} ${resp.url()}`);
      }
    });

    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/login");
    await expect(page.getByTestId("health-badge-core")).toContainText("CORE API · ONLINE");

    // 1. Admin issues a single-use invitation for student@quasar.edu
    await page.getByLabel("Institutional email", { exact: true }).fill("admin@quasar.edu");
    await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
    await page.getByRole("button", { name: /^Sign in$/i }).click();
    await expect(page.getByText(/UNIVERSITY GOVERNANCE & RBAC/i)).toBeVisible({ timeout: 15_000 });

    // Check Subscription Plan & Usage Quotas status badge & AI calls counter on Compliance & Plans
    await page.getByRole("button", { name: "Compliance & Plans" }).click();
    await expect(page.getByText(/Subscription Plan & Usage Quotas/i)).toBeVisible({ timeout: 10_000 });
    await expect(page.getByText(/Assessments \/ AI Calls/i)).toBeVisible();

    await page.getByRole("button", { name: "User & Memberships" }).click();
    await expect(page.getByText("Issue Institutional User Invitation")).toBeVisible({ timeout: 10_000 });

    await page.getByPlaceholder("new.member@institution.edu").fill("student@quasar.edu");
    await page.getByLabel("Invited role").selectOption("student");
    await page.getByRole("button", { name: "Send Invitation" }).click();

    const tokenBlock = page.getByTestId("issued-invite-token");
    await expect(tokenBlock).toBeVisible({ timeout: 10_000 });
    const issuedToken = (await tokenBlock.textContent())?.trim() ?? "";
    expect(issuedToken.length).toBeGreaterThan(10);

    await page.getByRole("button", { name: "Sign out" }).click();
    await expect(page.getByTestId("health-badge-core")).toContainText("CORE API · ONLINE", {
      timeout: 10_000,
    });

    // 2. Student redeems the issued invite token from the workspace sidebar Drawer
    await page.getByLabel("Institutional email", { exact: true }).fill("student@quasar.edu");
    await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
    await page.getByRole("button", { name: /^Sign in$/i }).click();
    await expect(page.getByText(/STUDENT WORKSPACE/i)).toBeVisible({ timeout: 15_000 });

    await page.getByRole("button", { name: "Redeem Invite Token" }).click();
    await expect(page.getByText("Redeem Institutional Invitation")).toBeVisible();
    await page.getByLabel("Invitation token").fill(issuedToken);
    await page.getByRole("button", { name: "Accept Invitation" }).click();
    await expect(page.getByText(/Invitation accepted! Reloading active memberships/i)).toBeVisible({
      timeout: 10_000,
    });

    await page.getByRole("button", { name: "Close drawer" }).click();
    await page.getByRole("button", { name: "Sign out" }).click();
    expect(consoleErrors).toEqual([]);
    expect(pageErrors).toEqual([]);
    expect(serverErrors).toEqual([]);
  });

  test("Recruiter inspects consented active candidate dossier and badge images load cleanly", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/login");
    await page.getByLabel("Institutional email", { exact: true }).fill("recruiter@quasar.edu");
    await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
    await page.getByRole("button", { name: /^Sign in$/i }).click();
    await expect(page.getByText(/CONSENT-SCOPED RECRUITER WORKSPACE/i)).toBeVisible({
      timeout: 15_000,
    });

    await page.getByRole("button", { name: "Candidate Discovery" }).click();
    const inspectBtn = page.getByRole("button", { name: "Inspect Dossier" }).first();
    await expect(inspectBtn).toBeVisible({ timeout: 10_000 });
    await inspectBtn.click();

    const dossierDrawer = page.getByRole("dialog");
    await expect(dossierDrawer).toBeVisible({ timeout: 10_000 });
    await expect(dossierDrawer.getByText(/Verified CGPA/i)).toBeVisible();

    // Verify all visible images inside the dossier / page have non-zero naturalWidth
    const brokenImages = await page.evaluate(() =>
      Array.from(document.querySelectorAll("img"))
        .filter((img) => img.complete && img.naturalWidth === 0)
        .map((img) => img.getAttribute("src")),
    );
    expect(brokenImages).toEqual([]);

    await page.getByRole("button", { name: "Close drawer" }).click();
    await page.getByRole("button", { name: "Sign out" }).click();
  });

  test("Dummy Login button on /login authenticates Student without exposing password", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/login");
    await expect(page.getByTestId("health-badge-core")).toContainText("CORE API · ONLINE");
    await expect(page.locator("body")).not.toContainText("DemoPassword!2026");

    const dummyBtn = page.getByTestId("dummy-login-button");
    await expect(dummyBtn).toContainText("Dummy Login · Student");
    await dummyBtn.click();

    await expect(page.getByText(/STUDENT WORKSPACE/i)).toBeVisible({ timeout: 15_000 });
    await page.getByRole("button", { name: "Sign out" }).click();
  });
});
