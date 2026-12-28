"use client";

import { toPng } from "html-to-image";
import { jsPDF } from "jspdf";

function sanitizeFilenameSegment(raw: string): string {
  return (
    raw
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-+|-+$/g, "") || "student"
  );
}

async function waitForImages(node: HTMLElement): Promise<void> {
  const imgs = Array.from(node.querySelectorAll("img"));
  await Promise.all(
    imgs.map((img) => {
      if (img.complete) return Promise.resolve();
      return new Promise<void>((resolve) => {
        img.addEventListener("load", () => resolve(), { once: true });
        img.addEventListener("error", () => resolve(), { once: true });
      });
    }),
  );
}

export async function captureDigitalIdPngDataUrl(node: HTMLElement): Promise<string> {
  if (typeof document !== "undefined" && "fonts" in document) {
    try {
      await document.fonts.ready;
    } catch {
      /* font readiness best-effort */
    }
  }
  await waitForImages(node);

  const width = node.scrollWidth || node.offsetWidth || 620;
  const height = node.scrollHeight || node.offsetHeight || 1050;

  return toPng(node, {
    cacheBust: true,
    pixelRatio: 3,
    width,
    height,
    backgroundColor: "#FAF8F4",
    style: {
      transform: "none",
      margin: "0",
    },
  });
}

export async function downloadDigitalIdPng(
  node: HTMLElement,
  studentId: string,
): Promise<string> {
  const dataUrl = await captureDigitalIdPngDataUrl(node);
  const filename = `talenttrace-digital-id-${sanitizeFilenameSegment(studentId)}.png`;
  const anchor = document.createElement("a");
  anchor.href = dataUrl;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  return filename;
}

export async function downloadDigitalIdPdf(
  node: HTMLElement,
  studentId: string,
): Promise<string> {
  const dataUrl = await captureDigitalIdPngDataUrl(node);
  const width = node.scrollWidth || node.offsetWidth || 620;
  const height = node.scrollHeight || node.offsetHeight || 1050;
  const filename = `talenttrace-digital-id-${sanitizeFilenameSegment(studentId)}.pdf`;

  // Create an exact-proportion portrait credential page in points (100pt margin padding clean)
  const pageWidthPt = 440;
  const marginPt = 18;
  const drawWidthPt = pageWidthPt - marginPt * 2;
  const drawHeightPt = (drawWidthPt * height) / width;
  const pageHeightPt = drawHeightPt + marginPt * 2;

  const pdf = new jsPDF({
    orientation: "portrait",
    unit: "pt",
    format: [pageWidthPt, pageHeightPt],
    compress: true,
  });
  pdf.setFillColor(250, 248, 244);
  pdf.rect(0, 0, pageWidthPt, pageHeightPt, "F");
  pdf.addImage(dataUrl, "PNG", marginPt, marginPt, drawWidthPt, drawHeightPt, undefined, "FAST");
  pdf.save(filename);
  return filename;
}
