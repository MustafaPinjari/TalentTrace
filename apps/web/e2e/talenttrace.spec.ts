import { expect, test } from "@playwright/test";
import path from "path";

const PASSWORD = "DemoPassword!2026";
const SCREENSHOT_DIR =
  "C:/Users/mustafa/.gemini/antigravity/brain/774eac6d-f0db-48de-b6d9-de44266458a6/screenshots";

async function loginAs(
  page: import("@playwright/test").Page,
  email: string,
  expectedHeadingPattern: RegExp,
) {
  await page.goto("/");
  await page.getByLabel("Institutional email", { exact: true }).fill(email);
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: /^Sign in$/i }).click();
  await expect(page.getByText(expectedHeadingPattern)).toBeVisible({ timeout: 15_000 });
}

async function assertNoHorizontalOverflow(page: import("@playwright/test").Page) {
  const hasOverflow = await page.evaluate(() => {
    return document.documentElement.scrollWidth > window.innerWidth + 1;
  });
  expect(hasOverflow).toBe(false);
}

test.describe("TalentTrace RBAC, Multi-Tenancy, and Complete Redesign E2E", () => {
  test("landing page opens first, dedicated /login works, and auth never exposes demo passwords", async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on("pageerror", (e) => errors.push(e.message));

    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/");
    await expect(
      page.getByRole("heading", { name: /From claimed skills to verified campus capabilities/i }),
    ).toBeVisible();
    await expect(page.getByText(/Talent deserves to be verified\./i)).toBeVisible();
    await expect(page.getByText(/© 2026 TalentTrace\. All rights reserved\./i)).toBeVisible();
    await expect(page.locator("body")).not.toContainText("DemoPassword!2026");
    await assertNoHorizontalOverflow(page);
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, "landing_desktop_1440.png"),
      fullPage: true,
    });

    const footer = page.locator('footer[aria-label="TalentTrace editorial site footer"]');
    await footer.scrollIntoViewIfNeeded();
    await expect(footer).toBeVisible();
    await expect(footer).toHaveCSS("background-color", "rgb(247, 247, 245)");
    await expect(footer.getByText("LET'S BUILD TRUST IN TALENT")).toBeVisible();
    await expect(footer.getByRole("heading", { name: /Talent deserves to be verified\./i })).toBeVisible();
    await expect(footer.getByRole("link", { name: /Enter Workspace/i })).toBeVisible();
    await expect(footer.getByText("© 2026 TalentTrace. All rights reserved.")).toBeVisible();
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
    await footer.screenshot({
      path: path.join(SCREENSHOT_DIR, "footer_desktop_1440.png"),
    });

    await page.setViewportSize({ width: 1024, height: 900 });
    await assertNoHorizontalOverflow(page);
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
    await footer.screenshot({
      path: path.join(SCREENSHOT_DIR, "footer_tablet_1024.png"),
    });

    await page.setViewportSize({ width: 768, height: 1024 });
    await assertNoHorizontalOverflow(page);
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, "landing_tablet_768.png"),
    });
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
    await footer.screenshot({
      path: path.join(SCREENSHOT_DIR, "footer_tablet_768.png"),
    });

    await page.setViewportSize({ width: 390, height: 844 });
    await assertNoHorizontalOverflow(page);
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, "landing_mobile_390.png"),
    });
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
    await footer.screenshot({
      path: path.join(SCREENSHOT_DIR, "footer_mobile_390.png"),
    });

    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/login");
    await expect(page.getByRole("heading", { name: /From claimed skills to verified capabilities/i })).toBeVisible();
    await expect(page.locator("body")).not.toContainText("DemoPassword!2026");
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, "login_desktop_1440.png"),
    });

    expect(errors).toEqual([]);
  });

  test("authentication: invalid login fails, unauthenticated /dashboard redirects, session expiration & logout invalidate session", async ({
    page,
    context,
  }) => {
    await page.goto("/dashboard/student");
    await expect(page.getByRole("button", { name: /^Sign in$/i })).toBeVisible();

    await page.getByLabel("Institutional email", { exact: true }).fill("student@quasar.edu");
    await page.getByLabel("Password", { exact: true }).fill("WrongPassword!");
    await page.getByRole("button", { name: /^Sign in$/i }).click();
    await expect(page.getByText(/Invalid email or password/i)).toBeVisible();

    await loginAs(page, "student@quasar.edu", /STUDENT WORKSPACE/i);
    await expect(page).toHaveURL(/\/dashboard\/student/);

    // Simulate expired/cleared session cookie on authenticated route
    await context.clearCookies();
    await page.goto("/dashboard/student");
    await expect(page.getByRole("button", { name: /^Sign in$/i })).toBeVisible();

    // Sign in again and test explicit logout
    await loginAs(page, "student@quasar.edu", /STUDENT WORKSPACE/i);
    await page.getByRole("button", { name: "Sign out" }).click();
    await expect(page.getByRole("button", { name: /^Sign in$/i })).toBeVisible();

    await page.goto("/dashboard/admin");
    await expect(page.getByRole("button", { name: /^Sign in$/i })).toBeVisible();
  });

  test("student workspace: role navigation, responsive screenshots, admin route block (403 mismatch), and skill gap", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await loginAs(page, "student@quasar.edu", /STUDENT WORKSPACE/i);
    await expect(page.getByRole("button", { name: "Evidence Vault" })).toBeVisible();
    await expect(page.getByRole("button", { name: "RBAC Policy Matrix" })).toHaveCount(0);
    await assertNoHorizontalOverflow(page);
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, "student_desktop_1440.png"),
    });

    await page.setViewportSize({ width: 390, height: 844 });
    await assertNoHorizontalOverflow(page);
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, "student_mobile_390.png"),
    });

    await page.setViewportSize({ width: 1440, height: 900 });
    // Direct navigation to admin workspace shows 403 mismatch guard
    await page.goto("/dashboard/admin");
    await expect(page.getByText(/403 · WORKSPACE ROLE MISMATCH/i)).toBeVisible();
    await page.getByRole("button", { name: /Open Student Workspace/i }).click();
    await expect(page).toHaveURL(/\/dashboard\/student/);

    // Skill-gap explainability executes via Core API -> Agent API
    await page.getByRole("button", { name: "Skill Gap & Learning" }).click();
    await page.getByRole("button", { name: "Analyze Gaps" }).click();
    await expect(page.getByText(/Readiness:/i)).toBeVisible();
  });

  test("tp_officer workspace: student directory, evidence verification controls, and tablet screenshot", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await loginAs(page, "officer@quasar.edu", /TRAINING & PLACEMENT OFFICER WORKSPACE/i);
    await expect(page.getByText(/Institutional Students/i)).toBeVisible({ timeout: 10_000 });
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, "tpo_desktop_1440.png"),
    });

    await page.setViewportSize({ width: 768, height: 1024 });
    await page.getByRole("button", { name: "Student Directory" }).click();
    await expect(page.getByText(/Aarav Deshmukh/i).first()).toBeVisible();
    await assertNoHorizontalOverflow(page);
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, "tpo_tablet_768.png"),
    });

    await page.setViewportSize({ width: 1440, height: 900 });
    await page.getByRole("button", { name: "Evidence Review" }).click();
    await expect(page.getByRole("button", { name: "Verify Artifact" }).first()).toBeVisible();
    await expect(page.getByRole("button", { name: "Reject Artifact" }).first()).toBeVisible();
  });

  test("recruiter workspace: consent filtering hides non-consented peer Priya Nair and enables own job management", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await loginAs(page, "recruiter@quasar.edu", /CONSENT-SCOPED RECRUITER WORKSPACE/i);
    await expect(page).toHaveURL(/\/dashboard\/recruiter/);
    await expect(page.getByText(/Privacy boundary active/i)).toBeVisible();
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, "recruiter_desktop_1440.png"),
    });

    await page.getByRole("button", { name: "Candidate Discovery" }).click();
    await expect(page.getByText(/Aarav Deshmukh/i).first()).toBeVisible();
    await expect(page.getByText(/Rohan Kulkarni/i).first()).toBeVisible();
    await expect(page.getByText(/Priya Nair/i)).toHaveCount(0);
  });

  test("university_admin workspace: membership & RBAC matrix accessible; operational review buttons absent", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await loginAs(page, "admin@quasar.edu", /UNIVERSITY GOVERNANCE & RBAC/i);
    await expect(page.getByText(/Active Memberships/i).first()).toBeVisible({ timeout: 10_000 });
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, "admin_desktop_1440.png"),
    });

    await expect(page.getByRole("button", { name: "Evidence Review" })).toHaveCount(0);

    await page.getByRole("button", { name: "RBAC Policy Matrix" }).click();
    await expect(page.getByText(/Centralized RBAC Permission Matrix/i)).toBeVisible();

    await page.getByRole("button", { name: "Audit Centre" }).click();
    await expect(page.getByText(/SHA-256 Chain Valid/i)).toBeVisible();
  });

  test("multi-institution context switching updates role workspace and clears previous institution view", async ({
    page,
  }) => {
    await loginAs(page, "dual@quasar.edu", /STUDENT WORKSPACE/i);
    await expect(page).toHaveURL(/\/dashboard\/student/);

    const instSelect = page.getByLabel("Select active institution");
    await expect(instSelect).toBeVisible();
    const zenithOption = await instSelect
      .locator("option", { hasText: /Zenith Institute of Engineering/i })
      .getAttribute("value");
    expect(zenithOption).toBeTruthy();

    await instSelect.selectOption(zenithOption!);
    await expect(page).toHaveURL(/\/dashboard\/tpo/);
    await expect(page.getByText(/TRAINING & PLACEMENT OFFICER WORKSPACE/i)).toBeVisible();
  });

  test("M4 student & TPO workflows: evidence vault multipart/version UI, TPO analytics & standing controls, admin read-only separation", async ({
    page,
  }) => {
    await loginAs(page, "student@quasar.edu", /STUDENT WORKSPACE/i);
    await page.getByRole("button", { name: "Evidence Vault" }).click();
    await expect(page.getByText(/Submit Evidence Artifact/i)).toBeVisible();

    const uniqueTitle = `E2E Evidence ${Date.now()}`;
    await page.getByPlaceholder("Artifact title").fill(uniqueTitle);
    await page
      .getByPlaceholder("Technical implementation summary and verification notes")
      .fill("Playwright M4 verification artifact with PDF proof.");
    await page.locator('input[type="file"]').first().setInputFiles({
      name: "m4_e2e_proof.pdf",
      mimeType: "application/pdf",
      buffer: Buffer.from("%PDF-1.4\nTalentTrace M4 Playwright Proof\n"),
    });
    await page.getByRole("button", { name: "Submit Evidence" }).click();
    await expect(page.getByText(uniqueTitle).first()).toBeVisible({ timeout: 10_000 });

    const card = page
      .locator('[data-testid="evidence-artifact-card"]', { hasText: uniqueTitle })
      .first();
    await expect(card.getByRole("button", { name: /Download \(m4_e2e_proof\.pdf\)/i })).toBeVisible();
    await card.getByRole("button", { name: "Edit Draft" }).click();
    const updatedTitle = `${uniqueTitle} Draft`;
    await card.getByPlaceholder("Title").fill(updatedTitle);
    await card.getByRole("button", { name: "Save Draft" }).click();
    await expect(page.getByText(updatedTitle).first()).toBeVisible({ timeout: 10_000 });

    const updatedCard = page
      .locator('[data-testid="evidence-artifact-card"]', { hasText: updatedTitle })
      .first();
    await updatedCard.getByRole("button", { name: /Resubmit v2/i }).click();
    await updatedCard.getByRole("button", { name: /^Submit v2$/i }).click();
    await expect(updatedCard.getByText("v2", { exact: true })).toBeVisible({ timeout: 10_000 });

    await updatedCard.getByRole("button", { name: "Revisions" }).click();
    await expect(updatedCard.getByText(/Append-Only Version History/i)).toBeVisible();
    await updatedCard.getByRole("button", { name: "Archive" }).click();
    await page.getByRole("button", { name: "Archive Artifact" }).click();

    await page.getByRole("button", { name: "Sign out" }).click();
    await expect(page.getByRole("button", { name: /^Sign in$/i })).toBeVisible({ timeout: 10_000 });
    await loginAs(page, "officer@quasar.edu", /TRAINING & PLACEMENT OFFICER WORKSPACE/i);
    await page.getByRole("button", { name: "Student Directory" }).click();
    await expect(page.getByText(/Total Cohort/i)).toBeVisible();
    await expect(page.getByText(/Mean Cohort CGPA/i)).toBeVisible();
    await expect(page.getByRole("button", { name: "Save Verified Standing" })).toBeVisible();

    await page.getByRole("button", { name: "Sign out" }).click();
    await expect(page.getByRole("button", { name: /^Sign in$/i })).toBeVisible({ timeout: 10_000 });
    await loginAs(page, "admin@quasar.edu", /UNIVERSITY GOVERNANCE & RBAC/i);
    await page.getByRole("button", { name: "Institution Profile" }).click();
    await expect(
      page.getByText(/Departments & Cohort Standing \(Read-Only Oversight\)/i),
    ).toBeVisible();
    await expect(page.getByRole("button", { name: "Save Verified Standing" })).toHaveCount(0);
    await expect(page.getByRole("button", { name: "Add Department" })).toHaveCount(0);
  });

  test("Phase 3A-3D end-to-end: student challenge & notifications, TPO interviews & reports, admin compliance/ops visibility", async ({
    page,
  }) => {
    await loginAs(page, "student@quasar.edu", /STUDENT WORKSPACE/i);
    await page.getByRole("button", { name: "Assessments" }).click();
    await expect(page.getByText(/Assigned Verification Challenges/i)).toBeVisible({ timeout: 10_000 });
    await expect(page.getByRole("button", { name: /Start Randomized Challenge|Resume Attempt/i }).first()).toBeVisible();
    await page.getByRole("button", { name: /Start Randomized Challenge|Resume Attempt/i }).first().click();
    await expect(page.getByText(/Live Verification Session/i)).toBeVisible({ timeout: 10_000 });
    await page.getByRole("button", { name: /Submit Solution & Trigger Defense/i }).click();
    await expect(page.getByText(/Live AI Code Defense|Attempt/i).first()).toBeVisible({ timeout: 10_000 });

    await page.getByRole("button", { name: "Notifications" }).click();
    await expect(page.getByText(/Notifications Feed/i)).toBeVisible();

    await page.getByRole("button", { name: "Overview" }).click();
    await expect(page.getByText(/Verified Achievement Badges/i)).toBeVisible({ timeout: 10_000 });
    await page.getByRole("button", { name: /View Full Badge Collection/i }).click();

    // Student Profile renders Earned Badges vs Badge Collection (22 Core + +91 Expanded = 113)
    await expect(page.getByText(/Achievement Badges Collection/i)).toBeVisible({ timeout: 10_000 });
    await page.getByRole("button", { name: /^Earned Badges \(/i }).click();
    await expect(page.getByText(/Verified Earned Badges Only/i)).toBeVisible();
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, "student_badges_earned_1440.png"),
    });
    await page.getByRole("button", { name: /^Badge Collection \(/i }).click();
    await expect(page.getByText("A. Technical Badges")).toBeVisible();
    await expect(page.getByText("B. Achievement Badges")).toBeVisible();
    await expect(page.getByText("C. Milestone Badges")).toBeVisible();
    await expect(page.getByRole("img", { name: "Python Expert" })).toBeVisible();
    await page.getByRole("button", { name: /Browse \+91 Skill Library/i }).click();
    await expect(page.getByText(/Expanded Skill Badge Library/i)).toBeVisible();
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, "student_badges_collection_1440.png"),
    });

    await page.getByRole("button", { name: "Sign out" }).click();
    await expect(page.getByRole("button", { name: /^Sign in$/i })).toBeVisible({ timeout: 10_000 });
    await loginAs(page, "officer@quasar.edu", /TRAINING & PLACEMENT OFFICER WORKSPACE/i);
    await page.getByRole("button", { name: "Interviews & Outcomes" }).click();
    await expect(page.getByText(/Schedule Interview Round/i)).toBeVisible({ timeout: 10_000 });
    await page.getByRole("button", { name: "Reports & Notifications" }).click();
    await expect(page.getByText(/Institutional Reports & Spreadsheet Exports/i)).toBeVisible();
    await expect(page.getByRole("button", { name: /Excel \(\.xlsx\)/i })).toBeVisible();
    await expect(page.getByText(/Question Bank & AI Generator/i)).toBeVisible();

    await page.getByRole("button", { name: "Sign out" }).click();
    await expect(page.getByRole("button", { name: /^Sign in$/i })).toBeVisible({ timeout: 10_000 });
    await loginAs(page, "admin@quasar.edu", /UNIVERSITY GOVERNANCE & RBAC/i);
    await page.getByRole("button", { name: "Compliance & Plans" }).click();
    await expect(page.getByText(/Institutional Reports & Spreadsheet Exports/i)).toBeVisible();
    await expect(page.getByText(/Institutional Badge Governance & Revocations/i)).toBeVisible();
    await expect(page.getByText(/Subscription Plan & Usage Quotas/i)).toBeVisible();
    await expect(page.getByText(/Enterprise SSO Providers/i)).toBeVisible();
    await expect(page.getByText(/SIS \/ ERP Academic Roster Reconciliation/i)).toBeVisible();
  });

  test("Phase 4C/4D public badge verification route and student MFA/session controls", async ({
    page,
  }) => {
    // Public unauthenticated /verify/<code> page safely rejects unknown UUID without leaking errors
    await page.goto("/verify/00000000-0000-0000-0000-000000000000");
    await expect(page.getByText(/Credential Could Not Be Verified/i)).toBeVisible({ timeout: 10_000 });

    // Student Security Settings shows live TOTP MFA setup & Active Session Inventory
    await loginAs(page, "student@quasar.edu", /STUDENT WORKSPACE/i);
    await page.getByRole("button", { name: "Security Settings" }).click();
    await expect(page.getByText(/Multi-Factor Authentication \(TOTP\)/i)).toBeVisible({ timeout: 10_000 });
    await expect(page.getByText(/Active Session Inventory/i)).toBeVisible();
    await page.getByRole("button", { name: /Setup TOTP Authenticator/i }).click();
    await expect(page.getByText(/Save One-Time Recovery Codes/i)).toBeVisible({ timeout: 10_000 });
  });
});
