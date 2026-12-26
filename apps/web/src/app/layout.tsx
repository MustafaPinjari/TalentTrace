import type { Metadata } from "next";
import "@fontsource/kodchasan/400.css";
import "@fontsource/kodchasan/500.css";
import "@fontsource/kodchasan/600.css";
import "@fontsource/kodchasan/700.css";
import "@fontsource/jetbrains-mono/400.css";
import "@fontsource/jetbrains-mono/500.css";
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
      <body className="tt-editorial-canvas min-h-full flex flex-col bg-[#f7f7f5] text-[#151313]">
        {children}
      </body>
    </html>
  );
}
