import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title:
    "TalentTrace | Agentic Placement Intelligence & Verified Competency Platform",
  description:
    "From Claimed Skills to Demonstrated Capabilities. Multi-tenant placement intelligence, AI-assisted skill verification, and human-approved campus hiring.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="h-full antialiased">
      <body className="min-h-full flex flex-col bg-[#0D1117] text-slate-100">
        {children}
      </body>
    </html>
  );
}
