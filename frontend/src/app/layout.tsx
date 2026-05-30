import type { Metadata } from "next";
import "./globals.css";
import "@/components/onboarding/onboarding.css";

export const metadata: Metadata = {
  title: "Intent-to-Agent-Orchestration Platform",
  description: "MVP workspace for diagram-to-intent graph exploration"
};

export default function RootLayout({
  children
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}

