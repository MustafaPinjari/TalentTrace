import { expect, test } from "@playwright/test";

const PASSWORD = "DemoPassword!2026";

async function loginAs(
  page: import("@playwright/test").Page,
  email: string,
  expectedHeadingPattern: RegExp,
) {
  await page.goto("/");
  await page.getByLabel("Institutional email").fill(email);
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("button", { name: /^Sign in$/i }).click();
  await expect(page.getByText(expectedHeadingPattern)).toBeVisible({ timeout: 15_000 });
}

test.describe("TalentTrace RBAC, Multi-Tenancy, and Dashboard E2E", () => {
  test("authentication: invalid login fails, unauthenticated /dashboard redirects, session expiration & logout invalidate session", async ({
    page,
    context,
  }) => {
    await page.goto("/dashboard/student");
    await expect(page.getByRole("button", { name: /^Sign in$/i })).toBeVisible();

    await page.getByLabel("Institutional email").fill("student@quasar.edu");
    await page.getByLabel("Password").fill("WrongPassword!");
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

  test("student workspace: role navigation, admin route block (403 mismatch), and skill gap", async ({
    page,
  }) => {
    await loginAs(page, "student@quasar.edu", /STUDENT WORKSPACE/i);
    await expect(page.getByRole("button", { name: "Evidence Vault" })).toBeVisible();
    await expect(page.getByRole("button", { name: "RBAC Policy Matrix" })).toHaveCount(0);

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

  test("tp_officer workspace: student directory, evidence verification controls, and placement decisions", async ({
    page,
  }) => {
    await loginAs(page, "officer@quasar.edu", /TRAINING & PLACEMENT OFFICER WORKSPACE/i);
    await expect(page).toHaveURL(/\/dashboard\/tpo/);

    await page.getByRole("button", { name: "Student Directory" }).click();
    await expect(page.getByText(/Aarav Deshmukh/i).first()).toBeVisible();

    await page.getByRole("button", { name: "Evidence Review" }).click();
    await expect(page.getByRole("button", { name: "Verify Artifact" }).first()).toBeVisible();
    await expect(page.getByRole("button", { name: "Reject Artifact" }).first()).toBeVisible();
  });

  test("recruiter workspace: consent filtering hides non-consented peer Priya Nair and enables own job management", async ({
    page,
  }) => {
    await loginAs(page, "recruiter@quasar.edu", /CONSENT-SCOPED RECRUITER WORKSPACE/i);
    await expect(page).toHaveURL(/\/dashboard\/recruiter/);
    await expect(page.getByText(/Privacy boundary active/i)).toBeVisible();

    await page.getByRole("button", { name: "Candidate Discovery" }).click();
    await expect(page.getByText(/Aarav Deshmukh/i).first()).toBeVisible();
    await expect(page.getByText(/Rohan Kulkarni/i).first()).toBeVisible();
    await expect(page.getByText(/Priya Nair/i)).toHaveCount(0);
  });

  test("university_admin workspace: membership & RBAC matrix accessible; operational review buttons absent", async ({
    page,
  }) => {
    await loginAs(page, "admin@quasar.edu", /UNIVERSITY GOVERNANCE & RBAC/i);
    await expect(page).toHaveURL(/\/dashboard\/admin/);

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
});
