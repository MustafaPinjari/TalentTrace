import { expect, test } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

const PASSWORD = "DemoPassword!2026";
const SCREENSHOT_DIR =
  "C:/Users/mustafa/.gemini/antigravity/brain/774eac6d-f0db-48de-b6d9-de44266458a6/screenshots";

test.describe("Student Digital Identity Card End-to-End", () => {
  test("Student views live Digital ID Card, exports PNG/PDF, validates public QR page & responsiveness", async ({
    page,
    context,
  }) => {
    const consoleErrors: string[] = [];
    const pageErrors: string[] = [];
    const serverErrors: string[] = [];
    page.on("console", (msg) => {
      if (msg.type() === "error" && !msg.text().includes("403 (Forbidden)")) {
        consoleErrors.push(msg.text());
      }
    });
    page.on("pageerror", (err) => pageErrors.push(String(err)));
    page.on("response", (resp) => {
      if (resp.status() >= 500) {
        serverErrors.push(`${resp.status()} ${resp.url()}`);
      }
    });

    fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });

    await page.setViewportSize({ width: 1440, height: 1120 });
    await page.goto("/login");
    await expect(page.getByTestId("health-badge-core")).toContainText("CORE API · ONLINE");

    await page.getByLabel("Institutional email", { exact: true }).fill("student@quasar.edu");
    await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
    await page.getByRole("button", { name: /^Sign in$/i }).click();
    await expect(page.getByText(/STUDENT WORKSPACE/i)).toBeVisible({ timeout: 15_000 });

    // Open Digital ID Card tab from sidebar
    await page
      .getByRole("navigation", { name: "Student navigation" })
      .getByRole("button", { name: "Digital ID Card" })
      .click();
    await expect(page.getByText("VERIFIED STUDENT IDENTITY")).toBeVisible({ timeout: 15_000 });

    // Verify dynamic database student fields (Aarav Deshmukh / QIT)
    await expect(page.getByRole("heading", { name: /AARAV/i }).first()).toBeVisible();
    await expect(
      page.getByRole("definition").filter({ hasText: "Quasar Institute of Technology" }),
    ).toBeVisible();
    await expect(page.getByText(/Student ID: QIT2026CS014/)).toBeVisible();
    await expect(page.getByRole("heading", { name: "VERIFIED COMPETENCIES" })).toBeVisible();
    await expect(page.getByText(/PLACEMENT\s*READINESS/i)).toBeVisible();
    await expect(page.getByRole("heading", { name: "ACHIEVEMENTS & RECOGNITION" })).toBeVisible();
    await expect(page.getByText("SCAN TO VERIFY")).toBeVisible();

    // Ensure QR image rendered cleanly from data:image/png
    const qrImg = page.locator('img[alt^="QR code verifying"]');
    await expect(qrImg).toBeVisible({ timeout: 10_000 });
    const qrSrc = await qrImg.getAttribute("src");
    expect(qrSrc).toMatch(/^data:image\/png;base64,/);

    // Wait briefly for web fonts & SVGs to paint cleanly, then capture visual QA screenshots
    await page.waitForTimeout(400);
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, "digital_id_card_desktop_1440.png"),
      fullPage: true,
    });

    const cardShowcase = page.locator("div.shadow-\\[0_6px_0_\\#151313\\]").first();
    if (await cardShowcase.isVisible()) {
      await cardShowcase.screenshot({
        path: path.join(SCREENSHOT_DIR, "digital_id_card_closeup.png"),
      });
    }

    // Check PNG download
    const pngDownloadPromise = page.waitForEvent("download");
    await page.getByTestId("download-digital-id-png").click();
    const pngDownload = await pngDownloadPromise;
    expect(pngDownload.suggestedFilename()).toMatch(/^talenttrace-digital-id-.*\.png$/);
    const pngPath = await pngDownload.path();
    expect(pngPath && fs.statSync(pngPath).size).toBeGreaterThan(10_000);

    // Check PDF download
    const pdfDownloadPromise = page.waitForEvent("download");
    await page.getByTestId("download-digital-id-pdf").click();
    const pdfDownload = await pdfDownloadPromise;
    expect(pdfDownload.suggestedFilename()).toMatch(/^talenttrace-digital-id-.*\.pdf$/);
    const pdfPath = await pdfDownload.path();
    expect(pdfPath && fs.statSync(pdfPath).size).toBeGreaterThan(10_000);

    // Verify zero horizontal overflow at desktop, tablet (768), and mobile (390)
    for (const vp of [
      { width: 1440, height: 900, name: null },
      { width: 768, height: 1024, name: null },
      { width: 390, height: 844, name: "digital_id_card_mobile_390.png" },
    ]) {
      await page.setViewportSize({ width: vp.width, height: vp.height });
      await page.waitForTimeout(200);
      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth - window.innerWidth,
      );
      expect(overflow).toBeLessThanOrEqual(2);
      if (vp.name) {
        await page.screenshot({
          path: path.join(SCREENSHOT_DIR, vp.name),
          fullPage: true,
        });
      }
    }

    await page.setViewportSize({ width: 1440, height: 1020 });
    const verifyHref = await page.getByTestId("open-public-verify-link").getAttribute("href");
    expect(verifyHref).toMatch(/^\/verify\/student\/.+/);

    // Verify Public QR Verification page using an unauthenticated incognito context
    const anonPage = await context.browser()!.newPage({ viewport: { width: 1440, height: 1000 } });
    await anonPage.goto(`http://localhost:3000${verifyHref}`);
    await expect(anonPage.getByText("Verified Student Identity Credential")).toBeVisible({
      timeout: 15_000,
    });
    await expect(anonPage.getByRole("heading", { name: "Aarav Deshmukh" }).first()).toBeVisible();
    // Ensure student email is NOT exposed anywhere in public verification DOM
    const publicBodyText = await anonPage.locator("body").innerText();
    expect(publicBodyText).not.toContain("student@quasar.edu");
    await anonPage.screenshot({
      path: path.join(SCREENSHOT_DIR, "digital_id_public_verify.png"),
      fullPage: true,
    });

    // Invalid token must render unrecognized state cleanly
    await anonPage.goto("http://localhost:3000/verify/student/invalid-token-000");
    await expect(
      anonPage.getByRole("heading", { name: "Unrecognized Student Credential" }),
    ).toBeVisible({
      timeout: 10_000,
    });
    await anonPage.close();

    // Direct URL alias /dashboard/student/digital-id also loads Digital ID directly
    await page.goto("/dashboard/student/digital-id");
    await expect(page.getByText("VERIFIED STUDENT IDENTITY")).toBeVisible({ timeout: 15_000 });

    expect(consoleErrors).toEqual([]);
    expect(pageErrors).toEqual([]);
    expect(serverErrors).toEqual([]);
  });
});
