import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title:
    "TalentTrace | Agentic Placement Intelligence & Verified Competency Platform",
  description:
    "From claimed skills to demonstrated capabilities. Multi-tenant placement intelligence, evidence-backed skill verification, and human-approved campus hiring.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="h-full antialiased">
      <body className="min-h-full flex flex-col bg-[#0b0d14] text-[#eef0f5]">
        {children}
      </body>
    </html>
  );
}
